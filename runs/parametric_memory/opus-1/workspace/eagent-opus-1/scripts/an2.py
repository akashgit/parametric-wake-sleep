import sys, os, json, collections
sys.path.insert(0, os.getcwd()); from common import *
import torch, transformers, peft
print("torch", torch.__version__, "tf", transformers.__version__, "peft", peft.__version__, "cuda devs", torch.cuda.device_count())
try:
    import flash_attn; print("flash_attn", flash_attn.__version__)
except Exception as e: print("no flash_attn", e)
try:
    import vllm; print("vllm", vllm.__version__)
except Exception as e: print("no vllm", e)
I = load_index(); T = load("train.jsonl"); V = load("val.jsonl")
tf = collections.Counter(t["file"] for t in T); vf = collections.Counter(v["file"] for v in V)
d2 = lambda f: "/".join(f.split("/")[:2]); d3 = lambda f: "/".join(f.split("/")[:3])
print("train top dirs", collections.Counter(d2(f) for f in tf).most_common(15))
print("train New/Spanning subdirs", collections.Counter(d3(f) for f in tf if f.startswith("New/Spanning")).most_common(30))
print("val subdirs", collections.Counter(d3(f) for f in vf).most_common())
print("train goals under New/Spanning", sum(1 for t in T if t["file"].startswith("New/Spanning")))
# file dependency edges from train usage
E = collections.defaultdict(set)
for t in T:
    for u in t["used"]:
        g = I[u]["file"]
        if g != t["file"]: E[t["file"]].add(g)
# val usable files
vu = {f: set(I[u]["file"] for u in next(v for v in V if v["file"] == f)["usable"]) for f in vf}
print("val usable #files", sorted(len(s) for s in vu.values()))
# how many val-file lemmas are used by train goals, and from which dirs
users = collections.Counter(t["file"] for t in T for u in t["used"] if I[u]["file"] in vf)
print("train files using val-file lemmas", len(users), list(users.items())[:8])
tok = transformers.AutoTokenizer.from_pretrained(os.path.expanduser("~/wsp/pc/models/DeepSeek-Prover-V2-7B"))
lens = [len(tok(x["stmt"]).input_ids) for x in list(I.values())[:3000]]
import numpy as np
print("stmt token len mean", np.mean(lens), "p90", np.percentile(lens, 90), "p99", np.percentile(lens, 99), "max", max(lens), "pad", tok.pad_token, "eos", tok.eos_token, "bos", tok.bos_token)
print("chars/token", np.mean([len(x["stmt"]) for x in list(I.values())[:3000]]) / np.mean(lens))
