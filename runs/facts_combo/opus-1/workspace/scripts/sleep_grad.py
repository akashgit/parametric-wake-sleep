"""SLEEP by gradients: doc-free student trained on the verified wake traces (CE on teacher responses) + token-level KL to the
doc-conditioned teacher's top-20 distribution on GSM8K-train traces. MLP-only LoRA whose input matrices are projected off the dominant
subspace of general-text MLP inputs (null-space protection). Merged and saved as a plain checkpoint.
Config via env JSON CFG (see BASE)."""
import json, time, sys, os, re, random, math
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.getcwd())
from cc import *
MLP = ["gate_proj", "up_proj", "down_proj"]
BASE = dict(tag="g1", init=M, r=64, alpha=128, lr=2e-4, epochs=3, bs=32, gsm_kl=600, gsm_w=1.0, null_frac=0.75, seed=0,
            layers=None, comp_frac=0.4, read_frac=0.15, both_frac=0.06, fill_cot=True, use_comp=True, max_tok=6000, save=None, frozen_mlp_units=None)

def build_examples(CFG, tok, rng):
    D = json.load(open("wake.json")); BX = D["BX"]
    ND = json.load(open("train_newdocs.json"))
    ex = [e for e in D["examples"] if e["kind"] == "cb"]
    n0 = Counter(e["mode"] for e in ex)
    ex = [e for e in ex if e["mode"] == "latent" or claims_ok(e["resp"], BX)]
    print("claim hygiene kept", {k: f"{Counter(e['mode'] for e in ex)[k]}/{v}" for k, v in n0.items()}, flush=True)
    if CFG["fill_cot"]:   # phrasings lacking a hygiene-passing CoT borrow one from a sibling phrasing of the same query
        have = {(e["rel"], e["n"], e["q"]) for e in ex if e["mode"] == "cot"}; pool = defaultdict(list)
        for e in ex:
            if e["mode"] == "cot": pool[(e["rel"], e["n"])].append(e["resp"])
        add = []
        for e in ex:
            if e["mode"] == "latent" and (e["rel"], e["n"], e["q"]) not in have and pool.get((e["rel"], e["n"])):
                add.append({**e, "mode": "cot", "resp": rng.choice(pool[(e["rel"], e["n"])])}); have.add((e["rel"], e["n"], e["q"]))
        ex += add; print("fill_cot added", len(add), flush=True)
    # one entry per (query phrasing, mode); CoT entries hold all verified alternatives, one is sampled per epoch
    grp = defaultdict(list)
    for e in ex: grp[(e["q"], e["mode"])].append(e["resp"])
    cb = [{"user": q + (SUF[m] if m in SUF else ""), "alts": sorted(set(v)), "grp": "cb_" + m} for (q, m), v in grp.items()]
    comp, read = [], []
    if CFG["use_comp"]:
        for e in D["examples"]:
            if e["kind"] not in ("comp", "read"): continue
            if e["mode"] == "cot" and not claims_ok(e["resp"], BX): continue
            nd = ND[e["di"]]["doc"]
            if inverted_phrasing(nd, e["n"]): continue
            item = {"q": e["q"] + SUF[e["mode"]], "resp": e["resp"], "nd": nd, "grp": f"{e['kind']}_{e['mode']}"}
            (comp if e["kind"] == "comp" else read).append(item)
    print("examples: cb", Counter(x["grp"] for x in cb), "comp", Counter(x["grp"] for x in comp), "read", len(read), flush=True)
    return cb, comp, read

def ctx_user(item, rng, both_frac):
    if rng.random() < both_frac: return user_doc(rng.choice(BOTH_FORMATS)(item["nd"]), item["q"])
    return user_doc(item["nd"], item["q"])

def train(CFG):
    import torch, torch.nn.functional as F
    from transformers import AutoModelForCausalLM, AutoTokenizer
    t0 = time.time(); rng = random.Random(CFG["seed"]); torch.manual_seed(CFG["seed"])
    tok = AutoTokenizer.from_pretrained(M)
    cb, comp, read = build_examples(CFG, tok, rng)
    KL = torch.load("gsm_kl.pt")
    model = AutoModelForCausalLM.from_pretrained(CFG["init"], dtype=torch.bfloat16).cuda()
    def enc(user, resp):
        p = tok(chat(tok, user), add_special_tokens=False).input_ids; r = tok(resp + "<|im_end|>", add_special_tokens=False).input_ids
        return {"ids": p + r, "lab": [-100] * len(p) + r, "kl": None}
    def enc_kl(k):
        p = tok(chat(tok, k["user"]), add_special_tokens=False).input_ids; r = k["resp_ids"]
        return {"ids": p + r, "lab": [-100] * (len(p) + len(r)), "kl": (len(p), k["top_ids"].long(), k["top_lp"].float())}
    PROJ = {}
    if CFG["null_frac"]:
        stats = {}; hooks = []
        def mk(name):
            def f(mod, inp, out):
                x = inp[0].detach().reshape(-1, inp[0].shape[-1]).float(); stats[name] = stats.get(name, 0) + x.T @ x
            return f
        for name, mod in model.named_modules():
            if name.endswith("mlp.gate_proj") or name.endswith("mlp.down_proj"): hooks.append(mod.register_forward_hook(mk(name)))
        with torch.no_grad():
            for k in KL[:200]:
                ids = tok(chat(tok, k["user"]), add_special_tokens=False).input_ids + k["resp_ids"]
                model(input_ids=torch.tensor([ids]).cuda())
        for h in hooks: h.remove()
        if CFG.get("null_mode", "generic") == "ratio":
            # construction-derived subspace: keep the (1-null_frac) share of input directions with the highest fact / general
            # energy ratio (generalized eigenvectors of the wake-trace vs general-text second moments, measured in the start model)
            from proj import stats as pstats
            D_ = json.load(open("wake.json")); ND_ = json.load(open("train_newdocs.json")); r_ = random.Random(1)
            cbx = [e for e in D_["examples"] if e["kind"] == "cb"]; cpx = [e for e in D_["examples"] if e["kind"] == "comp"]
            fact = [chat(tok, e["q"] + (SUF[e["mode"]] if e["mode"] in SUF else "")) + e["resp"] for e in r_.sample(cbx, 3000)]
            fact += [chat(tok, user_doc(ND_[e["di"]]["doc"], e["q"] + SUF[e["mode"]])) + e["resp"] for e in r_.sample(cpx, 600)]
            names = list(stats.keys())
            Sf, _ = pstats(model, tok, fact, names); Sg = {n: v / sum(len(tok(chat(tok, k["user"]), add_special_tokens=False).input_ids) + len(k["resp_ids"]) for k in KL[:200]) for n, v in stats.items()}
            for name in names:
                A = Sg[name].double(); d = A.shape[0]; A = A + 1e-4 * torch.trace(A) / d * torch.eye(d, device=A.device, dtype=A.dtype)
                Lc = torch.linalg.cholesky(A); Li = torch.linalg.inv(Lc)
                ev, Q = torch.linalg.eigh(Li @ Sf[name].double() @ Li.T)
                kk = d - int(CFG["null_frac"] * d); V = (Li.T @ Q[:, -kk:])          # top fact/general ratio directions
                Qk, _ = torch.linalg.qr(V); P = (Qk @ Qk.T).float()
                PROJ[name] = P
                if name.endswith("gate_proj"): PROJ[name[:-len("gate_proj")] + "up_proj"] = P
                if "layers.0." in name or "layers.12." in name:
                    g_keep = float(torch.trace(P @ Sg[name].float()) / torch.trace(Sg[name].float())); f_keep = float(torch.trace(P @ Sf[name].float()) / torch.trace(Sf[name].float()))
                    print(f"ratio subspace {name}: dims kept {kk}, general energy in kept {g_keep:.4f}, fact energy in kept {f_keep:.4f}", flush=True)
        else:
            for name, C in stats.items():
                ev, U = torch.linalg.eigh(C); d = C.shape[0]; kk = int(CFG["null_frac"] * d)
                Uk = U[:, -kk:]; P = torch.eye(d, device=C.device) - Uk @ Uk.T
                PROJ[name] = P
                if name.endswith("gate_proj"): PROJ[name[:-len("gate_proj")] + "up_proj"] = P
                if "layers.0." in name or "layers.12." in name:
                    print(f"generic null-space {name}: dims kept {d - kk}, general energy in kept {float(ev[:d - kk].sum() / ev.sum()):.4f}", flush=True)
        del stats
    from peft import LoraConfig, get_peft_model
    model = get_peft_model(model, LoraConfig(r=CFG["r"], lora_alpha=CFG["alpha"], target_modules=MLP, lora_dropout=0.0, layers_to_transform=CFG["layers"]))
    params = [p for p in model.parameters() if p.requires_grad]
    lora_proj = []
    for name, mod in model.named_modules():
        if hasattr(mod, "lora_A") and "default" in getattr(mod, "lora_A", {}):
            key = name.replace("base_model.model.", "", 1)
            if key in PROJ: lora_proj.append((mod.lora_A["default"].weight, PROJ[key]))
    print("trainable", round(sum(p.numel() for p in params) / 1e6, 2), "M; projected LoRA modules", len(lora_proj), flush=True)
    def project():
        with torch.no_grad():
            for Wt, P in lora_proj: Wt.copy_((Wt.float() @ P).to(Wt.dtype))
    project()
    opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=0.0)
    n_per_epoch = len(cb) + int(CFG["comp_frac"] * len(comp)) + int(CFG["read_frac"] * len(read)) + CFG["gsm_kl"]
    steps = CFG["epochs"] * n_per_epoch // CFG["bs"]
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * 0.5 * (1 + math.cos(math.pi * min(s, steps) / steps)))
    model.train(); step = 0; base = model.get_base_model(); ntok = 0; t1 = time.time()
    print("steps", steps, "per-epoch items", n_per_epoch, flush=True)
    for ep in range(CFG["epochs"]):
        items = [("ex", (e["user"], rng.choice(e["alts"]))) for e in cb]
        items += [("ex", (ctx_user(c, rng, CFG["both_frac"]), c["resp"])) for c in rng.sample(comp, int(CFG["comp_frac"] * len(comp)))]
        items += [("ex", (ctx_user(c, rng, CFG["both_frac"]), c["resp"])) for c in rng.sample(read, int(CFG["read_frac"] * len(read)))]
        items += [("kl", KL[rng.randrange(len(KL))]) for _ in range(CFG["gsm_kl"])]
        rng.shuffle(items)
        for b in range(0, len(items) - CFG["bs"] + 1, CFG["bs"]):
            seqs = [enc(*e) if k == "ex" else enc_kl(e) for k, e in items[b:b + CFG["bs"]]]
            seqs.sort(key=lambda s: len(s["ids"]))
            n_ce = sum(sum(1 for v in s["lab"][1:] if v != -100) for s in seqs); n_kl = sum(len(s["kl"][1]) for s in seqs if s["kl"])
            mbs = []; cur = []
            for s in seqs:
                if cur and (len(cur) + 1) * len(s["ids"]) > CFG["max_tok"]: mbs.append(cur); cur = []
                cur.append(s)
            mbs.append(cur)
            opt.zero_grad(); tot_ce = tot_kl = 0.0
            for mb in mbs:
                L = max(len(s["ids"]) for s in mb); pad = tok.pad_token_id
                x = torch.tensor([s["ids"] + [pad] * (L - len(s["ids"])) for s in mb]).cuda()
                y = torch.tensor([s["lab"] + [-100] * (L - len(s["lab"])) for s in mb]).cuda()
                am = torch.tensor([[1] * len(s["ids"]) + [0] * (L - len(s["ids"])) for s in mb]).cuda()
                h = base.model(input_ids=x, attention_mask=am)[0]
                loss = 0.0; sel = y[:, 1:] != -100
                if sel.any():
                    lg = base.lm_head(h[:, :-1][sel]).float()
                    lce = F.cross_entropy(lg, y[:, 1:][sel], reduction="sum") / max(1, n_ce); loss = loss + lce; tot_ce += lce.item()
                for bi, s in enumerate(mb):
                    if not s["kl"]: continue
                    pl, ti, tl = s["kl"]; T = len(ti)
                    ls = torch.log_softmax(base.lm_head(h[bi, pl - 1: pl - 1 + T]).float(), -1); pt = torch.softmax(tl.cuda(), -1)
                    lkl = -(pt * ls.gather(1, ti.cuda())).sum() / max(1, n_kl) * CFG["gsm_w"]; loss = loss + lkl; tot_kl += lkl.item()
                loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); step += 1; project()
            ntok += sum(len(s["ids"]) for s in seqs)
            if step % 100 == 0: print(f"{CFG['tag']} ep {ep} step {step}/{steps} ce {tot_ce:.4f} kl {tot_kl:.4f} t {time.time() - t0:.0f} tok/s {ntok / (time.time() - t1):.0f}", flush=True)
    model = model.merge_and_unload()
    save = CFG["save"] or ("ckpt_" + CFG["tag"])
    model.save_pretrained(save); tok.save_pretrained(save); print("saved", save, "t", round(time.time() - t0), flush=True)
    del model, opt, base; import gc; gc.collect(); torch.cuda.empty_cache()
    return save

if __name__ == "__main__":
    from evalc import run_sub
    for c in CFGS:   # defined by the wrapper that exec()s this file
        CFG = dict(BASE); CFG.update(c)
        save = train(CFG)
        run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"))
