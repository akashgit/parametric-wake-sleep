"""Closed-form interference removal applied to a gradient-trained student (a construction step on gradient-learned weights).
For every MLP matrix W in {gate, up, down} of every layer, the learned update dW = W_G - W_base is replaced by the ridge solution
    dW' = argmin_D  E_fact ||D phi - dW phi||^2 + lam E_gen ||D phi||^2  =  dW Sf (Sf + lam Sg)^-1
where Sf / Sg are second moments of that matrix's inputs phi (measured in G) on fact contexts (wake traces) / general text (GSM traces).
usage (wrapper sets): SRC, OUTS = [(lam, out_dir), ...]"""
import json, os, sys, time, random
sys.path.insert(0, os.getcwd())
from cc import *
import torch

@torch.no_grad()
def stats(model, tok, texts, names, bs_tok=20000):
    S = {n: 0 for n in names}; cnt = [0]; hooks = []; cur = {}
    mods = dict(model.named_modules())
    def mk(n):
        def f(m, i, o):
            x = i[0][cur["mask"]].float(); S[n] = S[n] + x.T @ x
        return f
    for n in names: hooks.append(mods[n].register_forward_hook(mk(n)))
    enc = sorted([tok(t, add_special_tokens=False).input_ids[:6000] for t in texts], key=len); b = 0; pad = tok.pad_token_id
    while b < len(enc):
        e = b
        while e < len(enc) and (e - b + 1) * len(enc[e]) <= bs_tok: e += 1
        e = max(e, b + 1); grp = enc[b:e]; L = max(map(len, grp))
        x = torch.tensor([s + [pad] * (L - len(s)) for s in grp]).cuda(); am = torch.tensor([[1] * len(s) + [0] * (L - len(s)) for s in grp]).cuda()
        cur["mask"] = am.bool(); cnt[0] += int(am.sum())
        model.model(input_ids=x, attention_mask=am); b = e
    for h in hooks: h.remove()
    return {n: v / cnt[0] for n, v in S.items()}, cnt[0]

def run(SRC, OUTS, seed=0, n_cb=3000, n_comp=400, n_both=0, cache=None, base_path=None):   # base_path: reference for dW (default: the base model)
    from transformers import AutoModelForCausalLM, AutoTokenizer
    t0 = time.time(); rng = random.Random(seed); tok = AutoTokenizer.from_pretrained(M)
    G = AutoModelForCausalLM.from_pretrained(SRC, dtype=torch.bfloat16).cuda().eval()
    B = AutoModelForCausalLM.from_pretrained(base_path or M, dtype=torch.bfloat16)
    bw = {n: p.detach() for n, p in B.named_parameters()}
    names = [f"model.layers.{l}.mlp.{m}" for l in range(24) for m in ("gate_proj", "down_proj")]
    if cache and os.path.exists(cache):
        Sf, Sg = [{k: v.cuda() for k, v in d.items()} for d in torch.load(cache)]
    else:
        D = json.load(open("wake.json")); ND = json.load(open("train_newdocs.json"))
        ex = D["examples"]
        cb = [e for e in ex if e["kind"] == "cb"]; comp = [e for e in ex if e["kind"] == "comp"]
        fact = [chat(tok, e["q"] + (SUF[e["mode"]] if e["mode"] in SUF else "")) + e["resp"] for e in rng.sample(cb, n_cb)]
        fact += [chat(tok, user_doc(ND[e["di"]]["doc"], e["q"] + SUF[e["mode"]])) + e["resp"] for e in rng.sample(comp, n_comp)]
        fact += [chat(tok, user_doc(rng.choice(BOTH_FORMATS)(ND[e["di"]]["doc"]), e["q"] + SUF[e["mode"]])) + e["resp"] for e in rng.sample(comp, n_both)]
        KL = torch.load("gsm_kl.pt")
        gen = [chat(tok, k["user"]) + k["resp"] for k in KL]
        Sf, nf = stats(G, tok, fact, names); Sg, ng = stats(G, tok, gen, names)
        print(f"stats: fact tokens {nf}, general tokens {ng}, t {time.time() - t0:.0f}", flush=True)
        if cache: torch.save([{k: v.cpu() for k, v in Sf.items()}, {k: v.cpu() for k, v in Sg.items()}], cache)
    gp = dict(G.named_parameters())
    for lam, out in OUTS:
        rep = []
        for l in range(24):
            for m, sname in (("gate_proj", "gate_proj"), ("up_proj", "gate_proj"), ("down_proj", "down_proj")):
                n = f"model.layers.{l}.mlp.{m}.weight"; key = f"model.layers.{l}.mlp.{sname}"
                W0 = bw[n].cuda().float(); dW = gp[n].float() - W0
                if dW.norm() < 1e-8: continue
                A = Sf[key] + lam * Sg[key]; A = A + 1e-6 * torch.trace(A) / A.shape[0] * torch.eye(A.shape[0], device="cuda")
                dWp = torch.linalg.solve(A.double(), (Sf[key].double() @ dW.double().T)).T.float()
                # diagnostics: share of the update's output energy on general / fact inputs, before -> after
                eg = lambda X: float(torch.einsum("oi,ij,oj->", X, Sg[key], X)); ef = lambda X: float(torch.einsum("oi,ij,oj->", X, Sf[key], X))
                rep.append((l, m, eg(dWp) / max(eg(dW), 1e-12), ef(dWp) / max(ef(dW), 1e-12)))
                gp[n].data.copy_((W0 + dWp).to(torch.bfloat16))
        print(f"lam {lam}: general-input energy of update kept {sum(r[2] for r in rep) / len(rep):.3f}, fact-input energy kept {sum(r[3] for r in rep) / len(rep):.3f}", flush=True)
        G.save_pretrained(out); tok.save_pretrained(out); print("saved", out, flush=True)
        for n in gp:   # restore G for the next lambda
            pass
        G = AutoModelForCausalLM.from_pretrained(SRC, dtype=torch.bfloat16).cuda().eval(); gp = dict(G.named_parameters())
    del G; torch.cuda.empty_cache()
