"""Recognition data for parametric memory (H4): goal statement -> codebase lemmas used by its proof.

For every theorem in a set of Lean files: the statement (with its namespace) and the set of RH-codebase (grh) theorem names that occur in
its proof. Names are matched against the full grh declaration table (full names and namespace-suffixes), so Mathlib lemmas are excluded.

    python recog_data.py index OUT_INDEX.json                        # all grh theorems: full name -> statement (+ file)
    python recog_data.py pairs INDEX.json SRC_ROOT OUT.jsonl [--files a.lean,b.lean] [--exclude-prefix New/Spanning/Bessel]
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subtree as S
from flatten import blocks, split_decl, strip_comments

IDENT = re.compile(r"[A-Za-z_\u0370-\u03ff\u1d00-\u1dbf][\w.'\u2080-\u209c\u0370-\u03ff\u1d00-\u1dbf!?]*")


def ns_walk(text):
    """yield (namespace path, block) with namespaces tracked."""
    ns = []
    for b in blocks(text):
        s = strip_comments(b).strip()
        for line in s.split("\n"):
            m = re.match(r"namespace\s+(\S+)", line)
            if m: ns += m.group(1).split(".")
            m = re.match(r"end\s+(\S+)", line)
            if m:
                k = len(m.group(1).split("."))
                if ns[-k:] == m.group(1).split("."): ns = ns[:-k]
        yield list(ns), b


def decls(text):
    out = []
    for ns, b in ns_walk(text):
        sd = split_decl(b)
        if not sd: continue
        name = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0]).group(1)
        full = name[len("_root_."):] if name.startswith("_root_.") else ".".join(ns + [name])
        out.append(dict(full=full, short=name, stmt=" ".join(strip_comments(sd[0] + sd[1]).split()), proof=strip_comments(sd[2])))
    return out


def index(outp):
    idx = {}
    for m, rel in S.mods().items():
        for d in decls(open(f"{S.GRH}/src/{rel}").read()): idx[d["full"]] = dict(stmt=d["stmt"], file=rel)
    json.dump(idx, open(outp, "w")); print(len(idx), "grh theorems")


def used(proof, idx, suffix):
    out = set()
    for t in set(IDENT.findall(proof)):
        t = t.rstrip(".")
        if len(t) < 4: continue
        if t in idx: out.add(t); continue
        if "." not in t and "_" not in t: continue   # one-word suffixes collide with tactics / fields (exact, card, ...)
        for f in suffix.get(t, ())[:1]: out.add(f)
    return out


def pairs(idxp, root, outp):
    idx = json.load(open(idxp)); suffix = {}
    for f in idx:
        parts = f.split(".")
        for k in range(1, len(parts)): suffix.setdefault(".".join(parts[-k:]), []).append(f)
    suffix = {k: v for k, v in suffix.items() if len(v) == 1}   # unambiguous suffixes only
    files = sys.argv[sys.argv.index("--files") + 1].split(",") if "--files" in sys.argv else None
    exc = sys.argv[sys.argv.index("--exclude-prefix") + 1] if "--exclude-prefix" in sys.argv else None
    n = 0
    with open(outp, "w") as fo:
        for r, _, fs in os.walk(root):
            for fn in fs:
                if not fn.endswith(".lean"): continue
                rel = os.path.relpath(os.path.join(r, fn), root)
                if files and fn not in files: continue
                if exc and rel.startswith(exc): continue
                for d in decls(open(os.path.join(r, fn)).read()):
                    u = sorted(x for x in used(d["proof"], idx, suffix) if x != d["full"])
                    if not u: continue
                    fo.write(json.dumps(dict(file=rel, name=d["full"], stmt=d["stmt"], used=u)) + "\n"); n += 1
    print(n, "pairs with >=1 codebase lemma")


if __name__ == "__main__":
    if sys.argv[1] == "index": index(sys.argv[2])
    else: pairs(sys.argv[2], sys.argv[3], sys.argv[4])
