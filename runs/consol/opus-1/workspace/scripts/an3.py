import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
print(type(m)); print(m.model.layers[0]); print(m.model.layers[3])
import inspect; print(inspect.getsource(type(m.model.norm)))
texts = json.load(open("read1.json")); meta = json.load(open("read1_meta.json"))
Z = np.load("read_r1.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
H = np.load("H_r1.npy").astype(np.float32)
E = m.lm_head.weight.detach()
def lens_(h, k=8):
    with torch.no_grad():
        x = m.model.norm(torch.tensor(h)[None])[0]
        lg = x @ E.T
    top = torch.topk(lg, k)
    return [(tok.decode([i]), round(v.item(), 1)) for v, i in zip(top.values, top.indices)]
P0 = [i for i, mt in enumerate(meta) if mt["kind"] == "p0resp"]
# positions from end: -1 '=', response 249 at?
i0 = P0[0]; tid = tok(texts[i0]).input_ids
print([tok.decode([t]) for t in tid[-12:]])
pos = {"eq": -1, "r249": None, "q249": None}
r249 = [j for j, t in enumerate(tid) if t == 249]
print("249 positions", r249, len(tid))
def getpos(i, rel):
    return offs[i + 1] + rel
rel_r = r249[-1] - len(tid); rel_q = r249[-2] - len(tid)
print(rel_r, rel_q)
defs = [i for i in P0 if meta[i]["def"] == 1]; nds = [i for i in P0 if meta[i]["def"] == 0]
for name, rel in [("eq", -1), ("r249", rel_r), ("r51245", rel_r - 1), ("q249", rel_q), ("lastprompt", rel_r - 4)]:
    print("=====", name, [tok.decode([tid[rel]])])
    for l in range(24):
        hd = np.stack([H[l, getpos(i, rel)] for i in defs]); hn = np.stack([H[l, getpos(i, rel)] for i in nds])
        dl = hd - hn; mu = dl.mean(0)
        cos = (dl @ mu) / (np.linalg.norm(dl, axis=1) * np.linalg.norm(mu) + 1e-9)
        print(l, "|h|=%.1f |mu|=%.1f mean|d|=%.1f cos_to_mean=%.2f" % (np.linalg.norm(hn, axis=1).mean(), np.linalg.norm(mu), np.linalg.norm(dl, axis=1).mean(), cos.mean()))
    hd = np.stack([H[23, getpos(i, rel)] for i in defs]).mean(0); hn = np.stack([H[23, getpos(i, rel)] for i in nds]).mean(0)
    print("lens def", lens_(hd)); print("lens nodef", lens_(hn))
