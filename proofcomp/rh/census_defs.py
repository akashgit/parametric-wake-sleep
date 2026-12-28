"""Census v3: duplicate definitions (same body up to binder renaming, own name removed), and how many theorems mention a duplicate def."""
import collections, json, os, re, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); import census_orig as C, census_near as N
def work(path):
    text = open(path, encoding="utf-8", errors="replace").read().split("\n")
    starts = [i for i, l in enumerate(text) if C.DECL.match(l)]; out = []
    for k, i in enumerate(starts):
        m = C.DECL.match(text[i]); j = starts[k + 1] if k + 1 < len(starts) else len(text)
        block = "\n".join(text[i:j]); rest = block[block.index(m.group(2)):] if m.group(2) else ""; name = (rest.split() or [""])[0]
        body = rest[len(name):]
        ids = set(x.split(".")[-1] for x in C.IDENT.findall(body))
        out.append((m.group(1), name.split(".")[-1], C.nows(block), C.h(N.canon(body)) if m.group(1) in ("def", "abbrev") and C.nows(body) >= 20 else None, ids))
    return out
if __name__ == "__main__":
    src, outp = sys.argv[1:3]
    files = [os.path.join(d, f) for d, _, fs in os.walk(src) for f in fs if f.endswith(".lean")]
    rows = []
    with Pool(96) as p:
        for r in p.imap_unordered(work, files, chunksize=200): rows += r
    g = collections.defaultdict(list)
    for r in rows:
        if r[3]: g[r[3]].append(r)
    reps = [v for v in g.values() if len(v) > 1]
    dupnames = set(x[1] for v in reps for x in v[1:])   # every copy after the first
    thm = [r for r in rows if r[0] in ("theorem", "lemma")]
    touch = [r for r in thm if r[4] & dupnames]
    res = dict(defs=sum(1 for r in rows if r[0] in ("def", "abbrev")), dup_def_groups=len(reps), dup_def_copies=sum(len(v) - 1 for v in reps),
               dup_def_chars=sum(sum(x[2] for x in v[1:]) for v in reps),
               theorems_mentioning_a_duplicate_def=len(touch), their_chars=sum(r[2] for r in touch),
               share_of_all_chars=round(sum(r[2] for r in touch) / 761732353, 4),
               biggest=[[x[1] for x in v[:6]] + [len(v)] for v in sorted(reps, key=lambda v: -len(v))[:15]])
    json.dump(res, open(outp, "w"), indent=1); print(json.dumps(res, indent=1, ensure_ascii=False))
