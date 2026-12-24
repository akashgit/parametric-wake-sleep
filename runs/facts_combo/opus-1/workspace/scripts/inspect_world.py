import json, collections
W = json.load(open("world.json"))
print(W.keys())
print(W["doc"][:800])
w = W["world"]; print(w.keys(), len(w["people"]), len(w["cities"]), len(w["countries"]))
print(w["people"][:2], w["cities"][:2], w["countries"])
qs = W["questions"]; print(len(qs)); print(collections.Counter((q["type"], q["split"], q["rel"]) for q in qs)); print(qs[:3])
print({k: v for k, v in W.items() if k not in ("doc", "world", "questions")})
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
print("doc tokens", len(tok(W["doc"]).input_ids))
import collections as C
print("profs", C.Counter(p["prof"] for p in w["people"]))
print("city counts", C.Counter(p["city"] for p in w["people"]).most_common(5))
import os; print(os.listdir(os.path.expanduser("~/.cache/huggingface/hub")) if os.path.exists(os.path.expanduser("~/.cache/huggingface/hub")) else "nohub")
import torch, transformers, vllm, peft; print(torch.__version__, transformers.__version__, vllm.__version__, peft.__version__)
