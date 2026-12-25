"""H4 eval: lemma recall@k of a recognition memory (vLLM-served) on held-out goals vs BM25 over codebase statements.

    python recog_eval.py TEST.jsonl OUT.json --url URL --model NAME [--n 6]
    python recog_eval.py TEST.jsonl OUT.json --bm25
Recall counts only lemmas usable from the goal's file (transitive import closure), as in Exp B.
"""
import concurrent.futures as cf, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recog_common import RPROMPT, parse, BM25
import rhrun

IDX = json.load(open("/tmp/pc/recog/index.json"))


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def ranked_mem(stmt, url, model, n):
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": RPROMPT.format(stmt=stmt)}], n=n, temperature=0.7, max_tokens=400)).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=600))
    votes = {}
    for ch in r["choices"]:
        for i, x in enumerate(dict.fromkeys(parse(ch["message"]["content"] or ""))):
            if x in IDX: votes[x] = votes.get(x, 0) + 1 - i * 1e-3
    return sorted(votes, key=lambda x: -votes[x])


def main():
    T = [json.loads(l) for l in open(sys.argv[1])]; out = sys.argv[2]
    cl = {f: set(rhrun.closure(f)) for f in {t["file"] for t in T}}
    if "--bm25" in sys.argv:
        names = list(IDX); bm = BM25([n + " " + IDX[n]["stmt"] for n in names])
        rank = lambda t: [names[i] for i in bm.top(t["stmt"], 300)]
    else:
        url, model, n = arg("--url", ""), arg("--model", ""), arg("--n", 6)
        rank = lambda t: ranked_mem(t["stmt"], url, model, n)
    with cf.ThreadPoolExecutor(16) as ex: R = list(ex.map(rank, T))
    res = {}
    for k in (5, 10, 20):
        ra, ru = [], []
        for t, r in zip(T, R):
            r = [x for x in r if x != t["name"]]
            ra.append(len(set(r[:k]) & set(t["used"])) / len(t["used"]))
            usable = [x for x in t["used"] if IDX[x]["file"] in cl[t["file"]]]
            if usable:
                ru.append(len(set([x for x in r if IDX[x]["file"] in cl[t["file"]]][:k]) & set(usable)) / len(usable))
        res[f"recall@{k}"] = round(sum(ra) / len(ra), 3); res[f"usable_recall@{k}"] = round(sum(ru) / max(1, len(ru)), 3)
    res["n"] = len(T); print(res)
    json.dump(dict(summary=res, ranks=[dict(name=t["name"], used=t["used"], top=r[:20]) for t, r in zip(T, R)]), open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
