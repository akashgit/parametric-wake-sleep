"""WAKE (shared by all three models). The base model WITH the document in context:
  A  forward atomic queries (retrieval-focused prompt, all train phrasings x {greedy answer-only, 2 sampled CoT}) -> self-consistency beliefs
  R  inverse relation (mentee) by cycle-consistency / Bayes inversion of the model's own forward answer distribution
  B  compositions by chaining the model's own beliefs
  E  evidence-focused re-asking on every phrasing -> responses that agree with the belief become targets
  N  NEW synthetic documents (new people whose mentor / birth city are entities of this world): the model reads them (beliefs),
     then answers composed questions with both documents in context; agreeing responses become targets
  G  GSM8K-train traces of the doc-conditioned model (top-20 logprobs) for retention
Targets = model outputs only. gold() is used only for printed diagnostics."""
import json, time, sys, os, re, random, math
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.getcwd())
from cc import *

def main():
    import torch
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    t0 = time.time(); tok = AutoTokenizer.from_pretrained(M)
    try:
        import fla; print("fla available", fla.__version__)
    except Exception as e: print("no fla", e)
    llm = LLM(M, gpu_memory_utilization=0.6, max_model_len=8192, seed=0, enable_prefix_caching=True)
    print("vllm load", round(time.time() - t0), flush=True)

    def gen(prompts, sp):
        return llm.generate(prompts, sp, use_tqdm=False)
    def ask(items, ncot=2, seed=1):
        """items: (key, ti, question, system). returns key -> list of (mode, ti, text)"""
        lat = [chat(tok, q + SUF["latent"], system=s) for _, _, q, s in items]
        cot = [chat(tok, q + SUF["cot"], system=s) for _, _, q, s in items]
        o1 = gen(lat, SamplingParams(temperature=0, max_tokens=40))
        o2 = gen(cot, SamplingParams(temperature=0.7, top_p=0.95, n=ncot, max_tokens=200, seed=seed))
        out = defaultdict(list)
        for (k, ti, q, s), a, b in zip(items, o1, o2):
            out[k].append(("latent", ti, a.outputs[0].text.strip()))
            for c in b.outputs: out[k].append(("cot", ti, c.text.strip()))
        return out
    def ans(mode, t, typ, exc, extra=()):
        if mode == "latent": return canon(final_part("latent", t), typ, exc, extra)
        f = re.findall(r"Answer:\s*(.*)", t); return canon(f[-1], typ, exc, extra) if f else None

    belief = {}; diag = {}; votes = {}
    # ---------- A: forward atomic beliefs ----------
    for rel in FORWARD:
        subs = CITIES if rel == "country" else PEOPLE; at = REL[rel][1]
        out = ask([(n, ti, T.format(n=n), SYS(excerpt_any([n]))) for n in subs for ti, T in enumerate(TRAIN_T[rel])])
        belief[rel] = {}; votes[rel] = {}
        for n in subs:
            v = Counter(a for m, ti, t in out[n] for a in [ans(m, t, at, (n,))] if a)
            belief[rel][n] = v.most_common(1)[0][0] if v else None; votes[rel][n] = dict(v)
        each = [ans(m, t, at, (n,)) == gold(rel, n) for n in subs for m, ti, t in out[n]]
        diag[rel] = {"vote_acc(gold diag)": round(sum(belief[rel][n] == gold(rel, n) for n in subs) / len(subs), 3),
                     "single_response_acc": round(sum(each) / len(each), 3)}
        print("A", rel, diag[rel], "t", round(time.time() - t0), flush=True)
    # ---------- R: inverse relation by cycle-consistency over the model's own forward answers ----------
    # mentee(Y) = the Z whose forward answer distribution puts most mass on Y (Bayes inversion, uniform prior over Z).
    # This is exactly the cycle check "Z is Y's mentee iff the awake model, asked who mentored Z, answers Y", over all candidates.
    VL = torch.zeros(len(PEOPLE), len(PEOPLE))
    for zi, z in enumerate(PEOPLE):
        v = votes["mentor"][z]; N = sum(v.values())
        for yi, y in enumerate(PEOPLE): VL[zi, yi] = math.log((v.get(y, 0) + 0.5) / (N + 0.5 * (len(PEOPLE) - 1)))
    VL.fill_diagonal_(-1e9)
    post = torch.softmax(VL, dim=0)
    belief["mentee"] = {}; conf = {}
    for yi, y in enumerate(PEOPLE):
        c, zi = post[:, yi].max(0); conf[y] = round(c.item(), 3); belief["mentee"][y] = PEOPLE[zi]
    diag["mentee"] = {"acc(gold diag)": round(sum(belief["mentee"][y] == gold("mentee", y) for y in PEOPLE) / len(PEOPLE), 3),
                      "mean_conf": round(sum(conf.values()) / len(conf), 3), "conf<0.5": sum(c < 0.5 for c in conf.values()),
                      "injective": len(set(belief["mentee"].values()))}
    print("R mentee", diag["mentee"], flush=True)
    # ---------- B: compositions by chaining the model's own beliefs ----------
    paths = {}
    for rel, (st, at, ch) in REL.items():
        for n in (CITIES if st == "city" else PEOPLE):
            x = n; path = [n]
            for r in ch:
                x = belief[r].get(x) if x else None; path.append(x)
            if x is not None:
                paths[(rel, n)] = path
                if rel not in FORWARD + ["mentee"]: belief.setdefault(rel, {})[n] = x
    for rel in REL:
        if rel in FORWARD + ["mentee"]: continue
        ks = [n for (r, n) in paths if r == rel]
        diag[rel] = {"kept": len(ks), "acc(gold diag)": round(sum(belief[rel][n] == gold(rel, n) for n in ks) / max(1, len(ks)), 3)}
    print("B", {r: diag[r] for r in REL if r not in FORWARD + ["mentee"]}, flush=True)
    # ---------- E: evidence-focused re-asking on every phrasing -> targets ----------
    items_m, items_o = [], []
    for (rel, n), path in paths.items():
        hint = rel.startswith("mentee")
        for ti, T in enumerate(TRAIN_T[rel]):
            (items_m if hint else items_o).append(((rel, n), ti, T.format(n=n), SYS(evidence(path), hint=hint)))
    out = ask(items_o, ncot=3, seed=2); out.update(ask(items_m, ncot=6, seed=3))
    ex = []; stats = Counter(); agree = defaultdict(list)
    for (rel, n), path in paths.items():
        fin = path[-1]; at = REL[rel][1]; exc = tuple(path[:-1])
        for ti, T in enumerate(TRAIN_T[rel]):
            q = T.format(n=n); rs = [(m, t) for m, i, t in out[(rel, n)] if i == ti]
            for m, t in rs: agree[rel].append(ans(m, t, at, exc) == fin)
            lat = [t for m, t in rs if m == "latent" and ans(m, t, at, exc) == fin and len(t) < 70 and not BAD.search(t)]
            ex.append({"kind": "cb", "rel": rel, "n": n, "mode": "latent", "q": q, "resp": lat[0] if lat else fin, "fin": fin}); stats["lat_teacher" if lat else "lat_bare"] += 1
            cots = sorted({t for m, t in rs if m == "cot" and ans(m, t, at, exc) == fin and not BAD.search(t) and len(t) < 600}, key=len)
            for t in cots[:2]: ex.append({"kind": "cb", "rel": rel, "n": n, "mode": "cot", "q": q, "resp": t, "fin": fin}); stats["cot"] += 1
            if not cots: stats["cot_missing"] += 1
    diag["evidence_agreement"] = {r: round(sum(v) / len(v), 3) for r, v in agree.items()}
    print("E agreement with belief", diag["evidence_agreement"], flush=True)
    print("E examples", len(ex), dict(stats), "t", round(time.time() - t0), flush=True)
    # ---------- about ----------
    reqs = [(n, T.format(n=n)) for n in PEOPLE for T in ABOUT_T]
    outs = gen([chat(tok, q, system=SYS(excerpt_any([n]))) for n, q in reqs], SamplingParams(temperature=0.7, top_p=0.95, n=3, max_tokens=250, seed=4))
    na = 0
    for (n, q), o in zip(reqs, outs):
        for c in o.outputs:
            t = c.text.strip(); need = [belief[r][n] for r in ("city", "prof", "mentor")]
            if all(x and hit(x, t) for x in need) and c.finish_reason == "stop" and not BAD.search(t):
                ex.append({"kind": "cb", "rel": "about", "n": n, "mode": "about", "q": q, "resp": t, "fin": ""}); na += 1; break
    print("about kept", na, "/", len(reqs), flush=True)
    # ---------- N: synthetic new documents -> composition curriculum ----------
    ND = make_newdocs(seed=1000, n_docs=120, n_people=8, phr="mix")
    json.dump(ND, open("train_newdocs.json", "w"))
    nb = {}   # new person -> {rel: belief}
    items = []
    RT = {"city": [TRAIN_T["city"][0], TRAIN_T["city"][3]], "prof": [TRAIN_T["prof"][0], TRAIN_T["prof"][1]], "mentor": [TRAIN_T["mentor"][0], TRAIN_T["mentor"][1]]}
    for di, d in enumerate(ND):
        for nm in d["people"]:
            for rel, ts in RT.items():
                for ti, T in enumerate(ts): items.append((di, nm, rel, ti, chat(tok, user_doc(d["doc"], T.format(n=nm) + SUF["latent"]))))
    o = gen([it[-1] for it in items], SamplingParams(temperature=0, max_tokens=40))
    rv = defaultdict(list); read_resp = defaultdict(list)
    for (di, nm, rel, ti, _), oo in zip(items, o):
        t = oo.outputs[0].text.strip(); typ = {"city": "city", "prof": "prof", "mentor": "person"}[rel]
        a = canon(final_part("latent", t), typ, (nm,)); rv[(nm, rel)].append(a); read_resp[(nm, rel)].append((ti, t, a))
    nread_ok = Counter()
    for (nm, rel), v in rv.items():
        if v[0] is not None and all(x == v[0] for x in v): nb.setdefault(nm, {})[rel] = v[0]
    allnew = {nm: (di, f) for di, d in enumerate(ND) for nm, f in d["people"].items()}
    for nm, (di, f) in allnew.items():
        for rel in RT: nread_ok[rel] += nb.get(nm, {}).get(rel) == f[rel]
    print("N reading beliefs (agree across 2 phrasings) correct vs generator:", {r: round(c / len(allnew), 3) for r, c in nread_ok.items()}, flush=True)
    # extended beliefs (old world + new-doc people)
    BX = {"mentor": dict(belief["mentor"]), "city": dict(belief["city"]), "prof": dict(belief["prof"]), "country": dict(belief["country"])}
    for nm, b in nb.items():
        for r in ("mentor", "city", "prof"):
            if r in b: BX[r][nm] = b[r]
    cpaths = {}
    for nm, b in nb.items():
        if "mentor" in b:
            m_ = b["mentor"]
            if belief["city"].get(m_): cpaths[("mentor_city", nm)] = [nm, m_, belief["city"][m_]]
            if belief["prof"].get(m_): cpaths[("mentor_prof", nm)] = [nm, m_, belief["prof"][m_]]
            if belief["mentor"].get(m_): cpaths[("mentor_mentor", nm)] = [nm, m_, belief["mentor"][m_]]
        if "city" in b and belief["country"].get(b["city"]): cpaths[("birth_country", nm)] = [nm, b["city"], belief["country"][b["city"]]]
    rng = random.Random(7); citems = []
    for (rel, nm), path in cpaths.items():
        di = allnew[nm][0]; sents = SENTS + split_sents(ND[di]["doc"])
        for ti in rng.sample(range(len(TRAIN_T[rel])), 2):
            citems.append(((rel, nm), ti, TRAIN_T[rel][ti].format(n=nm), SYS(evidence(path, sents), nd=ND[di]["doc"])))
    cout = ask(citems, ncot=3, seed=5)
    cagree = defaultdict(list); ncomp = Counter(); cgold = defaultdict(list)
    for (key, ti, q, _) in citems:
        rel, nm = key; path = cpaths[key]; fin = path[-1]; at = REL[rel][1]; di = allnew[nm][0]
        cgold[rel].append(fin == gold(rel, nm, ND[di]["people"]))
        rs = [(m, t) for m, i, t in cout[key] if i == ti]
        for m, t in rs: cagree[rel].append(ans(m, t, at, tuple(path[:-1])) == fin)
        lat = [t for m, t in rs if m == "latent" and ans(m, t, at, tuple(path[:-1])) == fin and len(t) < 70 and not BAD.search(t)]
        ex.append({"kind": "comp", "rel": rel, "n": nm, "di": di, "mode": "latent", "q": q, "resp": lat[0] if lat else fin, "fin": fin}); ncomp["lat"] += 1
        cots = sorted({t for m, t in rs if m == "cot" and ans(m, t, at, tuple(path[:-1])) == fin and not BAD.search(t) and len(t) < 600 and claims_ok(t, BX)}, key=len)
        if cots: ex.append({"kind": "comp", "rel": rel, "n": nm, "di": di, "mode": "cot", "q": q, "resp": cots[0], "fin": fin}); ncomp["cot"] += 1
    # reading examples (new doc only, the scorer's --doc format): the model's own agreeing answers
    for (nm, rel), lst in read_resp.items():
        if rel not in nb.get(nm, {}): continue
        for ti, t, a in lst:
            if a == nb[nm][rel] and len(t) < 70:
                ex.append({"kind": "read", "rel": rel, "n": nm, "di": allnew[nm][0], "mode": "latent", "q": RT[rel][ti].format(n=nm), "resp": t, "fin": a}); ncomp["read"] += 1
    diag["comp_agreement"] = {r: round(sum(v) / len(v), 3) for r, v in cagree.items()}
    diag["comp_chain_acc(gold diag)"] = {r: round(sum(v) / len(v), 3) for r, v in cgold.items()}
    print("N composition: teacher agreement", diag["comp_agreement"], "chain acc", diag["comp_chain_acc(gold diag)"], "examples", dict(ncomp), "t", round(time.time() - t0), flush=True)
    # ---------- G: general-ability traces (doc-conditioned model) on GSM8K train, self-consistency filtered ----------
    gi = gsm_data(800, split="train")
    ps = [chat(tok, g["q"] + GSM_SUF, system=SYS_GEN) for g in gi]
    og = gen(ps, SamplingParams(temperature=0, max_tokens=1000, logprobs=20))
    os_ = gen(ps, SamplingParams(temperature=0.7, top_p=0.95, n=3, max_tokens=1000, seed=6))
    kl = []; acc_all = []; kept_acc = []
    for g, a, b in zip(gi, og, os_):
        t = a.outputs[0].text; v = num(boxed(t)); sv = [num(boxed(c.text)) for c in b.outputs]
        acc_all.append(gsm_correct(g, t))
        if v is not None and a.outputs[0].finish_reason == "stop" and sum(x is not None and abs(x - v) < 1e-6 for x in sv) >= 2 and not re.search(r"document", t, re.I):
            o_ = a.outputs[0]; ids = list(o_.token_ids); kept_acc.append(gsm_correct(g, t))
            tk_i = torch.zeros(len(ids), 20, dtype=torch.int32); tk_l = torch.full((len(ids), 20), -1e4)
            for j, dd in enumerate(o_.logprobs):
                top = sorted(dd.items(), key=lambda kv: -kv[1].logprob)[:20]
                for k, (tid, lp) in enumerate(top): tk_i[j, k] = tid; tk_l[j, k] = lp.logprob
            kl.append({"user": g["q"] + GSM_SUF, "resp": t, "resp_ids": ids, "top_ids": tk_i, "top_lp": tk_l.half()})
    torch.save(kl, "gsm_kl.pt")
    print("G gsm kept", len(kl), "/", len(gi), "teacher greedy acc (diag)", round(sum(acc_all) / len(acc_all), 3),
          "kept acc (diag)", round(sum(kept_acc) / max(1, len(kept_acc)), 3), flush=True)
    json.dump({"examples": ex, "belief": belief, "newbelief": nb, "BX": BX, "diag": diag, "conf": conf, "votes": votes}, open("wake.json", "w"))
    random.seed(0)
    for e in random.sample([e for e in ex if e["mode"] == "cot"], 6) + random.sample([e for e in ex if e["kind"] == "comp" and e["mode"] == "cot"], 4):
        print("----", e["kind"], e["rel"], e["q"], "\n", e["resp"][:300])
    print("counts", Counter((e["kind"], e["mode"]) for e in ex))
    print("total", round(time.time() - t0))

if __name__ == "__main__":
    main()
