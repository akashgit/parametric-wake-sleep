import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.lm_head.weight.detach().numpy()
texts = json.load(open("read2.json")); meta = json.load(open("read2_meta.json"))
Z = np.load("read_r2.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
last = offs[1:] - 1
H23 = Z["L23"][last].astype(np.float32)
lg = H23 @ E.T
# check normed vs not
with torch.no_grad():
    lg2 = (m.model.norm(torch.tensor(H23)).numpy()) @ E.T
print("agree top1 direct vs renorm:", np.mean(lg.argmax(1) == lg2.argmax(1)))
def target(mt):
    a, b = mt["a"], mt["b"]; k = int(mt["kind"][1])
    return {0: str(a)[0] if mt["ph"] == 0 else "To", 1: "2", 2: str(a)[0], 3: str(b)[0], 4: str(2*a)[0], 5: str(2*a+b)[0]}[k]
def sm(x): x = x - x.max(); e = np.exp(x); return e / e.sum()
for k in range(6):
    for ph in (0, 1):
        for d in (1, 0):
            idx = [i for i, mt in enumerate(meta) if mt["kind"] == f"r{k}" and mt["ph"] == ph and mt["def"] == d]
            ps, top1 = [], []
            for i in idx:
                t = tok.convert_tokens_to_ids(tok.tokenize(target(meta[i]))[0])
                p = sm(lg[i]); ps.append(p[t]); top1.append(lg[i].argmax() == t)
            ex = idx[0]
            print(f"r{k} ph{ph} def{d}: p(target)={np.mean(ps):.2f} top1={np.mean(top1):.2f} | ex {texts[ex][-25:]!r} -> {[tok.decode([j]) for j in np.argsort(-lg[ex])[:5]]}")
