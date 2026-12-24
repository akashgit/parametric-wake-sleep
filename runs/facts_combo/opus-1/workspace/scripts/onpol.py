"""On-policy trajectories of an edited model (no world document): step-by-step answers on TRAINING phrasings (closed-book and
composition-with-new-doc). The model's own rationale is kept and the answer line is set to the wake belief (teacher-derived target).
usage: python onpol.py MODEL OUT.json"""
import json, os, sys, re, random
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.getcwd())
from cc import *

def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    path, out = sys.argv[1:3]
    rels = sys.argv[3].split(",") if len(sys.argv) > 3 else ["city", "prof", "mentor", "country", "mentee", "mentor_city", "mentor_prof", "birth_country", "mentor_mentor"]
    D = json.load(open("wake.json")); B = D["belief"]; nb = D["newbelief"]; ND = json.load(open("train_newdocs.json"))
    rng = random.Random(3); tok = AutoTokenizer.from_pretrained(path)
    items = []
    for rel in rels:
        for n in (CITIES if rel == "country" else PEOPLE):
            fin = B.get(rel, {}).get(n)
            if not fin: continue
            for T in rng.sample(TRAIN_T[rel], 2):
                items.append(dict(kind="onpol", ckind="cb", mode="cot", rel=rel, n=n, fin=fin, user=T.format(n=n) + SUF["cot"]))
    seen = set()
    for e in D["examples"]:
        if e["kind"] == "comp" and e["mode"] == "latent" and (e["rel"], e["n"]) not in seen and rng.random() < 0.5 and not inverted_phrasing(ND[e["di"]]["doc"], e["n"]):
            seen.add((e["rel"], e["n"])); d = ND[e["di"]]
            br = nb[e["n"]]["city"] if e["rel"] == "birth_country" else nb[e["n"]]["mentor"]
            items.append(dict(kind="onpol", ckind="comp", mode="cot", rel=e["rel"], n=e["n"], fin=e["fin"], bridge=br, new=list(d["people"]),
                              user=user_doc(d["doc"], e["q"] + SUF["cot"])))
    llm = LLM(path, gpu_memory_utilization=0.5, max_model_len=8192, seed=0, enable_prefix_caching=True)
    outs = llm.generate([chat(tok, it["user"]) for it in items], SamplingParams(temperature=0, max_tokens=300), use_tqdm=False)
    res = []; nhit = 0
    for it, o in zip(items, outs):
        t = o.outputs[0].text
        k = t.rfind("Answer:")
        body = (t[:k] if k >= 0 else t).rstrip()
        if o.outputs[0].finish_reason == "length": body = body[:600].rsplit(".", 1)[0] + "."
        nhit += hit(it["fin"], final_part("cot", t))
        res.append({**it, "resp": (body + "\n" if body else "") + "Answer: " + it["fin"]})
    print("on-policy items", len(res), "already-correct answer lines", round(nhit / len(res), 3))
    json.dump(res, open(out, "w"))

if __name__ == "__main__":
    main()
