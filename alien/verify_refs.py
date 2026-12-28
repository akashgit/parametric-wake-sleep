"""Verify the generator's reference proofs in Lean (many theorems per file), and probe how strong automation is.

    python verify_refs.py THEORY_DIR            # checks proof_rw and proof_calc of every theorem -> refs_ok.json
    python verify_refs.py THEORY_DIR --probe 20 # also tries simp [axioms] / simp only [axioms] / grind [axioms] on 20 per depth
"""
import collections, json, sys
from common import Theory, remote_lean, ERR


def batch_verify(theory, pairs, per_file=40):
    """pairs: list of (theorem, body). -> list of bool (compiled without error)."""
    srcs, metas = [], []
    for k in range(0, len(pairs), per_file):
        chunk = pairs[k:k + per_file]; src = theory.header; line = src.count("\n") + 1; ranges = []
        for i, (t, body) in enumerate(chunk):
            blk = theory.stmt(t, f"{t['name']}_v{k + i}") + " :=" + body.rstrip() + "\n\n"
            ranges.append((k + i, line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        srcs.append(src + theory.footer); metas.append(ranges)
    ok = [False] * len(pairs)
    for ranges, (rc, out) in zip(metas, remote_lean(srcs, timeout=300)):
        if out.startswith("INFRA") or "error: timeout" in out[:40]: continue
        errl = [int(m.group(1)) for m in ERR.finditer(out)]
        for i, a, b in ranges: ok[i] = not any(a <= l <= b for l in errl)
    return ok


def main():
    th = Theory(sys.argv[1]); T = th.theorems()
    pairs = [(t, t["proof_rw"]) for t in T if t["proof_rw"]] + [(t, t["proof_calc"]) for t in T]
    ok = batch_verify(th, pairs)
    res = collections.defaultdict(lambda: dict(rw=None, calc=None))
    for (t, body), o in zip(pairs, ok): res[t["name"]]["rw" if body == t["proof_rw"] else "calc"] = o
    json.dump(res, open(f"{th.dir}/refs_ok.json", "w"))
    by = collections.defaultdict(lambda: [0, 0, 0, 0])
    for t in T:
        r = res[t["name"]]; s = by[t["depth"]]
        s[0] += 1; s[1] += bool(r["rw"]); s[2] += bool(r["calc"]); s[3] += bool(r["rw"] or r["calc"])
    for d in sorted(by): print(f"depth {d}: n={by[d][0]} rw_ok={by[d][1]} calc_ok={by[d][2]} any_ok={by[d][3]}", flush=True)
    if "--probe" in sys.argv:
        k = int(sys.argv[sys.argv.index("--probe") + 1]); names = ", ".join(th.th["axnames"])
        sample = [t for d in sorted(by) for t in [u for u in T if u["depth"] == d][:k]]
        for tac in [f"by simp [{names}]", f"by simp only [{names}]", f"by grind [{names}]", f"by simp_all [{names}]"]:
            ok = batch_verify(th, [(t, " " + tac) for t in sample], per_file=10)
            c = collections.Counter(t["depth"] for t, o in zip(sample, ok) if o)
            print(f"{tac.split('[')[0]:16s}: " + " ".join(f"d{d}:{c[d]}/{k}" for d in sorted(by)), flush=True)


if __name__ == "__main__":
    main()
