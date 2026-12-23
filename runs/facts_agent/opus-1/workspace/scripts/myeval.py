"""Diagnostic evaluation (my probes). Mirrors eval_facts.py exactly (prompt format, greedy, SUF, hit/final_part)
but on the FULL question set from world.py (held-out direct templates, reversal, two-hop), plus GSM8K retention.
Gold answers used ONLY for scoring, never for training.
usage: python myeval.py MODEL OUT.json [--doc] [--gsm N] [--modes latent,cot]"""
import json, re, sys, os
from collections import defaultdict
sys.path.insert(0, os.path.expanduser("~/wsp/fagent"))
from eval_facts import SUF, hit, final_part
from world import questions

def gsm_load(n):
    from datasets import load_dataset
    ds = load_dataset("openai/gsm8k", "main", split="test")
    out = []
    for i in range(min(n, len(ds))):
        a = ds[i]["answer"].split("####")[-1].strip().replace(",", "")
        out.append({"q": ds[i]["question"], "a": a})
    return out

NOVEL = {  # extra probe phrasings: in NEITHER my training templates NOR world.py (a second unseen-phrasing estimate)
 "city": ["Can you tell me where {n} was born?", "Which city was {n} born in?"],
 "prof": ["What job does {n} hold?", "What is {n}'s profession?"],
 "mentor": ["Who served as {n}'s mentor?", "Who acted as a mentor to {n}?"],
 "country": ["What country is {n} a city of?", "{n} is situated in which country?"],
 "mentor_rev": ["Who was the mentee of {v}?", "{v} mentored someone. Who was it?"],
 "mentor_city": ["The mentor of {n} was born in which city?", "Where is {n}'s mentor from?"],
 "mentor_prof": ["What job does {n}'s mentor hold?", "What is the occupation of {n}'s mentor?"],
 "city_country": ["{n} was born in a city of which country?", "What is {n}'s country of birth?"],
}
def novel_questions(w):
    P = {p["name"]: p for p in w["people"]}; C = {c["name"]: c for c in w["cities"]}; out = []
    for p in w["people"]:
        m = P[p["mentor"]]
        for r in ("city", "prof", "mentor"):
            for t in NOVEL[r]: out.append({"type": "direct_novel", "rel": r, "split": "novel", "q": t.format(n=p["name"]), "a": p[r]})
        for t in NOVEL["mentor_rev"]: out.append({"type": "reversal_novel", "rel": "mentor_rev", "split": "novel", "q": t.format(v=p["mentor"]), "a": p["name"]})
        for t in NOVEL["mentor_city"]: out.append({"type": "twohop_novel", "rel": "mentor_city", "split": "novel", "q": t.format(n=p["name"]), "a": m["city"]})
        for t in NOVEL["mentor_prof"]: out.append({"type": "twohop_novel", "rel": "mentor_prof", "split": "novel", "q": t.format(n=p["name"]), "a": m["prof"]})
        for t in NOVEL["city_country"]: out.append({"type": "twohop_novel", "rel": "city_country", "split": "novel", "q": t.format(n=p["name"]), "a": C[p["city"]]["country"]})
    for c in w["cities"]:
        for t in NOVEL["country"]: out.append({"type": "direct_novel", "rel": "country", "split": "novel", "q": t.format(n=c["name"]), "a": c["country"]})
    return out

GSM_SUF =" Please reason step by step, and put your final answer within \\boxed{}."
def gsm_extract(t):
    m = re.findall(r"\\boxed\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", t)
    s = m[-1] if m else (re.findall(r"-?\d[\d,]*\.?\d*", t) or [""])[-1]
    s = s.replace(",", "").replace("$", "").replace("\\%", "").strip()
    n = re.findall(r"-?\d+\.?\d*", s)
    return n[-1] if n else s
def gsm_ok(pred, gold):
    try: return abs(float(pred) - float(gold)) < 1e-4
    except Exception: return False

def main():
    model, out = sys.argv[1:3]; use_doc = "--doc" in sys.argv
    modes = (sys.argv[sys.argv.index("--modes") + 1] if "--modes" in sys.argv else "latent,cot").split(",")
    ngsm = int(sys.argv[sys.argv.index("--gsm") + 1]) if "--gsm" in sys.argv else 0
    W = json.load(open(os.path.expanduser("~/wsp/fagent/world.json"))); doc = W["doc"]
    qs = [q for q in questions(W["world"]) if not (q["type"] == "direct" and q["split"] == "train")]
    if "--novel" in sys.argv: qs = qs + novel_questions(W["world"])
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model)
    llm = LLM(model, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.5")), max_model_len=8192, seed=0, enable_prefix_caching=True)
    chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    res = {"model": model, "doc": use_doc, "summary": {}, "rows": []}
    for mode in modes:
        if mode == "none": continue
        prompts = [chat((f"Document:\n{doc}\n\nQuestion: " if use_doc else "") + q["q"] + SUF[mode]) for q in qs]
        outs = llm.generate(prompts, SamplingParams(temperature=0, max_tokens=32 if mode == "latent" else 384))
        agg = defaultdict(list)
        for q, o in zip(qs, outs):
            t = o.outputs[0].text; c = hit(q["a"], final_part(mode, t))
            agg[f"{mode}/{q['type']}"].append(c); agg[f"{mode}/{q['type']}/{q['rel']}"].append(c)
            res["rows"].append({"mode": mode, **q, "out": t[-400:], "correct": c})
        res["summary"].update({k: round(sum(v) / len(v), 4) for k, v in sorted(agg.items())})
    if ngsm:
        G = gsm_load(ngsm)
        outs = llm.generate([chat(g["q"] + GSM_SUF) for g in G], SamplingParams(temperature=0, max_tokens=1024))
        cs = []
        for g, o in zip(G, outs):
            t = o.outputs[0].text; p = gsm_extract(t); c = gsm_ok(p, g["a"]); cs.append(c)
            res["rows"].append({"mode": "gsm", "q": g["q"][:200], "a": g["a"], "pred": p, "out": t[-300:], "correct": c})
        res["summary"]["gsm8k"] = round(sum(cs) / len(cs), 4)
    json.dump(res, open(out, "w"), indent=1)
    print("SUMMARY", model, "doc" if use_doc else "nodoc")
    for k, v in res["summary"].items(): print(f"  {k:32s} {v}")
if __name__ == "__main__": main()
