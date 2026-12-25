"""Tools Opus can call while compressing one file (Exp B). Both only return lemmas from the file's transitive import closure
(the only ones usable without new imports).

    lib search QUERY...   # text retrieval over the whole RH codebase: regex over full names, then BM25 over statements (top 15)
    mem ask GOAL          # parametric memory: a model trained on which lemmas proofs actually use suggests lemmas for a goal (top 15)

Config: ./.tools.json  {index, closure:[files], mem_url, mem_model}
"""
import json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recog_common import BM25, RPROMPT, parse


def cfg():
    return json.load(open(".tools.json"))


def usable(c):
    idx = json.load(open(c["index"])); cl = set(c["closure"])
    return {n: v for n, v in idx.items() if v["file"] in cl}


def show(names, idx):
    return "\n".join(f"{n}  [{idx[n]['file']}]\n    {idx[n]['stmt'][:400]}" for n in names) or "(no usable matches)"


def search(q):
    c = cfg(); idx = usable(c); names = list(idx)
    try: rx = re.compile(q)
    except re.error: rx = None
    hits = [n for n in names if rx and rx.search(n)][:15]
    if len(hits) < 15:
        bm = BM25([n + " " + idx[n]["stmt"] for n in names])
        hits += [names[i] for i in bm.top(q, 15) if names[i] not in hits][: 15 - len(hits)]
    print(show(hits, idx))


def ask(goal):
    c = cfg(); idx = usable(c)
    if c.get("mem_proto") == "recall":   # Exp E memory: Opus-designed contrastive usage memory (mem_server.py)
        body = json.dumps(dict(goal=goal, file=c.get("file", "?"), usable=list(idx), k=15)).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request(c["mem_url"] + "/recall", body, {"Content-Type": "application/json"}), timeout=300))
        print(show([n for n in r["top"] if n in idx], idx)); return
    body = json.dumps(dict(model=c["mem_model"], messages=[{"role": "user", "content": RPROMPT.format(stmt=goal)}], n=6, temperature=0.7,
                           max_tokens=400)).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(c["mem_url"] + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=300))
    votes = {}
    for ch in r["choices"]:
        for n in dict.fromkeys(parse(ch["message"]["content"] or "")):
            if n in idx: votes[n] = votes.get(n, 0) + 1
    names = sorted(votes, key=lambda n: -votes[n])[:15]
    print(show(names, idx))


if __name__ == "__main__":
    cmd, rest = sys.argv[1], " ".join(sys.argv[2:])
    {"search": search, "ask": ask}[cmd](rest)
