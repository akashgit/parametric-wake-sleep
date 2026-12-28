"""Generate provable equational theorems of an alien theory by random forward derivations (rewrite chains).

Each theorem comes with its derivation (axiom, direction, position, instantiation per step) and a depth:
  * exact shortest-derivation length (bidirectional BFS within a size cap) when it is <= 2*RADIUS;
  * otherwise the walk length, with lower bound 2*RADIUS+1 recorded (`depth_exact=False`).
Reference proofs are rendered as `rw [...]` sequences when a simulation of Lean's `rw` (rewrite every occurrence of the
instantiated pattern, top-down, on both sides of the goal) says it works, else as `calc` chains whose steps are
`by rw [...]` or explicit `congrArg` terms.

    python gen_theorems.py THEORY_DIR --per-depth 400 --depths 2,4,6,8,12,16 [--procs 64] [--radius 3] [--seed 0]
writes THEORY_DIR/theorems.jsonl
"""
import json, multiprocessing as mp, os, random, sys, time
import numpy as np
from terms import Printer, Rewriter, at, canon_vars, match, occurs, positions, random_term, replace, replace_all, size, subst, variables
import theory as TH


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


G = {}


def init(theory_dir, radius):
    th = TH.load(f"{theory_dir}/theory.json")
    G["th"] = th; G["rw"] = Rewriter(th["axioms"]); G["P"] = Printer(th["sym"]); G["radius"] = radius
    G["padding"] = {(k, d): isinstance(th["axioms"][k][0 if d > 0 else 1], str) for k in range(len(th["axioms"])) for d in (1, -1)}
    tabs = th["model"]["tables"]; G["M"] = {k: np.array(v) for k, v in tabs.items()}; G["m"] = th["model"]["m"]


def evaluate(t, env):
    if isinstance(t, str): return env[t]
    if t[0] == "U": return G["M"]["U"][evaluate(t[1], env)]
    return G["M"][t[0]][evaluate(t[1], env), evaluate(t[2], env)]


def holds_in_model(l, r, rng, trials=200):
    vs = sorted(variables(l) | variables(r))
    for _ in range(trials):
        env = {v: rng.randrange(G["m"]) for v in vs}
        if evaluate(l, env) != evaluate(r, env): return False
    return True


def walk(rng, depth):
    R = G["rw"]
    nv = rng.choice([2, 3, 3, 4]); vs = list("xyzw"[:nv])
    s0 = rng.randint(5, 9)
    for _ in range(50):
        t0 = random_term(rng, s0, vs)
        if variables(t0) == set(vs) and "('U', ('U'," not in repr(t0): break
    else: return None
    cap = min(s0 + 5, 15)
    path = [t0]; steps = []; near = set()
    for i in range(depth):
        cur = path[-1]
        # no padding steps (x -> ⌁⌁x via a bare-variable pattern): they make trivial theorems
        cands = [(v, st) for v, st in R.steps(cur, cap) if v not in near and v not in path and not G["padding"][(st[0], st[1])]]
        if not cands: return None
        # mild preference for steps that keep the term small (keeps statements readable)
        w = [1.0 / (1 + max(0, size(v) - s0)) for v, _ in cands]
        v, st = rng.choices(cands, weights=w)[0]
        if len(path) >= 1: near.update(u for u, _ in R.steps(path[-1], cap))
        near.add(cur)
        path.append(v); steps.append(st)
    return path, steps, cap


# ---------- Lean rendering ----------
def lean_args(s, pat_vars):
    P = G["P"]
    out = []
    for v in pat_vars:
        t = s[v]; txt = P(t, top=False) if not isinstance(t, str) else t
        out.append(txt)
    return out


def axiom_vars(k):
    l, r = G["th"]["axioms"][k]
    order = []
    def go(t):
        if isinstance(t, str):
            if t not in order: order.append(t)
        else: [go(a) for a in t[1:]]
    go(l); go(r)
    # the Lean binder order is sorted (x y z w), see theory.lean_header
    return sorted(order, key=lambda v: "xyzw".index(v.lstrip("?")))


def rule_text(k, d, s, explicit=True):
    name = G["th"]["axnames"][k]
    if explicit: name = " ".join([name] + lean_args(s, axiom_vars(k)))
    return ("← " if d < 0 else "") + name


def instance(k, d, s):
    l, r = G["th"]["axioms"][k]
    a, b = (l, r) if d > 0 else (r, l)
    return subst(a, s), subst(b, s), a


def first_match(pattern, goal_terms):
    for t in goal_terms:
        for _, sub in positions(t):
            s = match(pattern, sub, {})
            if s is not None: return s
    return None


def sim_rw(goal, k, d, s):
    """Simulate `rw [rule]` with explicit args on goal (L, R). -> new goal or None if the instance does not occur."""
    a, b, _ = instance(k, d, s)
    L, R = goal
    if not (occurs(a, L) or occurs(a, R)): return None
    return replace_all(L, a, b), replace_all(R, a, b)


def implicit_ok(goal, k, d, s):
    """Would `rw [rule]` without args pick this instance? (Lean: first match in pre-order, lhs before rhs.)"""
    _, _, pat = instance(k, d, s)
    if isinstance(pat, str): return False
    s2 = first_match(pat, goal)
    if s2 is None: return False
    a1, _, _ = instance(k, d, s); a2, _, _ = instance(k, d, {**s, **s2})
    return a1 == a2 and all(s2.get(v, s.get(v)) == s.get(v) for v in s)


def render_rwseq(path, steps):
    goal = (path[0], path[-1]); rules = []
    for (k, d, p, s) in steps:
        new = sim_rw(goal, k, d, s)
        if new is None: return None
        rules.append(rule_text(k, d, s, explicit=not implicit_ok(goal, k, d, s)))
        goal = new
        if goal[0] == goal[1] and len(rules) < len(steps): return None   # Lean would close early, later rules then fail
    if goal[0] != goal[1]: return None
    return "by\n  rw [" + ", ".join(rules) + "]"


def step_proof(prev, nxt, k, d, p, s):
    goal = (prev, nxt)
    new = sim_rw(goal, k, d, s)
    if new is not None and new[0] == new[1]:
        return "by rw [" + rule_text(k, d, s, explicit=not implicit_ok(goal, k, d, s)) + "]"
    # reverse orientation of the same equation (rewrite the target side back)
    new = sim_rw(goal, k, -d, s)
    if new is not None and new[0] == new[1]:
        return "by rw [" + rule_text(k, -d, s, explicit=not implicit_ok(goal, k, -d, s)) + "]"
    P = G["P"]; name = G["th"]["axnames"][k]
    ax = "(" + " ".join([name] + lean_args(s, axiom_vars(k))) + ")"
    ctx = replace(prev, p, "_h")
    if p: base = f"congrArg (fun (_h : α) => {P(ctx)}) {ax}"
    else: base = ax
    return base if d > 0 else f"({base}).symm"


def render_calc(path, steps):
    P = G["P"]
    lines = [f"by\n  calc {P(path[0])} = {P(path[1])} := {step_proof(path[0], path[1], *steps[0])}"]
    for i in range(1, len(steps)):
        lines.append(f"    _ = {P(path[i + 1])} := {step_proof(path[i], path[i + 1], *steps[i])}")
    return "\n".join(lines)


def make_one(args):
    seed, depth = args
    rng = random.Random(seed)
    w = walk(rng, depth)
    if w is None: return None
    path, steps, cap = w
    l, r = path[0], path[-1]
    if not holds_in_model(l, r, rng): return dict(bug="model mismatch", l=repr(l), r=repr(r))
    R = G["rw"]; rad = G["radius"]
    capbfs = max(size(t) for t in path) + 1
    dist, complete = R.distance(l, r, rad, capbfs, limit=300000)
    if dist is not None and dist < 2: return None
    exact = dist is not None
    if exact and dist != depth: return None   # the walk has a shortcut: keep only walks whose length is the true distance
    vs = sorted(variables(l), key=lambda v: "xyzw".index(v))
    P = G["P"]
    stmt_body = f"{P(l)} = {P(r)}"
    rec = dict(depth=depth, depth_exact=exact, lb=(depth if exact else 2 * rad + 1), bfs_complete=complete,
               vars=vs, lhs=TH.to_json(l), rhs=TH.to_json(r), stmt_body=stmt_body, size=size(l) + size(r),
               steps=[[k, d, list(p), {v.lstrip("?"): TH.to_json(t) for v, t in s.items()}] for k, d, p, s in steps],
               path=[P(t) for t in path], proof_rw=render_rwseq(path, steps), proof_calc=render_calc(path, steps),
               key=json.dumps(sorted([repr(canon_vars(l, r)), repr(canon_vars(r, l))])))
    return rec


def main():
    tdir = sys.argv[1]
    per, depths = arg("--per-depth", 400), [int(x) for x in arg("--depths", "2,4,6,8,12,16").split(",")]
    procs, radius, seed = arg("--procs", 64), arg("--radius", 4), arg("--seed", 0)
    out = f"{tdir}/theorems.jsonl"
    have = {}
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l); have.setdefault(r["depth"], set()).add(r["key"])
    keys = set().union(*have.values()) if have else set()
    t0 = time.time()
    with mp.Pool(procs, initializer=init, initargs=(tdir, radius)) as pool, open(out, "a") as f:
        for depth in depths:
            n = len(have.get(depth, ())); batch = 0
            while n < per and batch < 60:
                jobs = [(seed * 10**9 + depth * 10**7 + batch * 10**5 + i, depth) for i in range(procs * 8)]
                batch += 1
                for rec in pool.imap_unordered(make_one, jobs, chunksize=2):
                    if rec is None: continue
                    if "bug" in rec: print("BUG", rec, flush=True); continue
                    if rec["key"] in keys or n >= per: continue
                    keys.add(rec["key"]); n += 1
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
                print(f"depth {depth}: {n}/{per} after batch {batch} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
