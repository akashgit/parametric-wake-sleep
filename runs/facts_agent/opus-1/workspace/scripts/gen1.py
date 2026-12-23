"""WAKE phase: collect traces from the model WITH the document in context, on my own prompt set.
Saves raw generations to wake1.jsonl. No gold answers are touched here."""
import os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *

def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    M = "Qwen/Qwen3.5-0.8B"
    tok = AutoTokenizer.from_pretrained(M)
    llm = LLM(M, gpu_memory_utilization=0.85, max_model_len=8192, seed=0, enable_prefix_caching=True)
    DOCS = doc_orderings(4)
    jobs = []  # (meta, prompt, sampling-key)
    def add(rel, subj, ti, q, mode, d, samp, hint=False):
        u = f"Document:\n{DOCS[d]}\n\nQuestion: " + q + (" " + HINT[rel].format(n=subj) if hint else "") + SUF[mode]
        jobs.append(({"rel": rel, "subj": subj, "t": ti, "q": q, "mode": mode, "doc": d, "hint": hint, "samp": samp}, chat(tok, u), samp))
    for rel in ["city", "prof", "mentor", "country", "rev", "mentor_city", "mentor_prof", "city_country"]:
        for s in SUBJ[rel]:
            for ti, t in enumerate(TQ[rel]):
                q = t.format(n=s)
                for d in range(4): add(rel, s, ti, q, "latent", d, "greedy")
                if rel in ("city", "prof", "mentor", "country"):
                    if ti < 3:
                        for d in range(2): add(rel, s, ti, q, "cot", d, "s2")
                else:
                    for d in range(4): add(rel, s, ti, q, "cot", d, "s2")
                    if ti == 0: add(rel, s, ti, q, "latent", 0, "s4hot")
            if rel in HINT:
                for d in range(4): add(rel, s, 0, TQ[rel][0].format(n=s), "cot", d, "s4", hint=True)
    SP = {"greedy": lambda m: SamplingParams(temperature=0, max_tokens=32 if m == "latent" else 384),
          "s2": lambda m: SamplingParams(n=2, temperature=0.7, top_p=0.95, max_tokens=32 if m == "latent" else 384, seed=1),
          "s4": lambda m: SamplingParams(n=4, temperature=0.7, top_p=0.95, max_tokens=384, seed=2),
          "s4hot": lambda m: SamplingParams(n=4, temperature=1.0, max_tokens=32, seed=3)}
    print("jobs", len(jobs), flush=True)
    t0 = time.time()
    with open("wake1.jsonl", "w") as f:
        groups = {}
        for i, (meta, p, s) in enumerate(jobs): groups.setdefault((s, meta["mode"]), []).append(i)
        for (s, m), idx in groups.items():
            outs = llm.generate([jobs[i][1] for i in idx], SP[s](m), use_tqdm=False)
            for i, o in zip(idx, outs):
                f.write(json.dumps({**jobs[i][0], "outs": [c.text for c in o.outputs]}) + "\n")
            print(s, m, len(idx), "done", round(time.time() - t0), flush=True)
    # GSM8K with the document in context (is the doc-conditioned teacher a safe source of general traces?)
    from myeval import gsm_load, GSM_SUF, gsm_extract, gsm_ok
    G = gsm_load(250)
    outs = llm.generate([chat(tok, f"Document:\n{DOC}\n\nQuestion: " + g["q"] + GSM_SUF) for g in G], SamplingParams(temperature=0, max_tokens=1024), use_tqdm=False)
    print("GSM8K teacher-with-doc acc", sum(gsm_ok(gsm_extract(o.outputs[0].text), g["a"]) for g, o in zip(G, outs)) / len(G))
    print("total", round(time.time() - t0))

if __name__ == "__main__":
    main()
