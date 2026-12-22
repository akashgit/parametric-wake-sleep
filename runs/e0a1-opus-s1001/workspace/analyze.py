import json, numpy as np
L = [json.loads(l) for l in open("log.jsonl")]
X = np.array([l["vec"] for l in L]); Y = np.array([l["logits"] for l in L])
f0 = Y[0]; J1 = Y[1:17] - f0; J3 = (Y[17:33] - f0) / 3
print("f0 argmax", f0.argmax(), "range", f0.min(), f0.max())
print("per-unit logit-change norm (step 1):", np.linalg.norm(J1, axis=1).round(2))
print("mean ratio |f(3e)-f0|/|f(e)-f0|", (np.linalg.norm(J3 * 3, axis=1) / np.linalg.norm(J1, axis=1)).mean().round(2))
cidx = np.arange(19) - 9
print("corr(logit change, class index) per dim:", [round(np.corrcoef(J3[i], cidx)[0, 1], 2) for i in range(16)])
print("singular values of centered J3:", np.linalg.svd(J3 - J3.mean(1, keepdims=True))[1].round(2))
F = np.array(json.load(open("final.json")))
print("final: frac coords at |3|", (np.abs(F) > 2.99).mean().round(2), "norms", np.linalg.norm(F, axis=1).round(1))
C = np.corrcoef(F); print("corr of adjacent-class vectors", [round(C[i, i + 1], 2) for i in range(18)])
print("mean corr all pairs", ((C.sum() - 19) / (19 * 18)).round(2))
for c in range(19): print(c, np.sign(F[c]).astype(int).tolist())
