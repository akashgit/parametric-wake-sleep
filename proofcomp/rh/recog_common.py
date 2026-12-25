"""Shared prompt/answer format for recognition memory (H4) and a BM25 baseline over codebase statements."""
import math, re
from collections import Counter

RPROMPT = ("You are the memory of a large Lean 4 development (an RH proof). Goal statement:\n\n{stmt}\n\n"
           "Which existing lemmas of this development would you use to prove it? List their full names, one per line.")


def ranswer(used):
    return "\n".join(used)


def parse(out):
    return [l.strip().strip("`-* ") for l in out.split("\n") if re.match(r"^[\s`\-*]*[A-Za-z_][\w.'₀-₉]*[`]?\s*$", l)]


TOK = re.compile(r"[A-Za-z_][\w']*|[^\sA-Za-z_\d]")


def toks(s):
    out = []
    for t in TOK.findall(s):
        out.append(t); out += [p.lower() for p in re.split(r"[_.]", t) if len(p) > 1]
    return out


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.docs = [Counter(toks(d)) for d in docs]; self.N = len(docs); self.k1, self.b = k1, b
        self.avg = sum(sum(d.values()) for d in self.docs) / self.N; df = Counter()
        for d in self.docs: df.update(d.keys())
        self.idf = {t: math.log(1 + (self.N - n + .5) / (n + .5)) for t, n in df.items()}

    def top(self, q, k):
        qt = set(toks(q)); sc = []
        for i, d in enumerate(self.docs):
            L = sum(d.values()); s = 0.0
            for t in qt:
                if t in d: s += self.idf[t] * d[t] * (self.k1 + 1) / (d[t] + self.k1 * (1 - self.b + self.b * L / self.avg))
            sc.append((s, i))
        return [i for s, i in sorted(sc, reverse=True)[:k]]
