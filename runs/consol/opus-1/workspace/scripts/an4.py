import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("read1.json")); meta = json.load(open("read1_meta.json"))
Z = np.load("read_r1.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
H = np.load("H_r1.npy").astype(np.float32)
allids = np.concatenate([tok(t).input_ids for t in texts]); assert len(allids) == H.shape[1]
prev = np.concatenate([[-1], allids[:-1]])
tgt = (allids == 249) & ((prev == 51245) | (prev == 232))
print("targets", tgt.sum(), "other 249", ((allids == 249) & ~tgt).sum())
isdef = np.zeros(len(allids), bool)
for i, mt in enumerate(meta):
    if mt.get("def") == 1: isdef[offs[i]:offs[i+1]] = True
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
# cosine between mean deltas at different positions
for L in [2, 4, 6, 8, 10, 12, 14]:
    w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
    X = rms(H[L-1]) * w
    T = X[tgt & ~isdef]; O = X[~tgt]
    d = T.mean(0) - O.mean(0); d /= np.linalg.norm(d)
    st, so = T @ d, O @ d
    # also Fisher-ish whitened
    print(L, "target s: min %.2f mean %.2f | other: max %.2f 99.9%% %.2f mean %.2f" % (st.min(), st.mean(), so.max(), np.quantile(so, .999), so.mean()))
    top = np.argsort(-(X[~tgt] @ d))[:5]
    idx = np.where(~tgt)[0][top]
    print("   top nontargets:", [(tok.decode([allids[j-1]]), tok.decode([allids[j]]), round(float(X[j] @ d), 2)) for j in idx])
    st_def = X[tgt & isdef] @ d
    print("   def-case targets min %.2f mean %.2f" % (st_def.min(), st_def.mean()))
