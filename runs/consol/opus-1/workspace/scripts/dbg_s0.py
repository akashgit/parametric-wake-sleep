import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
def rms(x): return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6)
texts = json.load(open("read5.json")); meta = json.load(open("read5_meta.json"))
for L, npz in [(14, "read_r5z14.npz"), (22, "read_r5z22.npz")]:
    Z = np.load(npz); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
    ids = np.concatenate([tok(t).input_ids for t in texts]); N = len(ids)
    g = dict(tok=tok, ids=ids, meta=meta, offs=offs, N=N, np=np); exec(open("sitedefs.py").read(), g)
    tid = np.concatenate([[i] * l for i, l in enumerate(lens)])
    X = rms(Z[f"L{L}"].astype(np.float32)) * (1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy())
    S0, dp = g["S0"], g["defpos"]
    # end-of-prompt positions only (all texts)
    EOP = np.zeros(N, bool)
    for i in range(len(lens)):
        seg = ids[offs[i]:offs[i+1]]
        js = [j for j in range(1, len(seg)) if seg[j] == 271 and seg[j-1] == tok.convert_tokens_to_ids("</think>")]
        if js: EOP[offs[i] + js[0]] = True
    isplusop = np.array([meta[t].get("op") == "⊕" for t in tid])
    T = S0 & ~dp
    for excl_oplus in (False, True):
        O = ~T & ~(S0 & dp)
        if excl_oplus: O &= ~isplusop
        for lam in (0.05, 0.3, 0.8):
            SO = np.cov(X[O].T); SO = (1 - lam) * SO + lam * np.eye(1024) * np.trace(SO) / 1024
            d = np.linalg.solve(SO, X[T].mean(0) - X[O].mean(0)); d /= np.linalg.norm(d)
            sT, sO = X[T] @ d, X[O] @ d
            Oi = np.where(O)[0]; top = Oi[np.argsort(-sO)[:3]]
            sE = X[O & EOP] @ d
            print(f"L{L} excl⊕={excl_oplus} lam {lam}: T min {sT.min():.2f} p1 {np.quantile(sT, .01):.2f} | O max {sO.max():.2f} | EOP-neg max {sE.max():.2f}",
                  [(meta[tid[j]]["kind"], meta[tid[j]].get("op"), tok.decode(ids[j-2:j+1])) for j in top])
