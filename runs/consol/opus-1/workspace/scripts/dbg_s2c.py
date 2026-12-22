import numpy as np, json
src = open("scripts_build_C.py").read().split("sites = {")[0]
exec(src)
w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
X = rms(Zm[f"L{L}"].astype(np.float32)) * w
for nm, Sm in [("S2any", S2any), ("S1", S1)]:
    T = Sm & ~defpos; O = ~Sm & ~(Sm & defpos)
    for lam in [0.05, 0.3]:
        SO = np.cov(X[O].T); SO = (1 - lam) * SO + lam * np.eye(1024) * np.trace(SO) / 1024
        d = np.linalg.solve(SO, X[T].mean(0) - X[O].mean(0)); d /= np.linalg.norm(d)
        sT = X[T] @ d; sO = X[O] @ d
        Oi = np.where(O)[0]; top = Oi[np.argsort(-sO)[:6]]
        Ti = np.where(T)[0]; low = Ti[np.argsort(sT)[:3]]
        print(nm, lam, "T min %.2f p5 %.2f | O max %.2f" % (sT.min(), np.quantile(sT, .05), sO.max()))
        print("   worst O:", [(tok.decode(ids[j-5:j+1]), meta[tid[j]]["kind"], round(float(X[j] @ d), 2)) for j in top])
        print("   lowest T:", [(tok.decode(ids[j-5:j+1]), meta[tid[j]]["kind"], round(float(X[j] @ d), 2)) for j in low])
