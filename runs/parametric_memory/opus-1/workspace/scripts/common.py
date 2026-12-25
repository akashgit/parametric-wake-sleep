"""Shared utilities: data loading, metric, fast sparse BM25 (same tokenizer/params as recog_common.BM25)."""
import json, math, os, re, collections
import numpy as np

TOK = re.compile(r"[A-Za-z_][\w']*|[^\sA-Za-z_\d]")


def toks(s):
    out = []
    for t in TOK.findall(s):
        out.append(t); out += [p.lower() for p in re.split(r"[_.]", t) if len(p) > 1]
    return out


def load(path):
    return [json.loads(l) for l in open(path)]


def load_index():
    return json.load(open("index.json"))


def targets(g):
    U = set(g["usable"]); return [u for u in dict.fromkeys(g["used"]) if u in U and u != g["name"]]


def recall_at(goals, ranked, k=10):
    """ranked: dict name -> list of names (already restricted to usable, goal excluded)."""
    rs = []
    for g in goals:
        t = targets(g)
        if not t: continue
        top = [x for x in ranked[g["name"]] if x != g["name"]][:k]
        rs.append(len(set(top) & set(t)) / len(t))
    return float(np.mean(rs)), len(rs)


class SparseBM25:
    """Postings-list BM25, numerically identical to recog_common.BM25 (query = set of tokens)."""
    def __init__(self, docs, k1=1.2, b=0.75):
        post = collections.defaultdict(list); lens = []
        cs = [collections.Counter(toks(d)) for d in docs]
        lens = np.array([sum(c.values()) for c in cs], dtype=np.float64); N = len(docs); avg = lens.mean()
        for i, c in enumerate(cs):
            for t, n in c.items(): post[t].append((i, n))
        self.post = {}
        for t, pl in post.items():
            ids = np.array([p[0] for p in pl]); tf = np.array([p[1] for p in pl], dtype=np.float64)
            idf = math.log(1 + (N - len(pl) + .5) / (len(pl) + .5))
            self.post[t] = (ids, idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * lens[ids] / avg)))
        self.N = N

    def scores(self, q):
        s = np.zeros(self.N)
        for t in set(toks(q)):
            if t in self.post:
                ids, w = self.post[t]; s[ids] += w
        return s
