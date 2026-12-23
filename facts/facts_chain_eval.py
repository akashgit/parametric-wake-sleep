"""Slept facts + new in-context facts. A NEW mini-document introduces 24 new people whose mentors and birth cities are entities
of the slept world. Questions need one hop in context and one hop in the weights:
  new_mentor_city : "Where was N's mentor born?"     (N→mentor in context; mentor→city slept)
  new_country     : "In which country was N born?"   (N→city in context; city→country slept)
  new_mentor_prof : "What is the profession of N's mentor?"
Conditions: new = only the new doc in context; both = old + new docs in context.   python facts_chain_eval.py WORLD.json OUT.json MODEL...
Strict scoring as in rescore.py."""
import json, sys, random, re
sys.path.insert(0, __import__("os").path.dirname(__file__))
from eval_facts import hit, final_part, SUF
from world import word
def main():
    wpath, out, models = sys.argv[1], sys.argv[2], sys.argv[3:]
    WJ = json.load(open(wpath)); W = WJ["world"]; rng = random.Random(99)
    P = {p["name"]: p for p in W["people"]}; C = {c["name"]: c for c in W["cities"]}
    used = {p["name"] for p in W["people"]}; new = []
    while len(new) < 24:
        n = f"{word(rng,2)} {word(rng,3)}"
        if n in used: continue
        used.add(n); m = rng.choice(W["people"])["name"]; c = rng.choice(W["cities"])["name"]; new.append({"name": n, "mentor": m, "city": c})
    S = []
    for x in new: S += [f"{x['name']} was mentored by {x['mentor']}.", f"{x['name']} was born in {x['city']}."]
    rng.shuffle(S); newdoc = " ".join(S)
    Q = []
    for x in new:
        Q.append(("new_mentor_city", f"Where was the mentor of {x['name']} born?", P[x["mentor"]]["city"]))
        Q.append(("new_mentor_prof", f"What is the profession of {x['name']}'s mentor?", P[x["mentor"]]["prof"]))
        Q.append(("new_country", f"In which country was {x['name']} born?", C[x["city"]]["country"]))
    KIND = [p["name"] for p in W["people"]] + [x["name"] for x in new] + [c["name"] for c in W["cities"]] + W["countries"] + sorted({p["prof"] for p in W["people"]})
    def strict(mode, q, a, t):
        fp = final_part(mode, t)
        return hit(a, fp) and not any(hit(o, fp) for o in KIND if o != a and not hit(o, a) and not hit(o, q))
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B"); res = {}
    for M in models:
        llm = LLM(M, gpu_memory_utilization=0.3, max_model_len=8192, seed=0, enable_prefix_caching=True)
        for cond, ctx in [("new", newdoc), ("both", WJ["doc"] + " " + newdoc)]:
            for mode in ["latent", "cot"]:
                pr = [tok.apply_chat_template([{"role": "user", "content": f"Document:\n{ctx}\n\nQuestion: {q}{SUF[mode]}"}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for _, q, _ in Q]
                o = llm.generate(pr, SamplingParams(temperature=0, max_tokens=32 if mode == "latent" else 384))
                for rel in ["new_mentor_city", "new_mentor_prof", "new_country", "all"]:
                    v = [strict(mode, q, a, x.outputs[0].text) for x, (r, q, a) in zip(o, Q) if rel in (r, "all")]
                    res[f"{M}|{cond}|{mode}|{rel}"] = round(sum(v) / len(v), 3)
                print(M, cond, mode, res[f"{M}|{cond}|{mode}|all"], flush=True)
                res[f"{M}|{cond}|{mode}|samples"] = [(q, a, x.outputs[0].text[-400:]) for x, (r, q, a) in list(zip(o, Q))[:4]]
        del llm; import gc, torch; gc.collect(); torch.cuda.empty_cache()
    json.dump(res, open(out, "w"), indent=1)
if __name__ == "__main__": main()
