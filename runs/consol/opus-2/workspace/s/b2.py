# Linear-probe (through origin) detector of the ⊛ token, per layer; held-out check.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("r3.json")); meta = json.load(open("r3_meta.json"))
Z = np.load("read_r3.npz"); lens = Z["lens"]; off = np.concatenate([[0], np.cumsum(lens)])
ids = [tok(t).input_ids for t in texts]; allids = np.concatenate(ids)
NL = 24
H = [M.model.embed_tokens.weight.data[torch.tensor(allids)].numpy()] + [Z[f"L{l}"].astype(np.float32) for l in range(NL)]
pos = np.zeros(len(allids), bool); tid = np.zeros(len(allids), int)
for i in range(len(ids)):
    tid[off[i]:off[i+1]] = i
    for j in range(1, len(ids[i])):
        if ids[i][j] == 249 and ids[i][j-1] == 51245: pos[off[i] + j] = True
test_text = np.array([(i // 2) % 3 == 0 if i < 96 else i % 3 == 0 for i in range(len(texts))])
te = test_text[tid]
def rn(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
def qstar(i): return off[i] + max(j for j, t in enumerate(ids[i]) if t == 249)
pairs = [(i, i + 1) for i in range(0, 96, 2)]
diff = [np.zeros(1024, np.float32)] + [np.mean([H[l+1][qstar(a)] - H[l+1][qstar(b)] for a, b in pairs], 0) for l in range(NL)]
FIT_ALL = True
params = {}
for l in range(NL - 1):
    zi, zo = rn(H[l]), rn(H[l+1])
    X = np.concatenate([zi, zo]); y = np.concatenate([pos, pos]).astype(np.float32) * 2 - 1
    tt = np.concatenate([te, te])
    wts = np.where(y > 0, (y < 0).sum() / (y > 0).sum(), 1.0)
    def fit(mask, lam):
        Xm, ym, wm = X[mask], y[mask], wts[mask]
        A = (Xm * wm[:, None]).T @ Xm + lam * np.eye(1024) * wm.sum() / len(wm) * 0 + lam * np.eye(1024)
        return np.linalg.solve(A, (Xm * wm[:, None]).T @ ym)
    lam = 300.0
    a = fit(~tt, lam)
    s = X @ a
    r = lambda m: (s[m & (y > 0)].min(), s[m & (y < 0)].max(), np.percentile(s[m & (y < 0)], 99.9))
    trp, trn, _ = r(~tt); tep, ten, ten999 = r(tt)
    a_all = fit(np.ones(len(y), bool), lam) if FIT_ALL else a
    s2 = X @ a_all
    pmin, nmax = s2[y > 0].min(), s2[y < 0].max()
    print(f"L{l} train pos_min {trp:.2f} neg_max {trn:.2f} | test pos_min {tep:.2f} neg_max {ten:.2f} neg99.9 {ten999:.2f} | all pos_min {pmin:.2f} p50 {np.median(s2[y>0]):.2f} neg_max {nmax:.2f} neg_med {np.median(s2[y<0]):.2f}")
    params[l] = a_all
np.save("probe_a.npy", np.array([params[l] for l in range(NL - 1)]))
np.save("diff_qstar.npy", np.array(diff))
