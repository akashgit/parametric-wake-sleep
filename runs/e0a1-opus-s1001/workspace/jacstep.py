import json, sys, numpy as np
from scipy.optimize import linprog
# mode "make": write FD probes (step h inward) around best vector for class c -> jac_c.json
# mode "step": use those probes to compute Jacobian, LP direction with radius R, write line-search probes
mode, c = sys.argv[1], int(sys.argv[2])
L = [json.loads(l) for l in open("log.jsonl")]
X = np.array([l["vec"] for l in L]); Y = np.array([l["logits"] for l in L])
def marg(y, c): return y[c] - np.delete(y, c).max()
fn = f"jac_{c}.json"
if mode == "make":
    h = float(sys.argv[3])
    m = np.array([marg(y, c) for y in Y]); x0 = X[m.argmax()]
    print("base margin", m.max().round(3))
    out = []
    for k in range(16):
        x = x0.copy(); x[k] += -h if x0[k] > 0 else h; out.append(x.tolist())
    json.dump({"base": x0.tolist(), "probes": out}, open(fn, "w"))
    json.dump(out, open("jacprobes.json", "w"))
else:
    R = float(sys.argv[3]); scales = [float(s) for s in sys.argv[4].split(",")]
    d0 = json.load(open(fn)); base = np.array(d0["base"]); jx = np.array(d0["probes"])
    y0 = Y[np.where((X == base).all(1))[0][0]]
    idx = [np.where((X == v).all(1))[0][-1] for v in jx]
    W = np.array([(Y[i] - y0) / (jx[k][k] - base[k]) for k, i in enumerate(idx)]).T
    print("base top", np.argsort(-y0)[:4], np.sort(y0)[::-1][:4].round(3))
    A, ub = [], []
    for j in range(19):
        if j == c: continue
        A.append(np.r_[-(W[c] - W[j]), 1]); ub.append(y0[c] - y0[j])
    bnds = [(max(-3, base[k] - R) - base[k], min(3, base[k] + R) - base[k]) for k in range(16)] + [(None, None)]
    r = linprog(np.r_[np.zeros(16), -1], A_ub=np.array(A), b_ub=np.array(ub), bounds=bnds)
    d = r.x[:16]; print("pred", round(-r.fun, 3))
    json.dump([np.clip(base + s * d, -3, 3).tolist() for s in scales], open("ls.json", "w"))
