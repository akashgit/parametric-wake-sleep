import numpy as np, json
exec(open("scripts_build_C.py").read().split("sites = {")[0])
S2pos = np.where(S2)[0]
print("S2 sample contexts:", [repr(tok.decode(ids[p-6:p+1])) for p in S2pos[:3]], [repr(tok.decode(ids[p-6:p+1])) for p in S2pos[-3:]])
print("S2 def flags", defpos[S2pos].sum(), len(S2pos))
w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
X = rms(Zm[f"L{L}"].astype(np.float32)) * w
nx = np.linalg.norm(X, axis=1)
print("X norm quantiles", np.quantile(nx, [0, .01, .5, .99, 1]))
T = S2 & ~defpos; O = ~S2 & ~(S2 & defpos)
d = X[T].mean(0) - X[O].mean(0); d /= np.linalg.norm(d)
sT, sO = X[T] @ d, X[O] @ d
print("meandiff: sT min %.2f mean %.2f ; sO quantiles" % (sT.min(), sT.mean()), np.quantile(sO, [.5, .99, .999, .9999, 1]))
oi = np.where(O)[0][np.argsort(-sO)[:8]]
print([(repr(tok.decode(ids[j-3:j+1])), int(ids[j]), round(float(X[j] @ d), 2), round(float(nx[j]), 1), meta[tid[j]]["kind"]) for j in oi])
# Targets with low score
ti = np.where(T)[0][np.argsort(sT)[:5]]
print([(repr(tok.decode(ids[j-6:j+1])), round(float(X[j] @ d), 2), meta[tid[j]]["kind"]) for j in ti])
