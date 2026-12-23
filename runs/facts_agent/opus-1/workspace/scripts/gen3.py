"""WAKE phase 3: doc-in-context traces for the new (direction minimal-pair) templates + extra country CoT samples. -> wake3.jsonl"""
import os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *

def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    M = "Qwen/Qwen3.5-0.8B"; tok = AutoTokenizer.from_pretrained(M)
    llm = LLM(M, gpu_memory_utilization=0.85, max_model_len=8192, seed=0, enable_prefix_caching=True)
    DOCS = doc_orderings(4)
    jobs = []
    def add(rel, s, ti, mode, d, samp):
        q = TQ[rel][ti].format(n=s)
        u = f"Document:\n{DOCS[d]}\n\nQuestion: " + q + SUF[mode]
        jobs.append(({"rel": rel, "subj": s, "t": ti, "q": q, "mode": mode, "doc": d, "hint": False, "samp": samp}, chat(tok, u), samp))
    v4 = len(sys.argv) > 1 and sys.argv[1] == "v4"
    for rel, add_l in (TQ_ADD2 if v4 else TQ_ADD).items():
        n0 = (len(TQ[rel]) - len(add_l)) if v4 else len(TQ[rel]) - len(add_l) - len(TQ_ADD2.get(rel, []))
        for s in SUBJ[rel]:
            for ti in range(n0, n0 + len(add_l)):
                for d in range(4):
                    add(rel, s, ti, "latent", d, "greedy"); add(rel, s, ti, "cot", d, "s2")
    if not v4:
        for s in CITIES:
            for ti in range(8):
                for d in range(4): add("country", s, ti, "cot", d, "s2")
    else:   # more country / city_country CoT samples (the teacher's weakest CoT relations)
        for s in CITIES:
            for ti in range(len(TQ["country"])):
                for d in range(4): add("country", s, ti, "cot", d, "s2")
    SP = {"greedy": SamplingParams(temperature=0, max_tokens=32),
          "s2": SamplingParams(n=2, temperature=0.7, top_p=0.95, max_tokens=384, seed=11)}
    print("jobs", len(jobs), flush=True); t0 = time.time()
    with open("wake4.jsonl" if v4 else "wake3.jsonl", "w") as f:
        for key in ["greedy", "s2"]:
            idx = [i for i, j in enumerate(jobs) if j[2] == key]
            outs = llm.generate([jobs[i][1] for i in idx], SP[key], use_tqdm=False)
            for i, o in zip(idx, outs): f.write(json.dumps({**jobs[i][0], "outs": [c.text for c in o.outputs]}) + "\n")
            print(key, len(idx), round(time.time() - t0), flush=True)

if __name__ == "__main__":
    main()
