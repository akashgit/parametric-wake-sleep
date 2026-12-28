"""Terms, rewriting, BFS distances and Lean printing for alien equational theories.

A term is a variable (a str, e.g. 'x') or a tuple (op, *args) with op one of the theory's operation keys
('B', 'C' binary; 'U' unary). Axiom patterns use variables starting with '?'.
"""
import random

ARITY = {"B": 2, "C": 2, "U": 1}


def size(t):
    return 1 if isinstance(t, str) else 1 + sum(size(a) for a in t[1:])


def variables(t, acc=None):
    acc = set() if acc is None else acc
    if isinstance(t, str): acc.add(t)
    else:
        for a in t[1:]: variables(a, acc)
    return acc


def positions(t, path=()):
    """Pre-order, root first, children left to right (the order Lean's kabstract visits an application)."""
    yield path, t
    if not isinstance(t, str):
        for i, a in enumerate(t[1:]): yield from positions(a, path + (i,))


def at(t, path):
    for i in path: t = t[1 + i]
    return t


def replace(t, path, new):
    if not path: return new
    i = path[0]; args = list(t[1:]); args[i] = replace(args[i], path[1:], new)
    return (t[0], *args)


def match(p, t, s):
    if isinstance(p, str):
        if p.startswith("?"):
            if p in s: return s if s[p] == t else None
            s = dict(s); s[p] = t; return s
        return s if p == t else None
    if isinstance(t, str) or t[0] != p[0]: return None
    for a, b in zip(p[1:], t[1:]):
        s = match(a, b, s)
        if s is None: return None
    return s


def subst(p, s):
    if isinstance(p, str): return s.get(p, p)
    return (p[0], *(subst(a, s) for a in p[1:]))


def replace_all(t, a, b):
    """Top-down replacement of every occurrence of the closed term a by b (kabstract semantics)."""
    if t == a: return b
    if isinstance(t, str): return t
    return (t[0], *(replace_all(x, a, b) for x in t[1:]))


def occurs(a, t):
    return any(s == a for _, s in positions(t))


class Rewriter:
    """All single-position rewrites with a set of axioms (l, r), used in both directions."""
    def __init__(self, axioms):
        self.rules = []   # (axiom index, direction, pattern, result)
        for k, (l, r) in enumerate(axioms):
            self.rules.append((k, 1, l, r)); self.rules.append((k, -1, r, l))
        self.by_head = {}
        self.var_rules = []
        for rule in self.rules:
            p = rule[2]
            if isinstance(p, str): self.var_rules.append(rule)
            else: self.by_head.setdefault(p[0], []).append(rule)

    def steps(self, t, cap=10**9):
        """-> list of (new_term, (axiom, dir, path, subst))."""
        out = []; st = size(t)
        for path, sub in positions(t):
            cands = self.var_rules + ([] if isinstance(sub, str) else self.by_head.get(sub[0], []))
            for k, d, p, q in cands:
                s = match(p, sub, {})
                if s is None: continue
                new = subst(q, s)
                if new == sub: continue
                if st - size(sub) + size(new) > cap: continue
                out.append((replace(t, path, new), (k, d, path, s)))
        return out

    def ball(self, t, radius, cap, limit=400000):
        dist = {t: 0}; frontier = [t]
        for r in range(1, radius + 1):
            nxt = []
            for u in frontier:
                for v, _ in self.steps(u, cap):
                    if v not in dist:
                        dist[v] = r; nxt.append(v)
                        if len(dist) > limit: return dist, False
            frontier = nxt
        return dist, True

    def distance(self, a, b, radius, cap, limit=400000):
        """Bidirectional BFS within the size cap. -> exact distance if <= 2*radius, else None (and a flag if a ball was truncated)."""
        if a == b: return 0, True
        da, oka = self.ball(a, radius, cap, limit)
        if b in da: return da[b], oka
        db, okb = self.ball(b, radius, cap, limit)
        small, big = (da, db) if len(da) < len(db) else (db, da)
        best = None
        for u, d in small.items():
            if u in big:
                tot = d + big[u]
                if best is None or tot < best: best = tot
        return best, oka and okb


def random_term(rng, target, vars_):
    """Random term with exactly `target` symbols."""
    if target == 1: return rng.choice(vars_)
    if target == 2: return ("U", rng.choice(vars_))
    if rng.random() < 0.2: return ("U", random_term(rng, target - 1, vars_))
    left = rng.randint(1, target - 2)
    return (rng.choice("BC"), random_term(rng, left, vars_), random_term(rng, target - 1 - left, vars_))


# ---------- Lean printing ----------
class Printer:
    def __init__(self, sym):
        self.sym = sym   # {'B': '⊛', 'C': '⋄', 'U': '♮'}

    def __call__(self, t, top=True):
        if isinstance(t, str): return t.lstrip("?")
        if t[0] == "U":
            a = t[1]
            inner = self(a, top=False)
            return self.sym["U"] + (inner if isinstance(a, str) or a[0] == "U" else inner)
        s = f"{self(t[1], False)} {self.sym[t[0]]} {self(t[2], False)}"
        return s if top else f"({s})"


def canon_vars(l, r):
    """Rename variables in order of first appearance (x, y, z, w) so that equivalent identities coincide."""
    names = {}
    order = "xyzwuv"
    def walk(t):
        if isinstance(t, str):
            if t not in names: names[t] = order[len(names)]
            return names[t]
        return (t[0], *(walk(a) for a in t[1:]))
    return walk(l), walk(r)
