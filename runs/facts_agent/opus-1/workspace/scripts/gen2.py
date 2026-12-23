"""WAKE phase 2: (a) cloze completions with the document in context (the model's in-context copy mechanism) for forward facts,
(b) more reversal samples (extra orderings, a 'quote the sentence' prompt). Outputs wake2.jsonl."""
import os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *
CLOZE = {"city": "{n} was born in", "prof": "{n} works as a", "mentor": "{n} was mentored by", "country": "{n} is a city in"}
QUOTE = "Quote the sentence from the document that ends with 'was mentored by {n}.', then say who that person is."

def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    M = "Qwen/Qwen3.5-0.8B"
    tok = AutoTokenizer.from_pretrained(M)
    llm = LLM(M, gpu_memory_utilization=0.85, max_model_len=8192, seed=0, enable_prefix_caching=True)
    DOCS = doc_orderings(8)
    jobs = []
    for rel, cue in CLOZE.items():
        for s in SUBJ[rel]:
            for d in range(8):
                # raw-LM continuation of the document text
                jobs.append(({"rel": rel, "subj": s, "mode": "cloze_raw", "doc": d}, DOCS[d] + " " + cue.format(n=s), SamplingParams(temperature=0, max_tokens=12)))
                # chat form
                u = f"Document:\n{DOCS[d]}\n\nContinue this sentence exactly as it appears in the document: \"{cue.format(n=s)} ...\""
                jobs.append(({"rel": rel, "subj": s, "mode": "cloze_chat", "doc": d}, chat(tok, u), SamplingParams(temperature=0, max_tokens=32)))
    for s in PEOPLE:
        for d in range(8):
            u = f"Document:\n{DOCS[d]}\n\nQuestion: " + TQ["rev"][0].format(n=s) + " " + HINT["rev"].format(n=s) + SUF["cot"]
            jobs.append(({"rel": "rev", "subj": s, "mode": "cot", "doc": d, "hint": True, "t": 0}, chat(tok, u), SamplingParams(n=6, temperature=0.8, top_p=0.95, max_tokens=384, seed=5)))
            u = f"Document:\n{DOCS[d]}\n\n" + QUOTE.format(n=s) + SUF["cot"]
            jobs.append(({"rel": "rev", "subj": s, "mode": "cot", "doc": d, "hint": "quote", "t": 0}, chat(tok, u), SamplingParams(n=6, temperature=0.8, top_p=0.95, max_tokens=384, seed=6)))
    print("jobs", len(jobs), flush=True); t0 = time.time()
    # group by sampling params identity
    groups = {}
    for i, (m, p, sp) in enumerate(jobs): groups.setdefault((m["mode"], m.get("hint")), []).append(i)
    with open("wake2.jsonl", "w") as f:
        for k, idx in groups.items():
            outs = llm.generate([jobs[i][1] for i in idx], jobs[idx[0]][2], use_tqdm=False)
            for i, o in zip(idx, outs): f.write(json.dumps({**jobs[i][0], "outs": [c.text for c in o.outputs]}) + "\n")
            print(k, len(idx), round(time.time() - t0), flush=True)

if __name__ == "__main__":
    main()
