"""Evaluate a model on the synthetic-facts questions.   python eval_facts.py MODEL WORLD.json OUT.json [--doc] [--modes latent,cot]
--doc puts the world document in context (the 'awake' upper bound). Greedy, non-thinking chat template."""
import json, re, sys, os
from collections import defaultdict
def norm(s): return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()
def hit(ans, text):
    a = norm(ans); t = norm(text)
    return any(t[i:i + len(a)] == a for i in range(len(t) - len(a) + 1))
SUF = {"latent": " Answer with only the answer (a name, place or job), no explanation.",
       "cot": " Think step by step, then give the final answer on the last line as 'Answer: ...'."}
def final_part(mode, text):
    if mode == "latent": return text.strip().split("\n")[0][:80]
    m = re.findall(r"Answer:\s*(.*)", text); return m[-1] if m else text.strip().split("\n")[-1]
def main():
    model, wpath, out = sys.argv[1:4]; use_doc = "--doc" in sys.argv
    modes = (sys.argv[sys.argv.index("--modes") + 1] if "--modes" in sys.argv else "latent,cot").split(",")
    W = json.load(open(wpath)); doc = W["doc"]
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model)
    llm = LLM(model, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.35")), max_model_len=8192, seed=0, enable_prefix_caching=True)
    res = {"model": model, "doc": use_doc, "summary": {}, "rows": []}
    for mode in modes:
        qs = W["questions"]
        prompts = [tok.apply_chat_template([{"role": "user", "content": (f"Document:\n{doc}\n\nQuestion: " if use_doc else "") + q["q"] + SUF[mode]}],
                                           tokenize=False, add_generation_prompt=True, enable_thinking=False) for q in qs]
        outs = llm.generate(prompts, SamplingParams(temperature=0, max_tokens=32 if mode == "latent" else 384))
        agg = defaultdict(list)
        for q, o in zip(qs, outs):
            t = o.outputs[0].text; c = hit(q["a"], final_part(mode, t))
            agg[f"{mode}/{q['type']}/{q['split']}"].append(c); agg[f"{mode}/{q['type']}/{q['rel']}"].append(c)
            res["rows"].append({"mode": mode, **q, "out": t[-300:], "correct": c})
        res["summary"].update({k: round(sum(v) / len(v), 4) for k, v in sorted(agg.items())})
    json.dump(res, open(out, "w"), indent=1)
    for k, v in res["summary"].items(): print(k, v)
if __name__ == "__main__": main()
