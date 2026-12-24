"""Activation diagnostics (no document unless stated):
 (1) composition with a new document: at the last prompt token, per layer -- logit-lens rank of the BRIDGE entity (mentor / birth city,
     read from the new doc) and of the ANSWER; nearest-centroid identification of the bridge from the residual (centroids from TRAINING
     new docs, tested on held-out probe docs). Tells whether the bridge is available early enough for later layers to do the second hop.
 (2) closed-book probes: logit-lens emergence of the answer by layer.
 (3) construction units: firing of the repurposed layer-23 units on fact queries vs GSM text.
 (4) weight change by layer / module.
usage: MODELS="base:Qwen/Qwen3.5-0.8B,g:ckpt_g1" python diag.py OUT.json"""
import json, os, sys, random, time
sys.path.insert(0, os.getcwd())
from cc import *
import torch, torch.nn.functional as F

@torch.no_grad()
def states(model, tok, prompts, bs=8):
    """residual after every layer (pre-norm) at the last prompt position -> [N, 25, 1024] (index 0 = embeddings)"""
    caps = []; L = model.model.layers; out = []
    store = {}
    hooks = [L[i].register_forward_hook(lambda m, inp, o, i=i: store.__setitem__(i, o[0] if isinstance(o, tuple) else o)) for i in range(len(L))]
    for b in range(0, len(prompts), bs):
        enc = [tok(p, add_special_tokens=False).input_ids for p in prompts[b:b + bs]]; Lm = max(map(len, enc)); pad = tok.pad_token_id
        x = torch.tensor([e + [pad] * (Lm - len(e)) for e in enc]).cuda(); am = torch.tensor([[1] * len(e) + [0] * (Lm - len(e)) for e in enc]).cuda()
        last = torch.tensor([len(e) - 1 for e in enc]).cuda(); ar = torch.arange(len(enc)).cuda()
        emb = model.model.embed_tokens(x)
        model.model(input_ids=x, attention_mask=am)
        hs = [emb[ar, last].float()] + [store[i][ar, last].float() for i in range(len(L))]
        out.append(torch.stack(hs, 1))
    for h in hooks: h.remove()
    return torch.cat(out)

def lens_rank(model, H, tid):
    """rank of token tid under logit lens (final norm + unembedding) for every layer; H [N, 25, 1024]"""
    lg = model.lm_head(model.model.norm(H.to(torch.bfloat16))).float()      # [N, 25, V]
    t = torch.tensor(tid, device=lg.device)[:, None, None]
    return (lg > lg.gather(2, t.expand(-1, lg.shape[1], 1))).sum(-1)       # [N, 25]

def nc_acc(Htr, ytr, Hte, yte):
    """nearest class-centroid accuracy (within-class whitened), per layer"""
    accs = []
    classes = sorted(set(ytr)); ci = {c: k for k, c in enumerate(classes)}
    ytr_t = torch.tensor([ci[c] for c in ytr], device=Htr.device)
    yte_t = torch.tensor([ci.get(c, -1) for c in yte], device=Htr.device)
    for l in range(Htr.shape[1]):
        X = Htr[:, l]; Xt = Hte[:, l]; mu = X.mean(0); X = X - mu; Xt = Xt - mu
        cent = torch.zeros(len(classes), X.shape[1], device=X.device).index_add_(0, ytr_t, X)
        cnt = torch.zeros(len(classes), device=X.device).index_add_(0, ytr_t, torch.ones(len(X), device=X.device)); cent /= cnt.clamp(min=1)[:, None]
        Wc = X - cent[ytr_t]; Cw = Wc.T @ Wc / len(Wc); Cw += (0.05 * torch.trace(Cw) / Cw.shape[0] + 1e-4) * torch.eye(Cw.shape[0], device=X.device)
        Li = torch.linalg.cholesky(torch.linalg.inv(Cw.double())).float()
        d = torch.cdist(Xt @ Li, cent @ Li); accs.append(round(float((d.argmin(1) == yte_t).float().mean()), 3))
    return accs

@torch.no_grad()
def main():
    from transformers import AutoModelForCausalLM, AutoTokenizer
    out = sys.argv[1]; MODELS = [x.split(":") for x in os.environ["MODELS"].split(",")]
    tok = AutoTokenizer.from_pretrained(M); rng = random.Random(0)
    D = json.load(open("wake.json")); nb = D["newbelief"]; TND = json.load(open("train_newdocs.json")); PND = json.load(open("probe_newdocs.json"))
    def ft(s): return tok(s, add_special_tokens=False).input_ids[0]
    # composition prompts: train (for centroids) and probe (test), mentor_city via bridge = mentor
    tr = []
    for di, d in enumerate(TND[:60]):
        for nm, f in d["people"].items():
            if nm in nb and "mentor" in nb[nm]:
                tr.append((chat(tok, user_doc(d["doc"], TRAIN_T["mentor_city"][0].format(n=nm) + SUF["latent"])), nb[nm]["mentor"]))
    te = []
    for di, d in enumerate(PND):
        for nm, f in d["people"].items():
            te.append((chat(tok, user_doc(d["doc"], COMP_PROBE_T["mentor_city"][0].format(n=nm) + SUF["latent"])), f["mentor"], gold("mentor_city", nm, d["people"])))
    cb = [q for q in probe_questions() if q["t"] == 0]; rng.shuffle(cb)
    cbs = []
    for ty in ("direct", "reversal", "twohop"): cbs += [q for q in cb if q["type"] == ty][:80]
    KL = torch.load("gsm_kl.pt")[:40]
    base_w = None; R = {}
    for name, path in MODELS:
        t0 = time.time()
        model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16).cuda().eval()
        r = {}
        Htr = states(model, tok, [p for p, _ in tr]); Hte = states(model, tok, [p for p, _, _ in te])
        r["comp_bridge_nc_acc_by_layer"] = nc_acc(Htr, [b for _, b in tr], Hte, [b for _, b, _ in te])
        rb = lens_rank(model, Hte, [ft(b) for _, b, _ in te]); ra = lens_rank(model, Hte, [ft(a) for _, _, a in te])
        r["comp_bridge_lens_top10_by_layer"] = [round(x, 2) for x in (rb < 10).float().mean(0).tolist()]
        r["comp_answer_lens_top1_by_layer"] = [round(x, 2) for x in (ra == 0).float().mean(0).tolist()]
        r["comp_answer_lens_top10_by_layer"] = [round(x, 2) for x in (ra < 10).float().mean(0).tolist()]
        del Htr, Hte
        for ty in ("direct", "reversal", "twohop"):
            qs = [q for q in cbs if q["type"] == ty]
            H = states(model, tok, [chat(tok, q["q"] + SUF["latent"]) for q in qs])
            ra = lens_rank(model, H, [ft(q["a"]) for q in qs])
            r[f"closed_{ty}_answer_lens_top1_by_layer"] = [round(x, 2) for x in (ra == 0).float().mean(0).tolist()]
        # construction units
        cm = os.path.join(path, "construction_meta.pt")
        if os.path.exists(cm):
            meta = torch.load(cm); rep = meta["rep"].cuda(); mlp = model.model.layers[23].mlp; cap = {}
            hk = mlp.register_forward_hook(lambda m, i, o: cap.__setitem__("x", i[0]))
            def unit_acts(prompts, last=True):
                a = []
                for p in prompts:
                    ids = tok(p, add_special_tokens=False).input_ids; model.model(input_ids=torch.tensor([ids]).cuda())
                    x = cap["x"][0].float(); z = x @ mlp.gate_proj.weight[rep].float().T; act = F.silu(z) * z
                    a.append(act[-1:] if last else act)
                return torch.cat(a)
            af = unit_acts([chat(tok, q["q"] + SUF["latent"]) for q in cbs])
            ag = unit_acts([chat(tok, k["user"]) + k["resp"] for k in KL], last=False)
            ac = unit_acts([p for p, _, _ in te[:200]])
            thr = 1.0
            r["units"] = {"n": len(rep), "fact_query_mean_units_firing(>1)": round(float((af > thr).float().sum(1).mean()), 2),
                          "comp_query_mean_units_firing": round(float((ac > thr).float().sum(1).mean()), 2),
                          "gsm_token_mean_units_firing": round(float((ag > thr).float().sum(1).mean()), 3),
                          "fact_query_max_act_mean": round(float(af.max(1).values.mean()), 2), "gsm_token_max_act_mean": round(float(ag.max(1).values.mean()), 3)}
            hk.remove()
        # weight change
        if base_w is None: base_w = {n: p.detach().float().cpu() for n, p in model.named_parameters() if p.dim() == 2 and "layers" in n}
        else:
            dW = defaultdict(dict)
            for n, p in model.named_parameters():
                if n in base_w:
                    d = (p.detach().float().cpu() - base_w[n]).norm().item() / (base_w[n].norm().item() + 1e-8)
                    if d > 1e-6:
                        parts = n.split("."); li = next(int(x) for x in parts if x.isdigit()); dW[parts[-2]][li] = round(d, 4)
            r["rel_weight_change"] = dW
        R[name] = r; print(name, "t", round(time.time() - t0), json.dumps(r), flush=True); json.dump(R, open(out, "w"))
        del model; torch.cuda.empty_cache()
    json.dump(R, open(out, "w"))

if __name__ == "__main__":
    main()
