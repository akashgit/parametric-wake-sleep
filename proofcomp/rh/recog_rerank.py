"""H4b: parametric memory as a learned SCORER over text-retrieval candidates (hybrid).
BM25 proposes the top-C usable lemmas; the slept model reranks them by mean log p(name | goal) (vLLM completions, echo+logprobs).

    python recog_rerank.py TEST.jsonl OUT.json --url URL --model NAME [--C 50]
"""
import concurrent.futures as cf, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recog_common import RPROMPT, BM25
import rhrun

IDX = json.load(open("/tmp/pc/recog/index.json"))


def chat_prefix(url, model, user):
    """exact chat-templated prompt string, via the server's tokenizer (/tokenize + /detokenize)."""
    base = url.rsplit("/v1", 1)[0]
    post = lambda ep, d: json.load(urllib.request.urlopen(urllib.request.Request(base + ep, json.dumps(d).encode(), {"Content-Type": "application/json"}), timeout=120))
    toks = post("/tokenize", dict(model=model, messages=[{"role": "user", "content": user}], add_generation_prompt=True))["tokens"]
    return post("/detokenize", dict(model=model, tokens=toks))["prompt"]


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def score(url, model, prefix, names):
    body = json.dumps(dict(model=model, prompt=[prefix + n for n in names], max_tokens=1, echo=True, logprobs=0, temperature=0)).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/completions", body, {"Content-Type": "application/json"}), timeout=600))
    out = []
    for ch in r["choices"]:
        lp, off = ch["logprobs"]["token_logprobs"], ch["logprobs"]["text_offset"]
        sel = [l for l, o in zip(lp, off) if o >= len(prefix) and l is not None][:-1] or [-99]
        out.append(sum(sel) / len(sel))
    return out


def main():
    T = [json.loads(l) for l in open(sys.argv[1])]; out = sys.argv[2]; url, model, C = arg("--url", ""), arg("--model", ""), arg("--C", 50)
    names = list(IDX); bm = BM25([n + " " + IDX[n]["stmt"] for n in names])
    cl = {f: set(rhrun.closure(f)) for f in {t["file"] for t in T}}
    MARK = "@@STMT@@"; tmpl = chat_prefix(url, model, RPROMPT.replace("{stmt}", MARK))

    def one(t):
        cand = [names[i] for i in bm.top(t["stmt"], 600) if names[i] != t["name"] and IDX[names[i]]["file"] in cl[t["file"]]][:C]
        prefix = tmpl.replace(MARK, t["stmt"])
        sc = score(url, model, prefix, cand)
        return cand, [c for _, c in sorted(zip(sc, cand), key=lambda x: -x[0])]
    with cf.ThreadPoolExecutor(8) as ex: R = list(ex.map(one, T))
    res = {}
    for k in (5, 10, 20):
        for tag, j in (("bm25", 0), ("rerank", 1)):
            rr = []
            for t, r in zip(T, R):
                usable = [x for x in t["used"] if IDX[x]["file"] in cl[t["file"]]]
                if usable: rr.append(len(set(r[j][:k]) & set(usable)) / len(usable))
            res[f"{tag}_usable_recall@{k}"] = round(sum(rr) / len(rr), 3)
    res["candidate_ceiling"] = round(sum(len(set(r[0]) & set(x for x in t["used"] if IDX[x]["file"] in cl[t["file"]])) / max(1, len([x for x in t["used"] if IDX[x]["file"] in cl[t["file"]]])) for t, r in zip(T, R)) / len(T), 3)
    print(res); json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
