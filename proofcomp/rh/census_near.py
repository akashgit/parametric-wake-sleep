"""Census v2: near-duplicate theorem statements in the original RH proof.
L1 = statement with binder/hypothesis names canonicalized (alpha-equivalence, approximately);
L2 = L1 with numerals blanked (families of special cases).   python census_near.py SRC OUT.json"""
import collections, json, os, re, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); import census_orig as C
BINDER = re.compile(r"[({\[⦃]\s*((?:[^\s:(){}\[\]⦃⦄,]+\s+)*[^\s:(){}\[\]⦃⦄,]+)\s*:")
QUANT = re.compile(r"(?:∀|∃!|∃|fun|λ)\s+((?:[^\s,:()]+\s+)*[^\s,:()]+)\s*(?:,|:|=>|↦)")
NUM = re.compile(r"(?<![A-Za-z_0-9.'])\d+(?![A-Za-z_0-9])")
def canon(stmt):
    names = []
    for m in BINDER.finditer(stmt): names += m.group(1).split()
    for m in QUANT.finditer(stmt): names += m.group(1).replace("(", " ").replace(")", " ").split()
    seen = {}
    for n in names:
        if n not in seen and re.fullmatch(r"[^\W\d][\w'₀-₉]*", n): seen[n] = f"v{len(seen)}"
    if not seen: return C.norm(stmt)
    pat = re.compile(r"(?<![\w.'])(" + "|".join(map(re.escape, sorted(seen, key=len, reverse=True))) + r")(?![\w'])")
    return C.norm(pat.sub(lambda m: seen[m.group(1)], stmt))
def work(path):
    _, _, decls = C.parse(path); out = []
    lines = open(path, encoding="utf-8", errors="replace").read()
    for d in decls:
        if d["kind"] not in ("theorem", "lemma") or not d["sh"]: continue
        out.append((d["lib"], d["name"], d["size"], d["sh"]))
    return path, out
def work2(path):
    text = open(path, encoding="utf-8", errors="replace").read().split("\n")
    starts = [i for i, l in enumerate(text) if C.DECL.match(l)]
    res = []
    for k, i in enumerate(starts):
        m = C.DECL.match(text[i]); 
        if m.group(1) not in ("theorem", "lemma"): continue
        j = starts[k + 1] if k + 1 < len(starts) else len(text); block = "\n".join(text[i:j])
        rest = block[block.index(m.group(2)):] if m.group(2) else ""; name = (rest.split() or [""])[0]
        stmt, _ = C.split_stmt(rest[len(name):])
        if not C.nows(stmt): continue
        l1 = canon(stmt); l2 = NUM.sub("#", l1)
        res.append((path.split("/src/")[1].split("/")[0], name, C.nows(block), C.h(C.norm(stmt)), C.h(l1), C.h(l2)))
    return res
if __name__ == "__main__":
    src, outp = sys.argv[1:3]
    files = [os.path.join(d, f) for d, _, fs in os.walk(src) for f in fs if f.endswith(".lean")]
    rows = []
    with Pool(96) as p:
        for r in p.imap_unordered(work2, files, chunksize=200): rows += r
    total = 761732353  # all non-whitespace chars incl. headers, from census v1
    res = {"theorems": len(rows)}
    for lvl, idx in (("L0_exact", 3), ("L1_alpha", 4), ("L2_alpha_numerals", 5)):
        g = collections.defaultdict(list)
        for r in rows: g[r[idx]].append(r)
        reps = [v for v in g.values() if len(v) > 1]
        extra = sum(sum(x[2] for x in v[1:]) for v in reps)
        res[lvl] = dict(groups=len(reps), extra_copies=sum(len(v) - 1 for v in reps), extra_chars=extra,
                        extra_share=round(extra / total, 4), biggest=[[x[1] for x in v[:5]] + [len(v)] for v in sorted(reps, key=lambda v: -len(v))[:12]])
    json.dump(res, open(outp, "w"), indent=1); print(json.dumps(res, indent=1, ensure_ascii=False)[:5000])
