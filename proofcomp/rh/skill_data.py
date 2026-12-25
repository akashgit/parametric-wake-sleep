"""SKILLS MEMORY data (leap after H5): the only memory that helped compression is Opus's library.md, i.e. a memory of
*transformations* (patterns that passed or failed), not of facts. This script turns every finished Opus compression run
into (long proof -> Opus's shorter proof) pairs. The prover can then be slept on them with Opus's recipe (csleep_train.py)
and asked, in dream.py --mode shorten, to apply the same skills to held-out files.

    python skill_data.py OUT_DIR [--holdout SobolevBound.lean,OpenCellBound.lean,OpenCellPairing.lean,Orthonormality.lean]

Writes OUT_DIR/wake.jsonl ({user, alts[], file, name, size_orig, run}) in csleep_train.py's format, and OUT_DIR/stats.json.
Pairs are kept only when the declaration keeps its statement (modulo whitespace), Opus's proof is shorter than 0.9x, and
the run's final state passed the subtree check (every final_src used here did).
The prompt context is the compressed file's own prefix, so names of helpers Opus introduced resolve.
"""
import glob, io, json, os, re, sys, tarfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe as P, subtree as S
from flatten import blocks, split_decl

RUNS = os.path.expanduser("~/frontier-math/wake-sleep/runs/proofcomp_rh")
TASKS = os.path.expanduser("~/frontier-math/proofcomp/rh/tasks")
SHORTEN = """Here is Lean 4 code. Earlier declarations are stated with `sorry`; they are available. The proof of the last declaration is correct but long.
Rewrite that proof to be as short as possible (fewest non-whitespace characters), keeping its statement exactly.

```lean4
{code}
```

Output the complete Lean 4 code (the whole block above, with the last proof shortened)."""


def shorten_prompt(prefix_blocks, stmt, proof, ctx=6000):
    return SHORTEN.format(code=(P.elide(prefix_blocks)[-ctx:] + "\n\n" + stmt + " :=" + proof.rstrip()).lstrip())


def decls(text):
    B = blocks(text); out = {}
    for i, b in enumerate(B):
        sd = split_decl(b)
        if not sd: continue
        m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
        if m: out[m.group(1)] = (i, sd[0] + sd[1].rstrip(), sd[2])
    return B, out


def norm(s):
    return re.sub(r"\s+", " ", S.strip_comments(s)).strip()


def pairs(task, rel, new, run, seen):
    """(long proof -> Opus's shorter proof) records for one compressed file vs its original."""
    _, D0 = decls(open(f"{TASKS}/{task}/orig/{rel}").read()); B1, D1 = decls(new); out = []
    for name, (i, stmt1, p1) in D1.items():
        if name not in D0: continue
        _, stmt0, p0 = D0[name]; s0, s1 = S.size(p0), S.size(p1)
        if norm(stmt0) != norm(stmt1) or s0 < 40 or s1 > 0.9 * s0 or S.BANNED.search(S.strip_comments(p1)): continue
        key = (rel, name, norm(p1))
        if key in seen: continue
        seen.add(key)
        out.append(dict(user=shorten_prompt(B1[:i], stmt1, p0), alts=[f"```lean4\n{stmt1} :={p1.rstrip()}\n```"],
                        file=rel, name=name, size_orig=s0, size_new=s1, run=run))
    return out


def collect(hold, tasks=None, runs_glob="*"):
    seen, recs, st = set(), [], {}
    for tgz in sorted(glob.glob(f"{RUNS}/{runs_glob}/*/final_src.tar.gz")):
        run, task = tgz.split("/")[-3:-1]
        if not os.path.isdir(f"{TASKS}/{task}/orig") or (tasks and task not in tasks): continue
        tf = tarfile.open(tgz); n = 0
        for m in tf.getmembers():
            if not m.name.endswith(".lean"): continue
            rel = m.name.lstrip("./"); fn = rel.split("/")[-1]
            if fn in hold or not os.path.exists(f"{TASKS}/{task}/orig/{rel}"): continue
            r = pairs(task, rel, tf.extractfile(m).read().decode(), run, seen); recs += r; n += len(r)
        st[f"{run}/{task}"] = n
    return recs, st, seen


def write(out, recs, st):
    os.makedirs(out, exist_ok=True)
    with open(f"{out}/wake.jsonl", "w") as fo:
        for r in recs: fo.write(json.dumps(r) + "\n")
    st["total"] = len(recs); st["chars_saved_mean"] = sum(r["size_orig"] - r["size_new"] for r in recs) / max(1, len(recs))
    st["ratio_mean"] = sum(r["size_new"] / r["size_orig"] for r in recs) / max(1, len(recs))
    json.dump(st, open(f"{out}/stats.json", "w"), indent=1); print(json.dumps(st, indent=1))


def main():
    out = sys.argv[1]
    hold = set((P.arg("--holdout", "SobolevBound.lean,OpenCellBound.lean,OpenCellPairing.lean,Orthonormality.lean")).split(","))
    tasks = set(P.arg("--tasks", "").split(",")) - {""}
    recs, st, _ = collect(hold, tasks or None); write(out, recs, st)


if __name__ == "__main__":
    main()
