import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
def rms(x): return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6)
texts = json.load(open("read5.json")); meta = json.load(open("read5_meta.json"))
TE = tok.convert_tokens_to_ids("</think>")
for L, npz in [(14, "read_r5z14.npz"), (22, "read_r5z22.npz")]:
    Z = np.load(npz); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
    X = rms(Z[f"L{L}"].astype(np.float32)) * (1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy())
    rows, lab, grp, kinds = [], [], [], []
    for i, t in enumerate(texts):
        ids = tok(t).input_ids
        js = [j for j in range(1, len(ids)) if ids[j] == 271 and ids[j-1] == TE]
        if not js: continue
        j = js[0]; user = ids[:j]
        has = any(user[q] == 249 and user[q-1] == 51245 for q in range(1, len(user)))
        if meta[i].get("def") == 1 or (meta[i]["kind"] == "tr" and meta[i]["src"] < 80): continue
        x = X[offs[i] + j]
        key = tuple(np.round(x[:8], 3))
        rows.append(x); lab.append(has); kinds.append((meta[i]["kind"], meta[i].get("op"))); grp.append(key)
    Xe = np.array(rows); y = np.array(lab)
    # dedupe identical prompts
    _, ui = np.unique(np.array(grp), axis=0, return_index=True); ui = np.sort(ui)
    Xe, y = Xe[ui], y[ui]; kinds = [kinds[u] for u in ui]
    print(f"L{L}: unique EOP: pos {y.sum()} neg {(~y).sum()}")
    rng = np.random.default_rng(0)
    for lam in (0.1, 0.3, 0.6, 0.9):
        mins, maxs = [], []
        for rep in range(5):
            tr = rng.random(len(y)) < 0.5
            Sw = np.cov(np.concatenate([Xe[tr & y] - Xe[tr & y].mean(0), Xe[tr & ~y] - Xe[tr & ~y].mean(0)]).T)
            Sw = (1 - lam) * Sw + lam * np.eye(1024) * np.trace(Sw) / 1024
            d = np.linalg.solve(Sw, Xe[tr & y].mean(0) - Xe[tr & ~y].mean(0))
            s = Xe @ d
            mins.append(s[~tr & y].min()); maxs.append(s[~tr & ~y].max())
            if rep == 0:
                worst = np.where(~tr & ~y)[0][np.argmax(s[~tr & ~y])]
                wk = kinds[worst]
        print(f"   lam {lam}: held-out pos min - neg max = {np.round(np.array(mins) - np.array(maxs), 3)} (scale {np.std(s):.3f}) worst neg {wk}")
