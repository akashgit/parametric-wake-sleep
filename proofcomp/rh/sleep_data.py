"""Build (prompt -> proof) SFT pairs for sleeping a Lean prover on the RH codebase.

    python sleep_data.py repo OUT.jsonl --exclude New.Spanning.Bessel [--ctx 8000]   # all grh theorems outside the held-out subtree
    python sleep_data.py dir SRC_DIR OUT.jsonl [--ctx 8000]                           # theorems of the files under SRC_DIR (e.g. Opus's compressed files)

Prompt = probe.PROMPT over (file prefix with earlier proofs elided, last CTX chars) + statement := by sorry.
Answer = a lean4 block with just the proved theorem (the slept prover learns to answer directly, no plan).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subtree as S
from flatten import blocks, split_decl
from probe import PROMPT, elide


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def pairs_of(text, ctx, src=""):
    B = blocks(text); out = []
    for i, b in enumerate(B):
        sd = split_decl(b)
        if not sd or S.BANNED.search(S.strip_comments(sd[2])): continue
        stmt = sd[0] + sd[1].rstrip()
        code = elide(B[:i]) + "\n\n" + stmt + " := by\n  sorry"
        out.append(dict(src=src, prompt=PROMPT.format(code=code[-ctx:]), answer=f"```lean4\n{stmt} :={sd[2].rstrip()}\n```",
                        size=S.size(sd[2])))
    return out


def main():
    mode = sys.argv[1]; ctx = arg("--ctx", 8000); out = []
    if mode == "repo":
        outp = sys.argv[2]; ex = arg("--exclude", "New.Spanning.Bessel")
        for m, rel in sorted(S.mods().items()):
            if m == ex or m.startswith(ex + "."): continue
            out += pairs_of(open(f"{S.GRH}/src/{rel}").read(), ctx, m)
    else:
        src, outp = sys.argv[2], sys.argv[3]
        for r, _, fs in os.walk(src):
            for f in fs:
                if f.endswith(".lean"): out += pairs_of(open(os.path.join(r, f)).read(), ctx, os.path.relpath(os.path.join(r, f), src))
    with open(outp, "w") as fo:
        for p in out: fo.write(json.dumps(p) + "\n")
    print(len(out), "pairs;", sum(len(p["prompt"]) + len(p["answer"]) for p in out) // 1_000_000, "M chars")


if __name__ == "__main__":
    main()
