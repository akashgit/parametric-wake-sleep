import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("read1.json")); meta = json.load(open("read1_meta.json"))
Z = np.load("read_r1.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
H = np.load("H_r1.npy").astype(np.float32)
P0 = [i for i, mt in enumerate(meta) if mt["kind"] == "p0resp"]
defs = [i for i in P0 if meta[i]["def"] == 1]; nds = [i for i in P0 if meta[i]["def"] == 0]
tid = tok(texts[nds[0]]).input_ids; n = len(tid)
rels = list(range(-n + 4, 0))  # all positions of nodef text except first few
names = [tok.decode([tid[r]]) for r in rels]
for L in [4, 8, 12, 16]:
    mus = []
    for r in rels:
        hd = np.stack([H[L, offs[i+1] + r] for i in defs]); hn = np.stack([H[L, offs[i+1] + r] for i in nds])
        mus.append((hd - hn).mean(0))
    mus = np.stack(mus); nm = np.linalg.norm(mus, axis=1)
    U = mus / nm[:, None]
    C = U @ U.T
    print("L", L)
    for j, r in enumerate(rels):
        print("  %3d %-12r |mu|=%.2f cos(q249)=%.2f cos(eq)=%.2f cos(meanall)=%.2f" % (r, names[j], nm[j], C[j, names.index('�') if True else 0], C[j, -1], U[j] @ (U.mean(0) / np.linalg.norm(U.mean(0)))))
