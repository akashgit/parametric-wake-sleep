import json, re, collections, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
items = json.load(open("final_eval.json")); r = json.load(open("gen_fJ1.json"))
c = collections.Counter()
for it, x in zip(items, r):
    if it["group"] in ("P1", "U0", "V2") and not x["correct"]:
        t = x["text"]
        f = "To" if t.startswith("To") else ("expr\\n\\n" if re.match(r"^\d+ ⊛ \d+\s*\n", t) else ("expr=" if re.match(r"^\d+ ⊛ \d+ =", t) else "other"))
        c[(it["group"], f)] += 1
        if c[(it["group"], f)] <= 2: print(it["group"], f, repr(t[:100]))
print(c)
# prose candidates from J1 first-token distributions on training-only phrasings
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.lm_head.weight.detach().numpy()
meta = json.load(open("read6_meta.json")); Z = np.load("read_r6j1.npz"); offs = np.concatenate([[0], np.cumsum(Z["lens"])])
idx = [i for i, mt in enumerate(meta) if mt["kind"] in ("s0pos", "r0ph1")]
lg = Z["L23"].astype(np.float32)[offs[1:][idx] - 1] @ E.T
lg -= lg.max(1, keepdims=True); p = np.exp(lg); p /= p.sum(1, keepdims=True)
pm = p.max(0)
digs = set(tok.convert_tokens_to_ids([str(d) for d in range(10)]))
cand = [int(t) for t in np.argsort(-pm)[:60] if int(t) not in digs and pm[t] > 0.01]
print("prose candidates (max prob over training-only prompts):", [(tok.convert_ids_to_tokens(t), round(float(pm[t]), 3)) for t in cand])
json.dump(cand, open("prose_extra.json", "w"))
