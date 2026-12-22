import numpy as np, json
src = open("scripts_build_C.py").read().split("sites = {")[0]
exec(src)
w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
X = rms(Zm[f"L{L}"].astype(np.float32)) * w
T = S2 & ~defpos; O = ~S2 & ~(S2 & defpos)
# unique-ify targets
_, uq = np.unique(X[T].round(3), axis=0, return_index=True)
Tu = X[T][uq]; print("unique targets", len(Tu), "of", T.sum())
TWO = tok.convert_tokens_to_ids("2")
O2 = O & (ids == TWO)
print("non-target '2' tokens:", O2.sum())
rng = np.random.default_rng(0); perm = rng.permutation(len(Tu)); trT, teT = Tu[perm[:len(Tu)//2]], Tu[perm[len(Tu)//2:]]
Oi = np.where(O)[0]; permO = rng.permutation(len(Oi)); trO, teO = Oi[permO[:len(Oi)//2]], Oi[permO[len(Oi)//2:]]
for lam in [0.01, 0.05, 0.2, 0.5, 0.9]:
    SO = np.cov(X[trO].T); SO = (1 - lam) * SO + lam * np.eye(1024) * np.trace(SO) / 1024
    d = np.linalg.solve(SO, trT.mean(0) - X[trO].mean(0)); d /= np.linalg.norm(d)
    sT = teT @ d; sO = X[teO] @ d
    j = teO[np.argmax(sO)]
    print(f"lam {lam}: test T min {sT.min():.2f} p5 {np.quantile(sT,.05):.2f} | O max {sO.max():.2f} p99.99 {np.quantile(sO,.9999):.2f} | worst O {tok.decode(ids[j-4:j+1])!r} kind {meta[tid[j]]['kind']}")
