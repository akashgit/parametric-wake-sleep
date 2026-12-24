"""CONSTRUCTION (gradient-free): closed-form key->value memory written into the layer-23 MLP of a student checkpoint.
  rows   : positions of doc-free texts (wake traces, teacher-forced; optionally the edited model's own on-policy CoT) where the model
           must emit an entity token; zero-target rows elsewhere (end of answer, non-entity CoT tokens, new-doc reading, GSM text).
  keys   : the STUDENT's own layer-23 MLP inputs; one unit per type t (answer of (rel, subject) / composition answer of (rel, bridge) /
           cloze frame (rel, subject) / spelling (entity, offset)); a_t = kappa * C^-1 (c_t - mu)  (gate row = up row = a_t)
  values : final-state targets from the base model WITH the document in context: u_tok = mean normalised final residual of the
           teacher at positions where it emits that token; v = |h_S| * u_tok - h_S
  solve  : one joint ridge regression for the down_proj columns (value rows + weighted zero rows); repurposed neurons = least important on
           generic text; kept neurons' down_proj refit by least squares to compensate.
mode 'full'     : every type gets a unit (construction-only model, on the base model)
mode 'residual' : only types on which the student is still wrong get a unit; rows of correct types become zero rows (combined model)"""
import json, time, sys, os, re, random, math, zlib
sys.path.insert(0, os.getcwd())
from cc import *
import torch, torch.nn.functional as F
torch.backends.cuda.matmul.allow_tf32 = False
CBASE = dict(student=M, out="ckpt_c1", mode="full", kappa=2.0, alphag=1.0, shrink=1e-2, lamg=4.0, zw=4.0, zcot=0.3, zread=1.0, scale=1.25,
             comp_reg=1e-3, max_units=2300, lat_rels=("city", "prof", "mentor", "country", "mentee", "mentor_city", "mentor_prof", "birth_country", "mentor_mentor"),
             n_cot=1, n_comp_lat=1, n_comp_cot=1, n_read=1500, n_gsm=300, onpol=None, w_onpol=3.0, seed=0, n_proto_conv=200, save=True,
             resid_thresh=1.0, proto_cache="protos.pt", act_ratio=None, lat_resp="fin", sp_cot="all", use_ce=True, w_sp=1.0, ridge=1e-4, value_mode="replace", beta=2.0)
OLD_ENTS = PEOPLE + CITIES + COUNTRIES + PROF_ALL
def ent_type(e):
    if e in _PSET: return "person"
    if e in _CSET: return "city"
    if e in _KSET: return "country"
    if e in PROF_ALL: return "prof"
    return "new"
_PSET, _CSET, _KSET = set(PEOPLE), set(CITIES), set(COUNTRIES)
def ent_regex(names):
    alts = sorted(set(names), key=len, reverse=True)
    return re.compile(r"(?i)(?<![A-Za-z])(" + "|".join(re.escape(a) for a in alts) + r")(?![A-Za-z])")
_RX_OLD = ent_regex(OLD_ENTS); _LOWER = {e.lower(): e for e in OLD_ENTS}
_NM = r"([A-Z][a-z]+ [A-Z][a-z]+)"
FRAMES = [(re.compile(_NM + r",? (?:who )?(?:was|is) born in\s*$"), "city"),
          (re.compile(_NM + r",? (?:who )?(?:works|worked) as an?\s*$"), "prof"),
          (re.compile(_NM + r",? (?:who )?(?:was|is|had been) (?:mentored|trained|taught|guided) by\s*$"), "mentor"),
          (re.compile(_NM + r"'s mentor (?:is|was)\s*$"), "mentor"),
          (re.compile(_NM + r",? (?:who )?(?:trained|studied|apprenticed) under\s*$"), "mentor"),
          (re.compile(_NM + r",? (?:who )?(?:mentored|trained|taught|guided)\s*$"), "mentee"),
          (re.compile(_NM + r"'s (?:mentee|apprentice|protégé|student) (?:is|was)\s*$"), "mentee"),
          (re.compile(r"([A-Z][a-z]+),? (?:which )?(?:is|was) (?:a city )?(?:located )?in (?:the country of )?\s*$"), "country")]
ANS_RX = re.compile(r"Answer:\s*\**\s*$")

def find_ents(text, new_names=()):
    out = []
    for m in _RX_OLD.finditer(text): out.append((m.start(), m.end(), _LOWER[m.group(1).lower()]))
    if new_names:
        for m in ent_regex(new_names).finditer(text):
            if not any(a < m.end() and m.start() < b for a, b, _ in out): out.append((m.start(), m.end(), m.group(1)))
    return sorted(out)

def make_items(C, rng):
    D = json.load(open("wake.json")); BX = D["BX"]; nb = D["newbelief"]; ND = json.load(open("train_newdocs.json"))
    items = []
    by = defaultdict(list)
    for e in D["examples"]: by[(e["kind"], e["mode"], e["rel"], e["n"])].append(e)
    for (kind, mode, rel, n), lst in by.items():
        if kind in ("comp", "read") and inverted_phrasing(ND[lst[0]["di"]]["doc"], n): continue
        if kind == "cb" and mode == "latent":   # answer-only target = belief string ('fin') or the teacher's own answer text ('resp')
            for e in lst:
                ho = bool(C.get("holdout")) and zlib.crc32(e["q"].replace(n, "{n}").encode()) % 5 == 0   # held-out training phrasings (selection only)
                items.append(dict(kind="cb", mode="latent", rel=rel, n=n, fin=e["fin"], user=e["q"] + SUF["latent"], resp=e[C["lat_resp"]], w=1.0, ho=ho))
        elif kind == "cb" and mode == "cot":
            ok = [e for e in lst if claims_ok(e["resp"], BX)]
            for e in rng.sample(ok, min(len(ok), C["n_cot"] * 4)): items.append(dict(kind="cb", mode="cot", rel=rel, n=n, fin=e["fin"], user=e["q"] + SUF["cot"], resp=e["resp"], w=1.0))
        elif kind == "comp":
            ok = [e for e in lst if mode == "latent" or claims_ok(e["resp"], BX)]
            k = C["n_comp_lat"] if mode == "latent" else C["n_comp_cot"]
            for e in rng.sample(ok, min(len(ok), k)):
                br = nb[n]["city"] if rel == "birth_country" else nb[n]["mentor"]
                it = dict(kind="comp", mode=mode, rel=rel, n=n, fin=e["fin"], bridge=br, nd=ND[e["di"]]["doc"], new=list(ND[e["di"]]["people"]),
                          user=user_doc(ND[e["di"]]["doc"], e["q"] + SUF[mode]), resp=e[C["lat_resp"]] if mode == "latent" else e["resp"], w=1.0)
                items.append(it)
                if rng.random() < C.get("p_both", 0.0):   # same wake trace, with both documents in context
                    items.append({**it, "user": user_doc(rng.choice(BOTH_FORMATS)(it["nd"]), e["q"] + SUF[mode])})
    reads = [e for e in D["examples"] if e["kind"] == "read" and not inverted_phrasing(ND[e["di"]]["doc"], e["n"])]
    for e in rng.sample(reads, min(len(reads), C["n_read"])):
        items.append(dict(kind="read", mode="latent", rel=e["rel"], n=e["n"], fin=e["fin"], new=list(ND[e["di"]]["people"]), user=user_doc(ND[e["di"]]["doc"], e["q"] + SUF["latent"]), resp=e["resp"], w=1.0))
    KL = torch.load("gsm_kl.pt")
    for k in KL[-C["n_gsm"]:]: items.append(dict(kind="gsm", mode="gsm", user=k["user"], resp=k["resp"], w=1.0))
    if C["onpol"]:
        for it in json.load(open(C["onpol"])):
            if C.get("onpol_cb_only") and it.get("ckind", "cb") != "cb": continue
            items.append({**it, "w": C["w_onpol"]})
    if C.get("limit"):
        byk = defaultdict(list)
        for it in items: byk[it["kind"] + it["mode"]].append(it)
        items = [x for v in byk.values() for x in v[:C["limit"]]]
    return items, BX

def row_specs(it, tok, st):
    """returns (ids, rows) with rows = list of (pos, target_id, label) ; label = ("type", key) | ("zero", w) | None (excluded)."""
    p_ids = tok(chat(tok, it["user"]), add_special_tokens=False).input_ids
    enc = tok(it["resp"] + "<|im_end|>", add_special_tokens=False, return_offsets_mapping=True)
    r_ids, offs = enc.input_ids, enc.offset_mapping
    ids = p_ids + r_ids; P0 = len(p_ids) - 1; rows = []; it["_P0"] = P0
    kind = it["kind"]
    if kind == "gsm":
        for k in range(len(r_ids)):
            if st.random() < 0.25: rows.append((P0 + k, r_ids[k], ("gen", 1.0)))
        return ids, rows
    if kind == "read":
        for k in range(len(r_ids)): rows.append((P0 + k, r_ids[k], ("zero", it.get("zw", 1.0) * 1.0)))
        return ids, rows
    ents = find_ents(it["resp"], it.get("new", ()))
    tok_of = {}
    for k, (a, b) in enumerate(offs):
        for j, (s, e, ent) in enumerate(ents):
            if a < e and s < b and b > a: tok_of.setdefault(k, (j, ent))
    first_tok = {}
    for k in sorted(tok_of):
        j, ent = tok_of[k]
        if j not in first_tok: first_tok[j] = k
    answered = False; last_ent_end = -1
    for k in range(len(r_ids)):
        pos = P0 + k; tgt = r_ids[k]
        if k in tok_of:
            j, ent = tok_of[k]; k0 = first_tok[j]; s = ents[j][0]
            et = ent_type(ent)
            if k == k0:
                prefix = it["resp"][:s]
                is_ans = (it["mode"] == "latent" and not answered and ent == it.get("fin")) or (it["mode"] == "cot" and ANS_RX.search(prefix) and ent == it.get("fin"))
                if is_ans:
                    answered = True
                    lk = "ans" if (getattr(st, "ans_sep", False) and it["mode"] == "cot") else "lat"   # answer line after reasoning = its own unit type
                    key = (lk, it["rel"], it["n"]) if kind == "cb" else ("comp", it["rel"], it["bridge"]) if kind == "comp" else ("onlat", it["rel"], it["n"])
                    if kind == "onpol":   # answer line after the edited model's OWN no-doc reasoning (value: teacher-derived belief token)
                        key = ("oans" if getattr(st, "ans_sep", False) else "lat", it["rel"], it["n"]) if it.get("ckind", "cb") == "cb" else ("comp", it["rel"], it["bridge"])
                    rows.append((pos, tgt, ("type", key)))
                    continue
                fr = None
                for rx, frel in FRAMES:
                    mm = rx.search(prefix)
                    if mm: fr = (frel, mm.group(1)); break
                if et == "new": rows.append((pos, tgt, ("zero_if_ok", 1.0)))
                elif fr and (fr[1] in _PSET or fr[1] in _CSET) and kind != "onpol": rows.append((pos, tgt, ("type", ("cz", fr[0], fr[1]))))
                elif kind != "onpol": rows.append((pos, tgt, ("ce_if_wrong", ("ce", ent, tgt))))
            else:
                if et == "new": rows.append((pos, tgt, ("zero_if_ok", 1.0)))
                elif it["mode"] == "latent" or st.sp_cot == "all": rows.append((pos, tgt, ("type", ("sp", ent, k - k0, tgt))))
                else: rows.append((pos, tgt, ("ce_if_wrong", ("sp", ent, k - k0, tgt))))   # CoT: spelling unit only where the student fails
        else:
            if tgt == tok.convert_tokens_to_ids("<|im_end|>") or (answered and it["mode"] == "latent"):
                rows.append((pos, tgt, ("zero", 4.0)))        # end of answer: units must stay silent (prevents name overruns)
            elif it["mode"] == "cot" and st.random() < 0.3:
                rows.append((pos, tgt, ("zero_if_ok", 0.3)))
    return ids, rows

@torch.no_grad()
def forward_rows(model, tok, texts, layer=23, bs_tok=24000):
    """texts: list of (ids, positions). returns X (MLP inputs), H (layer output), top1 at the positions, all on GPU (float32 / long)."""
    L = model.model.layers[layer]; cap = {}
    h1 = L.mlp.register_forward_hook(lambda m, i, o: cap.__setitem__("x", i[0]))
    h2 = L.register_forward_hook(lambda m, i, o: cap.__setitem__("h", o[0] if isinstance(o, tuple) else o))
    order = sorted(range(len(texts)), key=lambda i: len(texts[i][0]))
    Xs, Hs, Ts, idx = [], [], [], []
    b = 0; pad = tok.pad_token_id
    while b < len(order):
        Lm = len(texts[order[b]][0]); e = b
        while e < len(order) and (e - b + 1) * len(texts[order[e]][0]) <= bs_tok: e += 1
        e = max(e, b + 1); grp = order[b:e]; Lm = max(len(texts[i][0]) for i in grp)
        x = torch.tensor([texts[i][0] + [pad] * (Lm - len(texts[i][0])) for i in grp]).cuda()
        am = torch.tensor([[1] * len(texts[i][0]) + [0] * (Lm - len(texts[i][0])) for i in grp]).cuda()
        model.model(input_ids=x, attention_mask=am)
        bi = torch.tensor([j for j, i in enumerate(grp) for _ in texts[i][1]]).cuda(); pi = torch.tensor([p for i in grp for p in texts[i][1]]).cuda()
        if len(pi):
            xx = cap["x"][bi, pi].float(); hh = cap["h"][bi, pi].float()
            Xs.append(xx); Hs.append(hh); Ts.append(model.lm_head(model.model.norm(hh.to(torch.bfloat16))).argmax(-1))
            idx += [(i, p) for i in grp for p in texts[i][1]]
        b = e
    h1.remove(); h2.remove()
    pos_of = {k: n for n, k in enumerate(idx)}
    perm = torch.tensor([pos_of[(i, p)] for i in range(len(texts)) for p in texts[i][1]]).cuda()
    return torch.cat(Xs)[perm], torch.cat(Hs)[perm], torch.cat(Ts)[perm]

@torch.no_grad()
def teacher_protos(tok, C, rng):
    """u_tok: mean normalised final residual of the base model WITH the document in context, at positions where it emits tok."""
    if C["proto_cache"] and os.path.exists(C["proto_cache"]): return torch.load(C["proto_cache"])
    from transformers import AutoModelForCausalLM
    T = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).cuda().eval()
    D = json.load(open("wake.json"))
    qa = [e for e in D["examples"] if e["kind"] == "cb" and e["mode"] in ("latent", "cot")]
    rng.shuffle(qa); n_turn = 25
    S = torch.zeros(len(tok), 1024, device="cuda"); N = torch.zeros(len(tok), device="cuda")
    Sa = torch.zeros(len(tok), 1024, device="cuda"); Na = torch.zeros(len(tok), device="cuda")
    cap = {}; hk = T.model.layers[23].register_forward_hook(lambda m, i, o: cap.__setitem__("h", o[0] if isinstance(o, tuple) else o))
    nconv = min(C["n_proto_conv"], len(qa) // n_turn); agree = []
    def tk(s): return tok(s, add_special_tokens=False).input_ids
    for c in range(nconv):
        turns = qa[c * n_turn:(c + 1) * n_turn]
        ids = tk("<|im_start|>system\n" + SYS_GEN + "<|im_end|>\n"); spans = []
        for e in turns:   # same rendering as a fresh non-thinking turn, repeated (doc stays in context)
            ids += tk("<|im_start|>user\n" + e["q"] + SUF[e["mode"]] + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")
            a = len(ids); ids += tk(e["resp"] + "<|im_end|>"); spans.append((a, len(ids))); ids += tk("\n")
        x = torch.tensor([ids]).cuda(); hs = T.model(input_ids=x)[0][0]
        h = cap["h"][0].float(); hn = h / h.norm(dim=-1, keepdim=True)
        for a, b in spans:
            pos = torch.arange(a - 1, b - 1, device="cuda"); tg = x[0, a:b]
            ok = T.lm_head(hs[pos]).argmax(-1) == tg; agree.append(ok.float().mean().item())
            S.index_add_(0, tg[ok], hn[pos][ok]); N.index_add_(0, tg[ok], torch.ones(int(ok.sum()), device="cuda"))
            Sa.index_add_(0, tg, hn[pos]); Na.index_add_(0, tg, torch.ones(len(tg), device="cuda"))
    hk.remove(); del T; torch.cuda.empty_cache()
    U = torch.where(N[:, None] > 0, S / N.clamp(min=1)[:, None], Sa / Na.clamp(min=1)[:, None])
    have = (N > 0) | (Na > 0)
    print(f"teacher prototypes: {nconv} conversations, teacher top1==target {sum(agree) / len(agree):.3f}, tokens with proto {int(have.sum())}", flush=True)
    res = {"U": U.cpu(), "have": have.cpu()}
    if C["proto_cache"]: torch.save(res, C["proto_cache"])
    return res

_TV = {}   # (item index, response offset) -> (teacher final direction, teacher agrees with target); items are deterministic per seed
@torch.no_grad()
def teacher_rowvals(tok, items, rows, sel, tg_sel, n_turn=20):
    """EXACT per-row values: the base model WITH the document (system prompt, multi-turn, each turn rendered as a fresh non-thinking turn)
    teacher-forced on the same response; normalised final residual at the aligned position. Rows of non-cb items -> NaN."""
    from transformers import AutoModelForCausalLM
    out = torch.full((len(sel), 1024), float("nan"), device="cuda"); agree = torch.zeros(len(sel), dtype=torch.bool, device="cuda")
    need = defaultdict(list)
    for j, i in enumerate(sel):
        ii, pos = rows[i][0], rows[i][1]
        if items[ii]["kind"] != "cb": continue
        k = pos - items[ii]["_P0"]
        if (ii, k) in _TV: out[j], agree[j] = _TV[(ii, k)]
        else: need[ii].append((j, k))
    T = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).cuda().eval() if need else None
    cap = {}; hk = T.model.layers[23].register_forward_hook(lambda m, i, o: cap.__setitem__("h", o[0] if isinstance(o, tuple) else o)) if T is not None else None
    def tk(s): return tok(s, add_special_tokens=False).input_ids
    sys_ids = tk("<|im_start|>system\n" + SYS_GEN + "<|im_end|>\n"); its = sorted(need)
    for c in range(0, len(its), n_turn):
        ids = list(sys_ids); spans = []
        for ii in its[c:c + n_turn]:
            ids += tk("<|im_start|>user\n" + items[ii]["user"] + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")
            a = len(ids); ids += tk(items[ii]["resp"] + "<|im_end|>"); spans.append((ii, a)); ids += tk("\n")
        hs = T.model(input_ids=torch.tensor([ids]).cuda())[0][0]; h = cap["h"][0].float()
        for ii, a in spans:
            js = torch.tensor([j for j, _ in need[ii]], device="cuda"); ps = torch.tensor([a - 1 + k for _, k in need[ii]], device="cuda")
            hh = h[ps]; out[js] = hh / hh.norm(dim=-1, keepdim=True); agree[js] = T.lm_head(hs[ps]).argmax(-1) == tg_sel[js]
            for (j, k) in need[ii]: _TV[(ii, k)] = (out[j].clone(), agree[j].clone())
    if T is not None: hk.remove(); del T; torch.cuda.empty_cache()
    av = ~torch.isnan(out[:, 0])
    print(f"exact teacher values: rows {int(av.sum())}/{len(sel)}, teacher top1 == target on them {float(agree[av].float().mean()):.3f}", flush=True)
    return out, agree & av

def build(C):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    t0 = time.time(); rng = random.Random(C["seed"]); st = random.Random(C["seed"] + 1); st.sp_cot = C["sp_cot"]; st.ans_sep = C.get("ans_sep", False)
    tok = AutoTokenizer.from_pretrained(M)
    items, BX = make_items(C, rng)
    texts, rows = [], []
    for ii, it in enumerate(items):
        ids, rs = row_specs(it, tok, st)
        texts.append((ids, [p for p, _, _ in rs])); rows += [(ii, p, t, lab) for p, t, lab in rs]
    print("items", Counter(it["kind"] + "/" + it["mode"] for it in items), "rows", len(rows), "t", round(time.time() - t0), flush=True)
    P = teacher_protos(tok, C, rng); U = P["U"].cuda(); have = P["have"].cuda()
    model = AutoModelForCausalLM.from_pretrained(C["student"], dtype=torch.bfloat16).cuda().eval()
    X, H, T1 = forward_rows(model, tok, texts)
    tg = torch.tensor([r[2] for r in rows]).cuda(); ok = (T1 == tg)
    print("forward rows", X.shape, "t", round(time.time() - t0), flush=True)
    # ---- labels -> value rows / zero rows ----
    lab = [r[3] for r in rows]; w_item = [items[r[0]]["w"] for r in rows]
    okc = ok.cpu().tolist()
    tkey = [None] * len(rows); zero_w = [0.0] * len(rows); gen = [False] * len(rows)
    for i, l in enumerate(lab):
        if l[0] == "type": tkey[i] = l[1]
        elif l[0] == "ce_if_wrong":
            if l[1][0] == "ce" and not C["use_ce"]: zero_w[i] = 1.0 if okc[i] else 0.0
            else: tkey[i] = l[1] if not okc[i] else None; zero_w[i] = 1.0 if okc[i] else 0.0
        elif l[0] == "zero": zero_w[i] = l[1]
        elif l[0] == "zero_if_ok": zero_w[i] = l[1] if okc[i] else 0.0
        elif l[0] == "gen": gen[i] = True
    have_l = have.cpu().tolist(); tgl = tg.cpu().tolist()
    for i, k in enumerate(tkey):   # restrict answer units to the chosen relation set; drop rows without a teacher value
        if k and ((k[0] in ("lat", "ans", "oans") and k[1] not in C["lat_rels"]) or not have_l[tgl[i]]): tkey[i] = None
    hold = []; hold_key = []
    for i, k in enumerate(tkey):   # answer rows of held-out phrasings: excluded from the fit, used only to select the key design
        if k and k[0] == "lat" and items[rows[i][0]].get("ho"): hold.append(i); hold_key.append(k); tkey[i] = None; zero_w[i] = 0.0
    hsel_ans = torch.tensor(hold, dtype=torch.long).cuda()
    if C.get("ans_zero"):   # answer line after the model's own reasoning: the student already copies it (no unit); protect it with zero rows
        for i, k in enumerate(tkey):
            if k and k[0] == "ans": tkey[i] = None; zero_w[i] = 1.0 if okc[i] else 0.0
    acc = defaultdict(list)
    for i, k in enumerate(tkey):
        if k: acc[k].append(okc[i])
    cat_acc = defaultdict(list)
    for k, v in acc.items(): cat_acc[k[0]] += v
    print("student top1 on typed rows by category:", {c: (len(v), round(sum(v) / len(v), 3)) for c, v in cat_acc.items()}, flush=True)
    if C["mode"] == "residual":
        active = {k for k, v in acc.items() if sum(v) / len(v) < C["resid_thresh"]}
    else:
        active = set(acc)
    if len(active) > C["max_units"]:
        pri = sorted(active, key=lambda k: (-(len(acc[k]) - sum(acc[k])), str(k)))
        active = set(pri[:C["max_units"]])
    for i, k in enumerate(tkey):
        if k and k not in active:
            zero_w[i] = max(zero_w[i], 1.0) if okc[i] else 0.0; tkey[i] = None
    types = sorted(active, key=str); tid = {t: j for j, t in enumerate(types)}; nt = len(types)
    print("active units", nt, Counter(t[0] for t in types), flush=True)
    vsel = torch.tensor([i for i, k in enumerate(tkey) if k is not None]).cuda()
    ty = torch.tensor([tid[tkey[i]] for i in vsel.tolist()]).cuda()
    wv = torch.tensor([w_item[i] * (C["w_sp"] if tkey[i][0] == "sp" else 1.0) for i in vsel.tolist()]).cuda()[:, None]
    zsel = torch.tensor([i for i, w in enumerate(zero_w) if w > 0]).cuda(); wz = torch.tensor([zero_w[i] for i in zsel.tolist()]).cuda()[:, None]
    gsel = torch.tensor([i for i, g in enumerate(gen) if g]).cuda()
    Xv, Hv = X[vsel], H[vsel]; Xz = X[zsel]; G = X[gsel]
    Un = U / U.norm(dim=-1, keepdim=True).clamp(min=1e-6)
    if C.get("exact_values"):
        UT, okT = teacher_rowvals(tok, items, rows, vsel.tolist(), tg[vsel])
        cat_ok = {c: round(float(okT[torch.tensor([types[k][0] == c for k in ty.tolist()], device="cuda")].float().mean()), 3) for c in sorted({t[0] for t in types})}
        print("exact values usable (teacher agrees) by category:", cat_ok, flush=True)
    def values(Cx):
        if Cx["value_mode"] == "replace":       # new final state = teacher's final direction for the token, at the student's norm
            u = Un[tg[vsel]]; return Hv.norm(dim=-1, keepdim=True) * u - Hv
        if Cx["value_mode"] == "exact":         # new final state = the teacher's own final direction at this very position (fallback: token prototype)
            u = torch.where(okT[:, None], UT.nan_to_num(), Un[tg[vsel]]); return Hv.norm(dim=-1, keepdim=True) * u - Hv
        ubar = Un[have].mean(0); d = Un[tg[vsel]] - ubar; d = d / d.norm(dim=-1, keepdim=True)   # additive: token-specific part of the teacher's final direction
        return Cx["beta"] * Hv.norm(dim=-1, keepdim=True) * d
    print(f"value rows {len(vsel)}  zero rows {len(zsel)}  held-out answer rows {len(hsel_ans)}  generic rows {len(gsel)}", flush=True)
    mu = torch.cat([Xv, G]).mean(0); mh = mu / mu.norm()
    cent = torch.zeros(nt, 1024, device="cuda").index_add_(0, ty, Xv); cnt = torch.zeros(nt, device="cuda").index_add_(0, ty, torch.ones(len(ty), device="cuda"))
    cent /= cnt[:, None]
    Wd_ = Xv - cent[ty]; Gc = G - G.mean(0); Cg = Gc.T @ Gc / len(G)
    tcat = [t[0] for t in types]; rowcat = [tcat[k] for k in ty.tolist()]
    def keys(Cx):
        if Cx.get("catc"):   # category-centred keys: a_t = C_c^-1 (c_t - m_c), made orthogonal to mu_hat and to the category offset (m_c - mu),
            A = torch.zeros(nt, 1024, device="cuda")     # so the offset shared by all units of a category (e.g. the answer-position template) cannot drive them
            for c in sorted(set(tcat)):
                rm = torch.tensor([r == c for r in rowcat], device="cuda"); km = torch.tensor([t == c for t in tcat], device="cuda")
                mc = cent[km].mean(0); Wc = Wd_[rm]
                Cm = (Wc.T @ Wc / len(Wc) if Cx.get("catw", True) else Wd_.T @ Wd_ / len(Wd_)) + Cx["alphag"] * Cg
                Cm += Cx["shrink"] * torch.trace(Cm) / 1024 * torch.eye(1024, device="cuda")
                Ac = ((cent[km] - mc).double() @ torch.linalg.inv(Cm.double())).float()
                Q, _ = torch.linalg.qr(torch.stack([mh, (mc - mu) / (mc - mu).norm()], 1))
                Ac = Ac - (Ac @ Q) @ Q.T
                den = ((cent[km] - mc) * Ac).sum(1); den = den.clamp(min=0.1 * float(den.median()))
                A[km] = Ac * (Cx["kappa"] / den)[:, None]
            return A.bfloat16().float()
        if Cx.get("catw"):   # category-specific within-type whitening (answer / spelling / cloze / composition units each get their own nuisance covariance)
            A = torch.zeros(nt, 1024, device="cuda")
            for c in sorted(set(tcat)):
                rm = torch.tensor([r == c for r in rowcat], device="cuda"); km = torch.tensor([t == c for t in tcat], device="cuda")
                Wc = Wd_[rm]; Cm = Wc.T @ Wc / len(Wc) + Cx["alphag"] * Cg; Cm += Cx["shrink"] * torch.trace(Cm) / 1024 * torch.eye(1024, device="cuda")
                A[km] = ((cent[km] - mu).double() @ torch.linalg.inv(Cm.double())).float()
        else:
            Cm = Wd_.T @ Wd_ / len(Wd_) + Cx["alphag"] * Cg; Cm += Cx["shrink"] * torch.trace(Cm) / 1024 * torch.eye(1024, device="cuda")
            A = ((cent - mu).double() @ torch.linalg.inv(Cm.double())).float()
        A = A - (A @ mh)[:, None] * mh[None]
        den = ((cent - mu) * A).sum(1); den = den.clamp(min=0.1 * float(den.median()))
        return (A * (Cx["kappa"] / den)[:, None]).bfloat16().float()
    def solve(Cx, A):
        def acts(Xx): z = Xx @ A.T; return F.silu(z) * z
        Fv, Fz, Fg = acts(Xv), acts(Xz), acts(G)
        Mx = (Fv * wv).T @ Fv + Cx["lamg"] * Fg.T @ Fg * (float(wv.sum()) / len(Fg)) + (Fz * wz).T @ Fz
        Mx += Cx["ridge"] * torch.trace(Mx) / nt * torch.eye(nt, device="cuda")
        return torch.linalg.solve(Mx.double(), ((Fv * wv).T @ values(Cx)).double()).float().T * Cx["scale"]     # [1024, nt]
    Ly = model.model.layers[23].mlp
    W0g, W0d = Ly.gate_proj.weight.float(), Ly.down_proj.weight.float(); W0u = Ly.up_proj.weight.float()
    def quick_eval(A, Dn, sel):   # added units only (no neuron removal): top-1 after edit on rows sel
        out = []
        for j in range(0, len(sel), 8192):
            s_ = sel[j:j + 8192]; z = X[s_] @ A.T; out.append(model.lm_head(model.model.norm((H[s_] + (F.silu(z) * z) @ Dn.T).to(torch.bfloat16))).argmax(-1))
        return float((torch.cat(out) == tg[sel]).float().mean()) if len(sel) else float("nan")
    lat_v = vsel[torch.tensor([r == "lat" for r in rowcat], device="cuda")] if "lat" in tcat else vsel[:0]
    lat_idx = torch.tensor([j for j, t in enumerate(types) if t[0] == "lat"], device="cuda")
    lat_own = ty[torch.tensor([r == "lat" for r in rowcat], device="cuda")] if "lat" in tcat else ty[:0]
    hk_ok = [j for j, k in enumerate(hold_key) if k in tid]
    ho_sel = hsel_ans[torch.tensor(hk_ok, dtype=torch.long, device="cuda")] if hk_ok else hsel_ans[:0]
    ho_own = torch.tensor([tid[hold_key[j]] for j in hk_ok], dtype=torch.long, device="cuda")
    def keyid(A, sel, own):   # does the right answer unit have the largest pre-activation among answer units?
        if len(sel) == 0 or len(lat_idx) == 0: return float("nan")
        z = X[sel] @ A[lat_idx].T; return round(float((lat_idx[z.argmax(1)] == own).float().mean()), 3)
    best = None; vres = []
    for vi, var in enumerate(C.get("variants") or [{}]):
        Cx = dict(C); Cx.update(var); A = keys(Cx); Dn = solve(Cx, A)
        r = {"heldout_lat": round(quick_eval(A, Dn, hsel_ans), 3), "train_lat": round(quick_eval(A, Dn, lat_v), 3),
             "keyid_train": keyid(A, lat_v, lat_own), "keyid_heldout": keyid(A, ho_sel, ho_own),
             "generic_acc": round(quick_eval(A, Dn, gsel), 3), "zero_acc": round(quick_eval(A, Dn, zsel), 3)}
        print("variant", var, r, flush=True); vres.append((var, r))
        score_ = r["heldout_lat"] if r["heldout_lat"] == r["heldout_lat"] else r["train_lat"]
        if r["generic_acc"] >= C.get("min_generic_acc", 0.0) and r["zero_acc"] >= C.get("min_zero_acc", 0.0) and (best is None or score_ > best[0]): best = (score_, var, A, Dn)
    if best is None:   # no variant meets the side-effect constraints: take the one with the best generic accuracy
        var = max(vres, key=lambda vr: vr[1]["generic_acc"])[0]; Cx = dict(C); Cx.update(var); A = keys(Cx); best = (0, var, A, solve(Cx, A))
    print("chosen variant", best[1], flush=True); A, Dn = best[2], best[3]
    if not C["save"] and C.get("select_only"):
        del model; torch.cuda.empty_cache(); return {"chosen": best[1], "variants": vres}
    # ---- neuron repurposing + compensation ----
    Wg, Wu, Wdn = Ly.gate_proj.weight.float().clone(), Ly.up_proj.weight.float().clone(), Ly.down_proj.weight.float().clone()
    if C["mode"] == "residual":   # importance on generic text AND on fact contexts (do not overwrite neurons the student uses for facts)
        gg = torch.Generator(device="cuda").manual_seed(0)
        allfact = torch.cat([vsel, zsel]); sub = allfact[torch.randperm(len(allfact), generator=gg, device="cuda")[:len(G)]]
        Gi = torch.cat([G, X[sub]])
    else: Gi = G
    ph = F.silu(Gi @ Wg.T) * (Gi @ Wu.T)
    imp = ph.pow(2).mean(0) * Wdn.pow(2).sum(0)
    rep = torch.sort(torch.argsort(imp)[:nt]).values; keep = torch.tensor(sorted(set(range(Wg.shape[0])) - set(rep.tolist())), device="cuda")
    print("repurposed", nt, "importance share", round(float(imp[rep].sum() / imp.sum()), 4), flush=True)
    PK, PR = ph[:, keep].double(), ph[:, rep].double(); Ckk = PK.T @ PK
    dWK = ((Wdn[:, rep].double() @ (PR.T @ PK)) @ torch.linalg.inv(Ckk + C["comp_reg"] * torch.trace(Ckk) / len(keep) * torch.eye(len(keep), dtype=torch.float64, device="cuda"))).float()
    nWg, nWu, nWd = Wg.clone(), Wu.clone(), Wdn.clone()
    nWg[rep] = A; nWu[rep] = A; nWd[:, rep] = Dn; nWd[:, keep] = Wdn[:, keep] + dWK
    nWg, nWu, nWd = nWg.bfloat16().float(), nWu.bfloat16().float(), nWd.bfloat16().float()
    def newmlp(x): return (F.silu(x @ nWg.T) * (x @ nWu.T)) @ nWd.T
    def oldmlp(x): return (F.silu(x @ Wg.T) * (x @ Wu.T)) @ Wdn.T
    def top1(h): return model.lm_head(model.model.norm(h.to(torch.bfloat16))).argmax(-1)
    # ---- diagnostics (exact single-layer recomputation) ----
    rep_ = {}
    for name, sel in [("value", vsel), ("zero", zsel), ("generic", gsel)]:
        hs = []; hn = []
        for j in range(0, len(sel), 8192):
            s_ = sel[j:j + 8192]; x = X[s_]; h = H[s_]
            hs.append(top1(h)); hn.append(top1(h + newmlp(x) - oldmlp(x)))
        hs, hn = torch.cat(hs), torch.cat(hn); t_ = tg[sel]
        rep_[name] = {"n": len(sel), "acc_before": round(float((hs == t_).float().mean()), 3), "acc_after": round(float((hn == t_).float().mean()), 3),
                      "changed": round(float((hs != hn).float().mean()), 4)}
        if name == "value":
            cats = [types[k][0] for k in ty.tolist()]
            for c in sorted(set(cats)):
                m_ = torch.tensor([cc_ == c for cc_ in cats], device="cuda")
                rep_[f"value/{c}"] = {"n": int(m_.sum()), "before": round(float((hs[m_] == t_[m_]).float().mean()), 3), "after": round(float((hn[m_] == t_[m_]).float().mean()), 3)}
    print("construction fit:", json.dumps(rep_), flush=True)
    if C["save"]:
        with torch.no_grad():
            Ly.gate_proj.weight.copy_(nWg.to(torch.bfloat16)); Ly.up_proj.weight.copy_(nWu.to(torch.bfloat16)); Ly.down_proj.weight.copy_(nWd.to(torch.bfloat16))
        model.save_pretrained(C["out"]); tok.save_pretrained(C["out"])
        torch.save({"types": types, "rep": rep.cpu(), "A": A.cpu(), "D": Dn.cpu(), "fit": rep_}, C["out"] + "/construction_meta.pt")
        print("saved", C["out"], "t", round(time.time() - t0), flush=True)
    del model; torch.cuda.empty_cache()
    rep_["chosen"] = best[1]; rep_["variants"] = vres
    return rep_
