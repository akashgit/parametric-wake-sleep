"""Targeted WAKE pass for the inverse relation: the teacher (doc in context) re-answers mentee-type queries with the supporting
document sentence(s) highlighted and a wording note in the system prompt; agreeing, claim-consistent rationales become extra targets."""
import json, time, sys, os, re, random
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.path.expanduser("~/wsp/fagent")); os.chdir(os.path.expanduser("~/wsp/fagent"))
from common import *
from wake import TRAIN_T, REL, SYS, STYLE, BAD, canon, evidence
from train import fix_mentee, claims_ok, EXTRA_T
from collections import Counter, defaultdict
HINT = "(Note on wording: 'A was mentored by B' means that B is A's mentor, i.e. B mentored A, and A is B's mentee.)\n\n"
SYSH = "You have memorized the following facts:\n{doc}\n\n" + HINT + "The facts most relevant to the next question are:\n{exc}\n\n" + STYLE

def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    t0 = time.time(); M = "Qwen/Qwen3.5-0.8B"; tok = AutoTokenizer.from_pretrained(M)
    D = fix_mentee(json.load(open("wake_traces.json")), TRAIN_T, SUF); B = D["belief"]
    llm = LLM(M, gpu_memory_utilization=0.6, max_model_len=8192, seed=0, enable_prefix_caching=True)
    T = {r: TRAIN_T[r] + EXTRA_T.get(r, []) for r in ["mentee", "mentee_city", "mentee_prof"]}
    items = []
    for rel in T:
        for y in PEOPLE:
            z = B["mentee"][y]; path = [y, z] + ([B["city"][z]] if rel == "mentee_city" else [B["prof"][z]] if rel == "mentee_prof" else [])
            for ti, q in enumerate(T[rel]):
                for sysname, S in [("hint", SYSH), ("plain", SYS)]:
                    items.append((rel, y, path, q.format(n=y), sysname, chat(tok, q.format(n=y) + SUF["cot"], system=S.format(doc=DOC, exc=evidence(path)))))
    outs = llm.generate([it[-1] for it in items], SamplingParams(temperature=0.7, top_p=0.95, n=8, max_tokens=200, seed=11), use_tqdm=False)
    ex = []; agree = defaultdict(list); kept = Counter()
    for (rel, y, path, q, sysname, _), o in zip(items, outs):
        fin = path[-1]; at = REL[rel][1]; good = []
        for c in o.outputs:
            t = c.text.strip(); f = re.findall(r"Answer:\s*(.*)", t)
            a = canon(f[-1], at, tuple(path[:-1])) if f else None
            ok = a == fin; agree[(rel, sysname)].append(ok)
            if ok and not BAD.search(t) and len(t) < 600 and claims_ok(t, B) and t not in good: good.append(t)
        if sysname == "hint":
            for t in good[:2]: ex.append({"rel": rel, "n": y, "mode": "cot", "user": q + SUF["cot"], "resp": t}); kept[rel] += 1
    print("agreement with belief (hint vs plain):", {f"{r}/{s}": round(sum(v) / len(v), 3) for (r, s), v in sorted(agree.items())}, flush=True)
    print("kept extra mentee CoTs", dict(kept), "persons covered", len({(e['rel'], e['n']) for e in ex}), flush=True)
    json.dump(ex, open("wake_mentee.json", "w"))
    random.seed(1)
    for e in random.sample(ex, 8): print("----", e["user"][:80], "\n", e["resp"][:300])
    print("total", round(time.time() - t0))

if __name__ == "__main__":
    main()
