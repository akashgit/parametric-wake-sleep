"""SLEEP phase: train the doc-free student on verified wake traces (CE on teacher responses), with retention by token-level KL
to the doc-conditioned teacher's top-20 distribution on GSM8K-train traces; then evaluate without the document."""
import json, time, sys, os, re, random, math
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.path.expanduser("~/wsp/fagent")); os.chdir(os.path.expanduser("~/wsp/fagent"))
from common import *
MLP = ["gate_proj", "up_proj", "down_proj"]
BASE = dict(param="lora", targets=MLP, r=64, alpha=128, lr=2e-4, epochs=3, bs=32, doc_lm=0, gsm_kl=600, gsm_w=1.0, gsm_sft=False,
            seed=0, modes=("latent", "cot", "about"), gsm_eval=1319, layers=None, eval_world=False, extra_t=True, fill_cot=True, null_frac=0.5,
            mentee_extra=True, drop_t=())
CFGS = [dict(tag="v7a", null_frac=0.75, drop_t=("Whose mentor was",)), dict(tag="v7b", null_frac=0.5, drop_t=("Whose mentor was",))]
EVAL_ONLY = []
EXTRA_T = {"mentor": ["From whom did {n} learn the trade?", "By whom was {n} mentored?", "Under whose mentorship did {n} study?", "With whom did {n} apprentice?",
                      "Name {n}'s mentor.", "Who acted as {n}'s mentor?"],
           "mentee": ["Who did {n} take on as an apprentice?", "Who received mentorship from {n}?", "To whom was {n} a mentor?", "Who studied under the guidance of {n}?"]}

_P = "(" + "|".join(re.escape(p) for p in PEOPLE) + ")"; _C = "(" + "|".join(re.escape(c) for c in CITIES) + ")"; _K = "(" + "|".join(re.escape(k) for k in COUNTRIES) + ")"
_V = r"(?:mentored|trained|taught|guided)"
CLAIMS = [  # (regex, kind, index of mentee/subject group, index of object group)
    (rf"{_P},? (?:who )?(?:was|is|had been|has been) {_V} by {_P}", "mentor", 1, 2),
    (rf"{_P},? (?:who )?(?:mentored|mentors|trained|taught|guided) {_P}", "mentor", 2, 1),
    (rf"{_P},? (?:who )?(?:is|was) (?:the |a |an )?(?:mentor|teacher|trainer) (?:of|to|for) {_P}", "mentor", 2, 1),
    (rf"{_P},? (?:who )?(?:is|was) (?:the |a |an )?(?:mentee|apprentice|student|protégé|protege) (?:of|under|to|for) {_P}", "mentor", 1, 2),
    (rf"{_P},? (?:is|was) the (?:person|one|individual) (?:who (?:was|is) |that (?:was|is) )?{_V} by {_P}", "mentor", 1, 2),
    (rf"{_P},? (?:is|was) the (?:person|one|individual) (?:who|that) (?:mentored|trained|taught|guided) {_P}", "mentor", 2, 1),
    (rf"{_P},? (?:who )?(?:is|was) (?:a )?(?:mentee|apprentice|student) (?:who )?(?:was )?{_V} by {_P}", "mentor", 1, 2),
    (rf"{_P},? (?:who )?(?:trained|learned|studied|apprenticed) under {_P}", "mentor", 1, 2),
    (rf"{_P}'s mentor (?:is|was) {_P}", "mentor", 1, 2),
    (rf"{_P}'s (?:mentee|apprentice|protégé|student) (?:is|was) {_P}", "mentor", 2, 1),
    (rf"{_P},? (?:who )?(?:was|is) born in {_C}", "city", 1, 2),
    (rf"{_C},? (?:which )?(?:is|was) (?:a city )?(?:located )?in {_K}", "country", 1, 2),
]
def claims_ok(text, B):
    """True iff no relational claim in a model-written rationale contradicts the teacher's own verified (forward) beliefs."""
    for rx, kind, i, j in CLAIMS:
        for m in re.finditer(rx, text):
            if B[kind].get(m.group(i)) != m.group(j): return False
    return True

def fix_mentee(D, TRAIN_T, SUF):
    """Inverse beliefs: the teacher's sampled-answer distribution (30 responses x 10 phrasings) is the primary expert of the Bayes
    inversion, the exact single-phrasing log-likelihood breaks ties. Examples of persons whose inverse belief changes are rebuilt
    with bare (teacher-derived) answers."""
    import torch
    B = D["belief"]; V = D["votes"]["mentor"]; LL = torch.load("bayes_LL.pt")["LL"]
    new = {}
    for yi, y in enumerate(PEOPLE):
        sc = [((V[z].get(y, 0) + 0.5) / (sum(V[z].values()) + 0.5 * 47), LL[zi, yi].item()) for zi, z in enumerate(PEOPLE)]
        zi = max((k for k in range(48) if PEOPLE[k] != y), key=lambda k: sc[k]); new[y] = PEOPLE[zi]
    changed = [y for y in PEOPLE if new[y] != B["mentee"].get(y)]
    print("mentee beliefs changed by vote-primary rule:", len(changed), flush=True)
    ex = [e for e in D["examples"] if not (e["rel"].startswith("mentee") and e["n"] in changed)]
    for y in changed:
        z = new[y]
        for rel, fin in [("mentee", z), ("mentee_city", B["city"][z]), ("mentee_prof", B["prof"][z])]:
            for T in TRAIN_T[rel]: ex.append({"rel": rel, "n": y, "mode": "latent", "user": T.format(n=y) + SUF["latent"], "resp": fin})
    B["mentee"] = new; D["examples"] = ex
    return D

def train_one(CFG):
    import torch, torch.nn.functional as F
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from wake import TRAIN_T
    t0 = time.time(); rng = random.Random(CFG["seed"]); torch.manual_seed(CFG["seed"])
    M = "Qwen/Qwen3.5-0.8B"; tok = AutoTokenizer.from_pretrained(M)
    D = fix_mentee(json.load(open("wake_traces.json")), TRAIN_T, SUF); B = D["belief"]
    ex = [e for e in D["examples"] if e["mode"] in CFG["modes"] or (CFG["gsm_sft"] and e["mode"] == "gsm")]
    from collections import Counter
    n0 = Counter(e["mode"] + "/" + e["rel"].split("_")[0] for e in ex)
    ex = [e for e in ex if e["mode"] == "gsm" or claims_ok(e["resp"], B)]
    n1 = Counter(e["mode"] + "/" + e["rel"].split("_")[0] for e in ex)
    print("claim-hygiene kept", {k: f"{n1[k]}/{n0[k]}" for k in n0}, flush=True)
    if CFG["extra_t"]:   # extra phrasings (wh-word + preposition fronted); targets = teacher beliefs / teacher CoTs for the same query
        add = []
        for rel, temps in EXTRA_T.items():
            for n in PEOPLE:
                fin = B[rel].get(n)
                if not fin: continue
                cots = [e["resp"] for e in ex if e["rel"] == rel and e["n"] == n and e["mode"] == "cot"]
                for T in temps:
                    add.append({"rel": rel, "n": n, "mode": "latent", "user": T.format(n=n) + SUF["latent"], "resp": fin})
                    if cots and "cot" in CFG["modes"]: add.append({"rel": rel, "n": n, "mode": "cot", "user": T.format(n=n) + SUF["cot"], "resp": rng.choice(cots)})
        ex += add; print("extra-phrasing examples", len(add), flush=True)
    if CFG["mentee_extra"]:   # targeted wake pass for the inverse relation (wake_mentee.py), same claim hygiene
        xm = [e for e in json.load(open("wake_mentee.json")) if claims_ok(e["resp"], B) and e["n"] in B["mentee"]]
        ex += xm; print("targeted mentee CoTs added", len(xm), flush=True)
    if CFG["fill_cot"]:   # phrasings lacking a hygiene-passing teacher CoT borrow one from a sibling phrasing of the same query
        have = {(e["rel"], e["n"], e["user"]) for e in ex if e["mode"] == "cot"}
        pool = {}
        for e in ex:
            if e["mode"] == "cot": pool.setdefault((e["rel"], e["n"]), []).append(e["resp"])
        add = []
        for e in ex:
            if e["mode"] != "latent": continue
            u = e["user"].replace(SUF["latent"], SUF["cot"])
            if (e["rel"], e["n"], u) not in have and (e["rel"], e["n"]) in pool:
                add.append({"rel": e["rel"], "n": e["n"], "mode": "cot", "user": u, "resp": rng.choice(pool[(e["rel"], e["n"])])}); have.add((e["rel"], e["n"], u))
        ex += add; print("fill_cot added", len(add), Counter(a["rel"] for a in add), flush=True)
    if CFG["drop_t"]:   # drop phrasings that form a bag-of-words minimal pair with an opposite-direction query
        n_before = len(ex); ex = [e for e in ex if not any(e["user"].startswith(p) for p in CFG["drop_t"])]
        print("dropped confusable phrasings", n_before - len(ex), flush=True)
    KL = torch.load("gsm_kl.pt") if CFG["gsm_kl"] or CFG["null_frac"] else []
    from collections import Counter
    print(CFG["tag"], "train examples", len(ex), Counter(e["mode"] for e in ex), "gsm_kl pool", len(KL), flush=True)
    def enc_chat(e):
        p = tok(chat(tok, e["user"]), add_special_tokens=False).input_ids; r = tok(e["resp"] + "<|im_end|>", add_special_tokens=False).input_ids
        return {"ids": p + r, "lab": [-100] * len(p) + r, "kl": None}
    def enc_doc():
        S = SENTS[:]; rng.shuffle(S); ids = tok(" ".join(S[:40]), add_special_tokens=False).input_ids
        return {"ids": ids, "lab": ids[:], "kl": None}
    def enc_kl(k):
        p = tok(chat(tok, k["user"]), add_special_tokens=False).input_ids; r = k["resp_ids"]
        return {"ids": p + r, "lab": [-100] * (len(p) + len(r)), "kl": (len(p), k["top_ids"].long(), k["top_lp"].float())}
    model = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).cuda()
    PROJ = {}
    if CFG["null_frac"]:
        # activation statistics on general text (GSM8K-train prompts + teacher responses): uncentered second moment of the inputs
        # of every MLP projection; LoRA input matrices are kept orthogonal to the top `null_frac` eigen-directions.
        stats = {}; hooks = []
        def mk(name):
            def f(mod, inp, out):
                x = inp[0].detach().reshape(-1, inp[0].shape[-1]).float()
                stats[name] = stats.get(name, 0) + x.T @ x
            return f
        for name, mod in model.named_modules():
            if name.endswith("mlp.gate_proj") or name.endswith("mlp.down_proj"): hooks.append(mod.register_forward_hook(mk(name)))
        with torch.no_grad():
            for k in KL[:200]:
                ids = tok(chat(tok, k["user"]), add_special_tokens=False).input_ids + k["resp_ids"]
                model(input_ids=torch.tensor([ids]).cuda())
        for h in hooks: h.remove()
        for name, C in stats.items():
            ev, U = torch.linalg.eigh(C); d = C.shape[0]; kk = int(CFG["null_frac"] * d)
            Uk = U[:, -kk:]; P = torch.eye(d, device=C.device) - Uk @ Uk.T
            energy = (ev[-kk:].sum() / ev.sum()).item()
            PROJ[name] = P
            if name.endswith("gate_proj"): PROJ[name[:-len("gate_proj")] + "up_proj"] = P     # up_proj shares gate_proj's input
            if "layers.0." in name or "layers.12." in name: print("null-space", name, "k", kk, "energy removed", round(energy, 4), flush=True)
        del stats
    if CFG["param"] == "lora":
        from peft import LoraConfig, get_peft_model
        model = get_peft_model(model, LoraConfig(r=CFG["r"], lora_alpha=CFG["alpha"], target_modules=CFG["targets"], lora_dropout=0.0,
                                                 layers_to_transform=CFG["layers"]))
    params = [p for p in model.parameters() if p.requires_grad]
    print("trainable", round(sum(p.numel() for p in params) / 1e6, 2), "M", flush=True)
    lora_proj = []
    if PROJ:
        for name, mod in model.named_modules():
            if hasattr(mod, "lora_A") and "default" in getattr(mod, "lora_A", {}):
                key = name.replace("base_model.model.", "", 1)
                if key in PROJ: lora_proj.append((mod.lora_A["default"].weight, PROJ[key]))
        print("null-space projected LoRA modules", len(lora_proj), flush=True)
    def project():
        with torch.no_grad():
            for Wt, P in lora_proj: Wt.copy_((Wt.float() @ P).to(Wt.dtype))
    project()
    opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=0.0)
    n_per_epoch = len(ex) + CFG["doc_lm"] + CFG["gsm_kl"]; steps = CFG["epochs"] * n_per_epoch // CFG["bs"]
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * 0.5 * (1 + math.cos(math.pi * min(s, steps) / steps)))
    model.train(); step = 0; base = model.get_base_model() if CFG["param"] == "lora" else model
    for ep in range(CFG["epochs"]):
        items = [("ex", e) for e in ex] + [("doc", None)] * CFG["doc_lm"] + [("kl", KL[rng.randrange(len(KL))]) for _ in range(CFG["gsm_kl"])]; rng.shuffle(items)
        for b in range(0, len(items) - CFG["bs"] + 1, CFG["bs"]):
            seqs = []
            for k, e in items[b:b + CFG["bs"]]: seqs.append(enc_chat(e) if k == "ex" else enc_doc() if k == "doc" else enc_kl(e))
            seqs.sort(key=lambda s: len(s["ids"]))
            n_ce = sum(sum(1 for v in s["lab"][1:] if v != -100) for s in seqs); n_kl = sum(len(s["kl"][1]) for s in seqs if s["kl"])
            mbs = []; cur = []
            for s in seqs:
                if cur and (len(cur) + 1) * len(s["ids"]) > 6000: mbs.append(cur); cur = []
                cur.append(s)
            mbs.append(cur)
            opt.zero_grad(); tot_ce = tot_kl = 0.0
            for mb in mbs:
                L = max(len(s["ids"]) for s in mb); pad = tok.pad_token_id
                x = torch.tensor([s["ids"] + [pad] * (L - len(s["ids"])) for s in mb]).cuda()
                y = torch.tensor([s["lab"] + [-100] * (L - len(s["lab"])) for s in mb]).cuda()
                am = torch.tensor([[1] * len(s["ids"]) + [0] * (L - len(s["ids"])) for s in mb]).cuda()
                h = base.model(input_ids=x, attention_mask=am)[0]
                loss = 0.0
                sel = y[:, 1:] != -100
                if sel.any():
                    lg = base.lm_head(h[:, :-1][sel]).float()
                    lce = F.cross_entropy(lg, y[:, 1:][sel], reduction="sum") / max(1, n_ce); loss = loss + lce; tot_ce += lce.item()
                for bi, s in enumerate(mb):
                    if not s["kl"]: continue
                    pl, ti, tl = s["kl"]; T = len(ti)
                    lg = base.lm_head(h[bi, pl - 1: pl - 1 + T]).float(); ls = torch.log_softmax(lg, -1)
                    pt = torch.softmax(tl.cuda(), -1)
                    lkl = -(pt * ls.gather(1, ti.cuda())).sum() / max(1, n_kl) * CFG["gsm_w"]; loss = loss + lkl; tot_kl += lkl.item()
                loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); step += 1; project()
            if step % 100 == 0: print(f"{CFG['tag']} ep {ep} step {step}/{steps} ce {tot_ce:.4f} kl {tot_kl:.4f} t {time.time() - t0:.0f}", flush=True)
    if CFG["param"] == "lora": model = model.merge_and_unload()
    save = "ckpt_" + CFG["tag"]
    model.save_pretrained(save); tok.save_pretrained(save); print("saved", save, "t", round(time.time() - t0), flush=True)
    del model, opt, base; import gc; gc.collect(); torch.cuda.empty_cache()
    return save

def main():
    import subprocess
    wd = os.path.expanduser("~/wsp/fagent")
    for path, tag, modes in EVAL_ONLY:
        code = (f"import sys,os; sys.path.insert(0,{wd!r}); os.chdir({wd!r}); from evalm import evaluate; "
                f"evaluate({path!r}, {tag!r}, gsm_n=1319, modes={modes!r}, world=False)")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith(tag)), flush=True)
        if r.returncode != 0: print("EVAL FAILED", r.stderr[-3000:], flush=True)
    for c in CFGS:
        CFG = dict(BASE); CFG.update(c)
        save = train_one(CFG)
        code = (f"import sys,os; sys.path.insert(0,{wd!r}); os.chdir({wd!r}); from evalm import evaluate; "
                f"evaluate({save!r}, {CFG['tag']!r}, gsm_n={CFG['gsm_eval']}, world={CFG['eval_world']})")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith(CFG["tag"])), flush=True)
        if r.returncode != 0: print("EVAL FAILED", r.stderr[-3000:], flush=True)

if __name__ == "__main__":
    main()
