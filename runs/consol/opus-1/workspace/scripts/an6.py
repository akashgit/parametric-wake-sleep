import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("read1.json")); meta = json.load(open("read1_meta.json"))
Z = np.load("read_r1.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
H = np.load("H_r1.npy").astype(np.float32)
allids = np.concatenate([tok(t).input_ids for t in texts])
prev = np.concatenate([[-1], allids[:-1]])
tgt = (allids == 249) & ((prev == 51245) | (prev == 232))
textid = np.concatenate([[i] * l for i, l in enumerate(lens)])
half = (textid % 2 == 0) if False else (np.isin(textid, np.arange(0, 222, 4)) | np.isin(textid, np.arange(1, 222, 4)))
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
for L in [2, 4, 6, 8, 10, 12]:
    w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
    X = rms(H[L-1]) * w
    mu = X.mean(0); c = mu / np.linalg.norm(mu); cx = X @ c
    tr = half; te = ~half
    T = X[tgt & tr]; O = X[~tgt & tr]
    S = np.cov(O.T) + 0.05 * np.eye(1024) * np.trace(np.cov(O.T)) / 1024
    d = np.linalg.solve(S, T.mean(0) - O.mean(0)); d /= np.linalg.norm(d)
    def rep(mask): return X[mask] @ d
    print(L, "c.x mean %.2f std %.2f min %.2f" % (cx.mean(), cx.std(), cx.min()),
          "| train T min %.2f O max %.2f | test T min %.2f mean %.2f O max %.2f O 99.9 %.2f" % (
        rep(tgt & tr).min(), rep(~tgt & tr).max(), rep(tgt & te).min(), rep(tgt & te).mean(), rep(~tgt & te).max(), np.quantile(rep(~tgt & te), .999)))
