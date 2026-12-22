import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.lm_head.weight.detach().numpy()
texts = json.load(open("read6.json")); meta = json.load(open("read6_meta.json"))
Z = np.load("read_r6j1.npz"); offs = np.concatenate([[0], np.cumsum(Z["lens"])]); last = offs[1:] - 1
V = np.load("J_vectors.npz"); f0 = V["flags"][0]   # S0 flag is first site
H21 = Z["L21"].astype(np.float32)[last]; H23 = Z["L23"].astype(np.float32)[last]
rd = (H21 @ f0) / (np.sqrt((H21 ** 2).mean(1)))
lg = H23 @ E.T
digs = [tok.convert_tokens_to_ids(str(d)) for d in range(10)]
prose = [tok.convert_tokens_to_ids(x) for x in ["To", "The", "Based", "$", "**", "###", "Since", "Let", "In", "I", "We", "Here", "This", "Given"]]
def margin(L): return L[:, prose].max(1) - L[:, digs].max(1)
Zb = np.load("read_r2.npz"); ob = np.concatenate([[0], np.cumsum(Zb["lens"])])
for kind in ["r0ph0", "r0ph1", "s0pos", "s0neg", "diagV2", "diagU0"]:
    idx = [i for i, mt in enumerate(meta) if mt["kind"] == kind]
    mg = margin(lg[idx])
    tops = [tok.decode([int(lg[i].argmax())]) for i in idx]
    s = f"{kind:7s} flag-readout L21 [{rd[idx].min():.2f},{np.median(rd[idx]):.2f}]  J1 prose-minus-digit margin median {np.median(mg):.2f} max {mg.max():.2f}  top1 digit frac {np.mean([t in [str(d) for d in range(10)] for t in tops]):.2f}"
    if kind.startswith("r0"):
        lb = Zb["L23"].astype(np.float32)[[ob[meta[i]['r2idx'] + 1] - 1 for i in idx]] @ E.T
        s += f" | base margin median {np.median(margin(lb)):.2f} -> change {np.median(mg - margin(lb)):.2f}"
    print(s)
    if kind in ("s0neg",):
        for op in ["+", "-", "*", "⊕", "×"]:
            jj = [i for i in idx if meta[i]["op"] == op]
            print("     op", op, "readout max %.2f" % rd[jj].max(), "top1:", [tok.decode([int(lg[i].argmax())]) for i in jj[:5]])
