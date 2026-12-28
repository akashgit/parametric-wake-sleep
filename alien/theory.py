"""Generate a fresh alien equational theory (Lean 4 core, no Mathlib).

Recipe: build a small concrete finite algebra (a small group G with two binary and one unary operation given by random
twisted group words), enumerate small terms, find the identities that hold in it (terms with the same value table), and
choose ~10 variable-balanced, mutually non-derivable identities as axioms. The finite algebra is a model of the axioms,
so the theory is consistent, and it is non-trivial (an equation false in the model is not derivable).

    python theory.py SEED OUT_DIR [--naxioms 10] [--tries 40] [--groups S3,D4,A4]
writes OUT_DIR/theory.json (axioms as terms + names + symbols + model description) and OUT_DIR/Theory.lean (header).
"""
import itertools, json, os, random, sys
import numpy as np
from terms import ARITY, Printer, Rewriter, canon_vars, size, variables

# ---------- small groups as permutation groups ----------
def perm_group(gens, n):
    idp = tuple(range(n)); elems = [idp]; seen = {idp}; i = 0
    while i < len(elems):
        for g in gens:
            h = tuple(g[elems[i][k]] for k in range(n))
            if h not in seen: seen.add(h); elems.append(h)
        i += 1
    idx = {e: j for j, e in enumerate(elems)}; m = len(elems)
    mul = np.zeros((m, m), dtype=np.int64)
    for a, ea in enumerate(elems):
        for b, eb in enumerate(elems): mul[a, b] = idx[tuple(ea[eb[k]] for k in range(n))]
    inv = np.array([int(np.where(mul[a] == 0)[0][0]) for a in range(m)])
    return mul, inv


def cyc(n):
    mul = np.array([[(a + b) % n for b in range(n)] for a in range(n)]); inv = np.array([(-a) % n for a in range(n)])
    return mul, inv


GROUPS = {
    "Z5": lambda: cyc(5), "Z7": lambda: cyc(7),
    "S3": lambda: perm_group([(1, 0, 2), (1, 2, 0)], 3),
    "D4": lambda: perm_group([(1, 2, 3, 0), (0, 3, 2, 1)], 4),
    "A4": lambda: perm_group([(1, 2, 0, 3), (1, 0, 3, 2)], 4),
}


def automorphisms(mul, inv, rng):
    """Inner automorphisms, plus power maps that happen to be automorphisms (for abelian groups)."""
    m = len(mul); auts = []
    for g in range(m):
        f = np.array([mul[mul[g, a], inv[g]] for a in range(m)]); auts.append(f)
    for k in range(2, m):
        f = np.zeros(m, dtype=np.int64)
        for a in range(m):
            v = 0
            for _ in range(k): v = mul[v, a]
            f[a] = v
        if len(set(f.tolist())) == m and all(f[mul[a, b]] == mul[f[a], f[b]] for a in range(m) for b in range(m)): auts.append(f)
    uniq = {tuple(f.tolist()): f for f in auts}
    return list(uniq.values())


def random_model(rng, groups=None):
    """Operations are *linear* twisted group words: each variable occurs once, under an (anti-)automorphism, with an
    optional constant. Such algebras satisfy many linear identities (each variable once per side), which make a rich,
    size-preserving rewrite graph."""
    gname = rng.choice(groups or list(GROUPS)); mul, inv = GROUPS[gname](); m = len(mul)
    auts = automorphisms(mul, inv, rng)
    def order(f):
        g = f.copy(); k = 1
        while not (g == np.arange(m)).all(): g = f[g]; k += 1
        return k
    small = [f for f in auts if 2 <= order(f) <= 3] or auts
    phi = small[rng.randrange(len(small))]
    MODES = ["id", "phi", "inv", "invphi", "phi2"]
    def word(vs):
        fs = [(v, rng.choice(MODES)) for v in vs]; rng.shuffle(fs)
        if rng.random() < 0.35: fs.insert(rng.randrange(len(fs) + 1), ("g", rng.randrange(1, m)))
        return fs
    spec = dict(group=gname, B=word(["x", "y"]), C=word(["x", "y"]), U=word(["x"]))
    def apply(fs, env):
        out = 0
        for v, mode in fs:
            if v == "g": val = mode
            else:
                val = env[v]
                if mode in ("phi", "invphi"): val = phi[val]
                if mode == "phi2": val = phi[phi[val]]
                if mode in ("inv", "invphi"): val = inv[val]
            out = mul[out, val]
        return out
    B = np.array([[apply(spec["B"], dict(x=a, y=b)) for b in range(m)] for a in range(m)])
    C = np.array([[apply(spec["C"], dict(x=a, y=b)) for b in range(m)] for a in range(m)])
    U = np.array([apply(spec["U"], dict(x=a)) for a in range(m)])
    spec["phi"] = phi.tolist()
    return spec, dict(B=B, C=C, U=U, m=m)


def degenerate(M):
    B, C, U, m = M["B"], M["C"], M["U"], M["m"]
    a = np.arange(m)
    for T in (B, C):
        if all((T[:, b] == T[:, 0]).all() for b in range(m)) or all((T[b, :] == T[0, :]).all() for b in range(m)): return True  # ignores an argument
        if (T == T.T).all(): return True    # commutative: too easy (simp's AC handles it)
    if (U == a).all() or len(set(U.tolist())) == 1: return True
    if (B == C).all() or (B == C.T).all(): return True
    return False


def enumerate_terms(M, maxsize, nvars=3):
    """All terms up to maxsize over x,y,z with their value tables over all assignments. -> list of (term, table bytes)."""
    m = M["m"]; vs = "xyz"[:nvars]
    grids = np.meshgrid(*[np.arange(m)] * nvars, indexing="ij")
    by_size = {1: [(v, grids[i].ravel()) for i, v in enumerate(vs)]}
    for s in range(2, maxsize + 1):
        cur = [(("U", t), M["U"][tab]) for t, tab in by_size[s - 1]]
        for ls in range(1, s - 1):
            rs = s - 1 - ls
            for lt, ltab in by_size[ls]:
                for rt, rtab in by_size[rs]:
                    cur.append((("B", lt, rt), M["B"][ltab, rtab])); cur.append((("C", lt, rt), M["C"][ltab, rtab]))
        by_size[s] = cur
    return [(t, tab) for s in sorted(by_size) for t, tab in by_size[s]]


def identities(M, maxsize):
    classes = {}
    for t, tab in enumerate_terms(M, maxsize):
        classes.setdefault(tab.tobytes(), []).append(t)
    return [c for c in classes.values() if len(c) > 1]


def linear(t):
    seen = []
    def walk(u):
        if isinstance(u, str): seen.append(u)
        else: [walk(a) for a in u[1:]]
    walk(t); return len(seen) == len(set(seen))


def select_axioms(M, rng, n=10, maxsize=7, maxpair=11):
    cands = set()
    for cls in identities(M, maxsize):
        cls = sorted(cls, key=lambda t: (size(t), repr(t)))[:40]
        for a, b in itertools.combinations(cls, 2):
            if variables(a) != variables(b) or len(variables(a)) < 2: continue
            if not (5 <= size(a) + size(b) <= maxpair): continue
            if not (linear(a) and linear(b)): continue
            l, r = (b, a) if size(a) < size(b) else (a, b)
            cands.add(canon_vars(l, r))
    cands = sorted(cands, key=repr); rng.shuffle(cands)
    def ops(t):
        return set() if isinstance(t, str) else {t[0]} | set().union(*[ops(a) for a in t[1:]])
    chosen = []; use = {"B": 0, "C": 0, "U": 0}
    # if the unary operation has a small period, state it first (otherwise its consequences flood the candidates)
    Ucur = M["U"][M["U"]]
    for k in range(2, 5):
        if (Ucur == np.arange(M["m"])).all():
            t = "x"
            for _ in range(k): t = ("U", t)
            chosen.append((t, "x")); use["U"] += 1; break
        Ucur = M["U"][Ucur]
    def score(c):
        o = ops(c[0]) | ops(c[1])
        return -sum(1.0 / (1 + use[k]) for k in o) - 0.3 * len(o) - 0.4 * len(variables(c[0])) + 0.25 * max(size(c[0]), size(c[1]))
    while len(chosen) < n and cands:
        cands.sort(key=score)
        for i, c in enumerate(cands[:200]):
            # skip if derivable from the chosen axioms (BFS on the pattern's variables as constants)
            pat = [(_p(l), _p(r)) for l, r in chosen]
            if pat:
                d, _ = Rewriter(pat).distance(c[0], c[1], 3, max(size(c[0]), size(c[1])) + 3, limit=20000)
                if d is not None: cands.pop(i); break
            chosen.append(c); cands.pop(i)
            for k in ops(c[0]) | ops(c[1]): use[k] += 1
            break
        else: break
    return chosen


def _p(t):
    return "?" + t if isinstance(t, str) else (t[0], *(_p(a) for a in t[1:]))


# ---------- fresh names ----------
SYL_C = "bdfghklmnprstvzj"; SYL_V = "aeiou"
def word(rng, k):
    return "".join(rng.choice(SYL_C) + rng.choice(SYL_V) + (rng.choice("lrnsk") if rng.random() < 0.3 else "") for _ in range(k))

BIN_SYMS = ["⊛", "⋄", "⊚", "⊝", "⋇", "⊡", "⨳", "⧖", "⩕", "⋒"]
UN_SYMS = ["♮", "♯", "↯", "⌁", "ᘏ"]


def lean_header(th):
    P = Printer(th["sym"]); n = th["name"]; o = th["opnames"]
    vs = lambda l, r: " ".join(sorted(v.lstrip("?") for v in variables(l) | variables(r)))
    lines = ["universe u", "", f"/-- Operations of the {n} structure. -/", f"class {n}Ops (α : Type u) where",
             f"  {o['B']} : α → α → α", f"  {o['C']} : α → α → α", f"  {o['U']} : α → α", "",
             f"infixl:65 \" {th['sym']['B']} \" => {n}Ops.{o['B']}",
             f"infixl:70 \" {th['sym']['C']} \" => {n}Ops.{o['C']}",
             f"prefix:max \"{th['sym']['U']}\" => {n}Ops.{o['U']}", "",
             f"/-- The axioms of a {n}. -/", f"class {n} (α : Type u) extends {n}Ops α where"]
    for name, (l, r) in zip(th["axnames"], th["axioms"]):
        lines.append(f"  {name} : ∀ {vs(l, r)} : α, {P(l)} = {P(r)}")
    lines += ["", f"namespace {n}", "", "variable {α : Type u} [" + n + " α]", ""]
    return "\n".join(lines)


def richness(ax, rng, n=40):
    """Mean size of the radius-6 rewrite ball (size cap +3) around random size-7 terms, ignoring rules whose pattern is a
    bare variable (those only pad terms). Larger = deeper theorems exist among small terms."""
    from terms import random_term
    R = Rewriter([(_p(l), _p(r)) for l, r in ax]); R.var_rules = []
    tot = 0
    for _ in range(n):
        t = random_term(rng, 7, list("xyz")); d, _ = R.ball(t, 6, 10, limit=3000); tot += len(d)
    return tot / n


P_ = Printer(dict(B="*", C="+", U="~"))
def make(seed, naxioms=10, tries=40, groups=None):
    rng = random.Random(seed)
    best = None; ok = 0
    for attempt in range(400):
        spec, M = random_model(rng, groups)
        if degenerate(M): continue
        ax = select_axioms(M, rng, naxioms)
        if len(ax) < naxioms: continue
        ops = lambda t: set() if isinstance(t, str) else {t[0]} | set().union(*[ops(a) for a in t[1:]])
        used = set().union(*[ops(l) | ops(r) for l, r in ax])
        if used != {"B", "C", "U"}: continue
        rich = richness(ax, random.Random(0))
        print(f"  candidate model {ok}: {spec['group']} richness {rich:.1f}", file=sys.stderr, flush=True)
        if os.environ.get("SHOW"): print("   ", spec, [(P_(l), P_(r)) for l, r in ax], file=sys.stderr)
        if best is None or rich > best[0]: best = (rich, spec, M, ax)
        ok += 1
        if ok >= tries: break
    if best is None: raise SystemExit("no model found")
    rich, spec, M, ax = best
    name = word(rng, 2).capitalize()
    opn = {}
    while len(set(opn.values())) < 3: opn = {k: word(rng, 2) for k in "BCU"}
    axn = []
    while len(axn) < len(ax):
        w = word(rng, 2)
        if w not in axn and w not in opn.values(): axn.append(w)
    bs = rng.sample(BIN_SYMS, 2)
    th = dict(seed=seed, name=name, opnames=opn, sym=dict(B=bs[0], C=bs[1], U=rng.choice(UN_SYMS)),
              axnames=axn, axioms=[[_p(l), _p(r)] for l, r in ax], model=dict(spec=spec, m=M["m"]), richness=rich)
    return th, M


def to_json(t):
    return t if isinstance(t, str) else [t[0]] + [to_json(a) for a in t[1:]]


def from_json(t):
    return t if isinstance(t, str) else tuple([t[0]] + [from_json(a) for a in t[1:]])


def load(path):
    th = json.load(open(path)); th["axioms"] = [(from_json(l), from_json(r)) for l, r in th["axioms"]]
    return th


if __name__ == "__main__":
    seed, out = int(sys.argv[1]), sys.argv[2]
    n = int(sys.argv[sys.argv.index("--naxioms") + 1]) if "--naxioms" in sys.argv else 10
    groups = sys.argv[sys.argv.index("--groups") + 1].split(",") if "--groups" in sys.argv else None   # e.g. S3,D4,A4 (non-abelian)
    th, M = make(seed, n, int(sys.argv[sys.argv.index("--tries") + 1]) if "--tries" in sys.argv else 40, groups)
    os.makedirs(out, exist_ok=True)
    js = dict(th); js["axioms"] = [[to_json(l), to_json(r)] for l, r in th["axioms"]]
    js["model"]["tables"] = dict(B=M["B"].tolist(), C=M["C"].tolist(), U=M["U"].tolist())
    json.dump(js, open(f"{out}/theory.json", "w"), indent=1, ensure_ascii=False)
    hdr = lean_header(th)
    open(f"{out}/Theory.lean", "w").write(hdr + f"\nend {th['name']}\n")
    print(hdr); print("model:", th["model"]["spec"])
