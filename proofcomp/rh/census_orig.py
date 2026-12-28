"""First-pass redundancy census of the original 17M-line RH proof (syntactic, no build).

For every theorem/lemma: its statement (text between the name and the top-level ':='), its proof,
and the identifiers it mentions. Reports, overall and per library:
  - size (non-whitespace chars) in statements vs proofs vs other declarations;
  - repeated statements: the same statement (whitespace-normalized, own name removed) proved more than once;
  - repeated proofs: identical proof text in different theorems;
  - references: how many other declarations mention each theorem's short name (0 = apparently unused,
    1 = single-use). Short-name matching over-counts uses, so 'unused' is a lower bound.

    python census_orig.py SRC_DIR OUT.json [--procs 64]
"""
import collections, hashlib, json, os, re, sys
from multiprocessing import Pool

DECL = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable|nonrec|partial|unsafe)\s+)*"
                  r"(theorem|lemma|def|abbrev|instance|structure|inductive|class|example|opaque)\b(.*)$")
IDENT = re.compile(r"[A-Za-z_\u0370-\u03ff][A-Za-z0-9_'.\u0370-\u03ff\u2080-\u209c!?]*")
nows = lambda s: len(re.sub(r"\s+", "", s))
norm = lambda s: re.sub(r"\s+", " ", s).strip()
h = lambda s: hashlib.blake2b(s.encode(), digest_size=10).hexdigest()

def split_stmt(body):
    """Split 'NAME binders : type := proof' at the first ':=' outside brackets."""
    depth = 0
    for i, c in enumerate(body):
        if c in "([{⟨": depth += 1
        elif c in ")]}⟩": depth -= 1
        elif c == ":" and depth == 0 and body[i:i + 2] == ":=": return body[:i], body[i + 2:]
        elif c == "|" and depth == 0 and body[i - 1:i] == "\n": return body[:i], body[i:]
    return body, ""

def parse(path):
    lib = path.split("/src/")[1].split("/")[0]
    lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
    starts = [(i, m) for i, l in enumerate(lines) if (m := DECL.match(l))]
    out = []; head = nows("\n".join(lines[:starts[0][0]])) if starts else nows("\n".join(lines))
    for k, (i, m) in enumerate(starts):
        j = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        text = "\n".join(lines[i:j]); kind = m.group(1); rest = text[text.index(m.group(2)):] if m.group(2) else ""
        name = (rest.split() or [""])[0]
        stmt, proof = split_stmt(rest[len(name):]) if kind in ("theorem", "lemma") else ("", rest)
        ids = set(x.split(".")[-1] for x in IDENT.findall(stmt + " " + proof))
        out.append(dict(lib=lib, kind=kind, name=name, short=name.split(".")[-1], size=nows(text),
                        ssize=nows(stmt), psize=nows(proof), sh=h(norm(stmt)) if stmt else None,
                        ph=h(norm(proof)) if nows(proof) >= 40 else None, ids=ids))
    return path, head, out

def main():
    src, outp = sys.argv[1], sys.argv[2]; procs = int(sys.argv[sys.argv.index("--procs") + 1]) if "--procs" in sys.argv else 64
    files = [os.path.join(d, f) for d, _, fs in os.walk(src) for f in fs if f.endswith(".lean")]
    decls, headers = [], 0
    with Pool(procs) as p:
        for _, hd, out in p.imap_unordered(parse, files, chunksize=200): decls += out; headers += hd
    thm = [d for d in decls if d["kind"] in ("theorem", "lemma")]
    uses = collections.Counter()
    for d in decls:
        for x in d["ids"]:
            if x != d["short"]: uses[x] += 1
    by_s = collections.defaultdict(list); by_p = collections.defaultdict(list)
    for d in thm:
        if d["sh"]: by_s[d["sh"]].append(d)
        if d["ph"]: by_p[d["ph"]].append(d)
    rep_s = [g for g in by_s.values() if len(g) > 1]; rep_p = [g for g in by_p.values() if len(g) > 1]
    def summary(sel):
        T = [d for d in sel if d["kind"] in ("theorem", "lemma")]
        tot = sum(d["size"] for d in sel); ts = sum(d["size"] for d in T)
        u0 = [d for d in T if uses[d["short"]] == 0]; u1 = [d for d in T if uses[d["short"]] == 1]
        return dict(decls=len(sel), theorems=len(T), chars=tot, theorem_chars=ts,
                    statement_chars=sum(d["ssize"] for d in T), proof_chars=sum(d["psize"] for d in T),
                    unused_theorems=len(u0), unused_chars=sum(d["size"] for d in u0),
                    single_use_theorems=len(u1), single_use_chars=sum(d["size"] for d in u1),
                    kinds=dict(collections.Counter(d["kind"] for d in sel)))
    res = dict(files=len(files), header_chars=headers, all=summary(decls))
    res["repeated_statements"] = dict(groups=len(rep_s), extra_copies=sum(len(g) - 1 for g in rep_s),
                                      extra_chars=sum(sum(x["size"] for x in g[1:]) for g in rep_s),
                                      top=[dict(n=len(g), names=[x["name"] for x in g[:4]], size=g[0]["size"]) for g in
                                           sorted(rep_s, key=lambda g: -(len(g) - 1) * g[0]["size"])[:25]])
    res["repeated_proofs"] = dict(groups=len(rep_p), extra_copies=sum(len(g) - 1 for g in rep_p),
                                  extra_chars=sum(sum(x["psize"] for x in g[1:]) for g in rep_p),
                                  top=[dict(n=len(g), names=[x["name"] for x in g[:4]], psize=g[0]["psize"]) for g in
                                       sorted(rep_p, key=lambda g: -(len(g) - 1) * g[0]["psize"])[:25]])
    libs = sorted(set(d["lib"] for d in decls))
    res["by_lib"] = {l: summary([d for d in decls if d["lib"] == l]) for l in libs}
    sizes = sorted(d["size"] for d in thm); q = lambda f: sizes[int(f * (len(sizes) - 1))]
    res["theorem_size_quantiles"] = {str(f): q(f) for f in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999)}
    json.dump(res, open(outp, "w"), indent=1); print(json.dumps({k: v for k, v in res.items() if k != "by_lib"}, indent=1)[:6000])

if __name__ == "__main__": main()
