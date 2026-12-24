"""Inline-then-compress benchmark builder (Step 0 of sleep-phase proof compression).

Given a Lean/Mathlib file, produce a *flattened* version:
  * TARGET declarations (kept, same statements): every theorem/lemma that carries an attribute, or that no later
    declaration in the file cites, plus every non-theorem item (defs, instances, variables, sections ...).
  * HELPER lemmas (plain theorems cited later in the file) are DELETED. At each declaration that cites a helper,
    the helper's (recursively flattened) proof is inlined as an anonymous local
        have hK : ∀ <binders>, <conclusion> := <proof>
    and the citations are renamed to hK.
The flattened file must compile; helpers whose inlining breaks compilation are restored (kept as declarations).

The compression task is the inverse: given the flattened file, produce a compiling file with the same TARGET
statements and as little proof text as possible (new auxiliary lemmas allowed, counted in full).

usage: python flatten.py SRC.lean OUT_DIR      (writes OUT_DIR/{orig,flat}.lean and meta.json)
"""
import json, os, re, subprocess, sys

MATHLIB = os.path.expanduser("~/frontier-math/proofcomp/mathlib4")
LEAN = os.path.expanduser("~/.elan/bin/lake")
HDR = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|nonrec|noncomputable)\s+)*(theorem|lemma)\s+([^\s(:{\[⦃]+)")
ATTR = re.compile(r"^@\[")
OPEN, CLOSE = "([{⦃⟨", ")]}⦄⟩"


def blocks(text):
    """Split a file into top-level blocks: a block starts at a non-indented, non-blank line; doc comments and
    attribute lines attach to the following item."""
    lines = text.split("\n"); out = []; cur = []; i = 0
    while i < len(lines):
        l = lines[i]
        starts = l and not l[0].isspace() and not l.startswith(("--", ")", "|", "}", "]"))
        if starts and cur and not _pending_prefix(cur):
            out.append("\n".join(cur)); cur = []
        cur.append(l); i += 1
    if cur: out.append("\n".join(cur))
    return out


def _pending_prefix(cur):
    """True if the current block so far is only a doc comment / attribute (so the next line belongs to it)."""
    body = "\n".join(cur).strip()
    if not body: return False
    if body.startswith("/--") and body.endswith("-/") and "\n\n" not in body: return True
    if re.fullmatch(r"(/--.*?-/\s*)?(@\[[^\]]*\]\s*)+", body, re.S): return True
    if body.count("/-") > body.count("-/"): return True  # unfinished block comment
    if re.fullmatch(r"(/--.*?-/\s*)?((@\[[^\]]*\]|open [^\n]* in|set_option [^\n]* in)\s*)+", body, re.S): return True
    return False


def contexts(B):
    """Namespaces and `open`s active at each block (for re-opening them around inlined copies)."""
    stack = [("root", None, [], [])]; ctx = []; VARS.clear()
    for b in B:
        s = strip_comments(b).strip()
        VARS.append([g for fr in stack for g in fr[3]])
        ns = [n for k, n, _, _ in stack if k == "ns"]
        full = [".".join(ns[:i + 1]) for i in range(len(ns))]
        opens = [o for _, _, os_, _ in stack for o in os_]
        inl = re.findall(r"^open ([^\n]*?) in\s*$", b, re.M)
        ctx.append(full + opens + [w for l in inl for w in l.split()])
        m = re.match(r"namespace (\S+)", s)
        if m:
            for part in m.group(1).split("."): stack.append(("ns", part, [], []))
            continue
        if re.match(r"(noncomputable )?section\b", s): stack.append(("sec", None, [], [])); continue
        m = re.match(r"end(?:\s+(\S+))?\s*$", s)
        if m and len(stack) > 1:
            k = len(m.group(1).split(".")) if (m.group(1) and stack[-1][0] == "ns") else 1
            for _ in range(k):
                if len(stack) > 1: stack.pop()
            continue
        if s.startswith("variable"):
            stack[-1][3].extend(groups(" ".join(s[len("variable"):].split()))); continue
        m = re.match(r"open (.*)$", s)
        if m and not s.rstrip().endswith(" in") and "\n" not in s:
            stack[-1][2].extend(w for w in m.group(1).split() if not w.startswith(("(", "hiding", "renaming")))
    return ctx


VARS = []


def groups(s):
    """'{K : Type*} [Field K] (x y : K)' -> [(open, names, type, text)]"""
    out = []; depth = 0; start = None
    for i, c in enumerate(s):
        if c in OPEN:
            if depth == 0: start = i
            depth += 1
        elif c in CLOSE:
            depth -= 1
            if depth == 0 and start is not None:
                g = s[start:i + 1]; inner = g[1:-1]
                if ":" in inner and not inner.lstrip().startswith(":"):
                    nm, ty = inner.split(":", 1); names = nm.split()
                else: names, ty = [], inner
                out.append((g[0], names, ty.strip(), g)); start = None
    return out


def ident_in(name, text):
    return re.search(r"(?<![\w'.])" + re.escape(name) + r"(?![\w'])", text) is not None


def strip_comments(s):
    s = re.sub(r"/-.*?-/", " ", s, flags=re.S)
    return re.sub(r"--[^\n]*", " ", s)


def split_decl(block):
    """-> (prefix incl. docstring/attrs/keyword/name, binders_and_type, proof_text) or None."""
    lines = block.split("\n")
    k = next((j for j, l in enumerate(lines) if HDR.match(l)), None)
    if k is None: return None
    head = "\n".join(lines[:k]); rest = "\n".join(lines[k:])
    m = HDR.match(rest); pre = head + ("\n" if head else "") + rest[:m.end()]; s = rest[m.end():]
    depth = 0; i = 0
    while i < len(s):
        c = s[i]
        if c in OPEN: depth += 1
        elif c in CLOSE: depth -= 1
        elif s.startswith("--", i):
            j = s.find("\n", i); i = len(s) if j < 0 else j; continue
        elif depth == 0 and s.startswith(":=", i):
            return pre, s[:i], s[i + 2:]
        i += 1
    return None


def binders_concl(sig):
    """'(a : A) {b} [C] : T'  ->  ('(a : A) {b} [C]', 'T')"""
    sig = " ".join(strip_comments(sig).split()); depth = 0
    for i, c in enumerate(sig):
        if c in OPEN: depth += 1
        elif c in CLOSE: depth -= 1
        elif c == ":" and depth == 0 and not sig.startswith(":=", i):
            return sig[:i].strip(), sig[i + 1:].strip()
    return None


def dedent(s):
    ls = s.split("\n")
    ind = [len(l) - len(l.lstrip()) for l in ls[1:] if l.strip()]
    d = min(ind) if ind else 0
    return "\n".join([ls[0].strip()] + [l[d:] for l in ls[1:]])


def indent(s, n):
    ls = s.split("\n"); return "\n".join([ls[0]] + [(" " * n + l) if l.strip() else l for l in ls[1:]])


def bad_proof(p):
    return bool(re.search(r"(^|\s)(where|termination_by|decreasing_by)\b", strip_comments(p))) or p.lstrip().startswith("|")


def build(src):
    text = open(src).read(); B = blocks(text); decl = {}
    for bi, b in enumerate(B):
        sd = split_decl(b)
        if not sd: continue
        name = HDR.match(b.split("\n")[[j for j, l in enumerate(b.split("\n")) if HDR.match(l)][0]]).group(2)
        bc = binders_concl(sd[1])
        decl[bi] = dict(name=name, short=name.split(".")[-1], pre=sd[0], sig=sd[1], proof=sd[2], bc=bc,
                        attr=bool(re.search(r"^@\[", b, re.M)) or "@[" in sd[0], bad=bad_proof(sd[2]) or bc is None)
    order = sorted(decl); ctx = contexts(B)
    for bi in order: decl[bi]["ctx"] = ctx[bi]; decl[bi]["vars"] = VARS[bi]

    def cites(p, short):
        return re.search(r"(?<![\w.'@])@?" + re.escape(short) + r"(?![\w'])", strip_comments(p)) is not None

    cited_later = {bi: any(cites(decl[bj]["proof"], decl[bi]["short"]) for bj in order if bj > bi) for bi in order}
    helpers = [bi for bi in order if cited_later[bi] and not decl[bi]["attr"] and not decl[bi]["bad"]]
    return text, B, decl, order, helpers, cites


HAVE = {}


def render(B, decl, order, helpers, cites):
    """Flatten with the given helper set. Returns (file_text, per-decl expanded proofs)."""
    H = set(helpers); expanded = {}; counter = [0]; HAVE.clear()
    for bi in order:
        d = decl[bi]; proof = d["proof"]
        deps = [bj for bj in order if bj < bi and bj in H and cites(proof, decl[bj]["short"])]
        if deps and not d["bad"]:
            haves = []
            for bj in deps:
                counter[0] += 1; hn = f"h{counter[0]}"; HAVE[hn] = bj
                bnd, concl = decl[bj]["bc"]
                use = strip_comments(decl[bj]["sig"])
                hb, hc = d["bc"] if d["bc"] else ("", strip_comments(d["sig"]))
                host_bound = {n for g in groups(hb) for n in g[1]}
                hvars = d["vars"]; avail = set()
                for op_, names, ty, g in hvars:
                    for n in names:
                        if n not in host_bound and ident_in(n, strip_comments(d["sig"])): avail.add(n)
                changed = True
                while changed:
                    changed = False
                    for op_, names, ty, g in hvars:
                        if any(n in avail for n in names):
                            for op2, names2, ty2, g2 in hvars:
                                for n2 in names2:
                                    if n2 not in avail and n2 not in host_bound and ident_in(n2, ty): avail.add(n2); changed = True
                own_bound = {n for g in groups(bnd) for n in g[1]}
                vb = []
                for op_, names, ty, g in decl[bj]["vars"]:
                    if re.match(r"(Type|Sort)\b", ty): continue
                    keep = [n for n in names if ident_in(n, use) and n not in own_bound]
                    if keep: vb.append(f"{op_}{' '.join(keep)} : {ty}{CLOSE[OPEN.index(op_)]}")
                if vb: bnd = (" ".join(vb) + " " + bnd).strip()
                stmt = f"∀ {bnd}, {concl}" if bnd else concl
                hp = dedent(expanded[bj]).strip()
                names = []; k_ = 0
                for op_, nms, ty, g in groups(bnd):
                    if nms: names += nms
                    else: k_ += 1; names.append(f"_inst{k_}")
                if names:
                    if hp.startswith("by"):
                        tac = hp[2:].lstrip("\n").rstrip(); tac = dedent(tac) if "\n" in tac else tac.strip()
                        hp = "by\n  intro " + " ".join(names) + "\n  " + indent(tac, 2)
                    else:
                        hp = "by\n  intro " + " ".join(names) + "\n  exact " + indent(hp, 4)
                extra = [c for c in decl[bj]["ctx"] if c not in d["ctx"]]
                op = f"open {' '.join(extra)} in\n" if extra else ""
                haves.append(f"{op}have {hn} : {stmt} := {indent(hp, 2)}")
                proof = re.sub(r"(?<![\w.'])(@?)" + re.escape(decl[bj]["short"]) + r"(?![\w'])", r"\g<1>" + hn, proof)
            body = dedent(proof).strip()
            if body.startswith("by"):
                tac = body[2:].lstrip("\n").rstrip()
                tac = dedent(tac) if "\n" in tac else tac.strip()
                new = "by\n" + "\n".join("  " + indent(h, 2) for h in haves) + "\n  " + indent(tac, 2)
            else:
                new = "by\n" + "\n".join("  " + indent(h, 2) for h in haves) + "\n  exact " + indent(body, 4)
            expanded[bi] = " " + new
        else:
            expanded[bi] = proof
    out = []
    for bi, b in enumerate(B):
        if bi in H: continue
        if bi in decl and expanded[bi] is not decl[bi]["proof"]:
            d = decl[bi]; out.append(d["pre"] + d["sig"] + ":=" + indent(expanded[bi], 2))
        else:
            out.append(b)
    return "\n".join(out), expanded


def compile_lean(path):
    r = subprocess.run([LEAN, "env", "lean", path], cwd=MATHLIB, capture_output=True, text=True, timeout=1800)
    errs = [l for l in (r.stdout + r.stderr).split("\n") if ": error" in l]
    return r.returncode == 0 and not errs, errs


def proof_size(text):
    """Proof text size in non-whitespace characters, comments removed (the score)."""
    return len(re.sub(r"\s", "", strip_comments(text)))


def main():
    src, outd = sys.argv[1], sys.argv[2]; os.makedirs(outd, exist_ok=True)
    text, B, decl, order, helpers, cites = build(src)
    open(f"{outd}/orig.lean", "w").write(text)
    ok, errs = compile_lean(os.path.abspath(f"{outd}/orig.lean"))
    if not ok: print("original does not compile:", errs[:3]); sys.exit(1)
    H = list(helpers); flat = None
    for it in range(8):
        flat, _ = render(B, decl, order, H, cites); fp = os.path.abspath(f"{outd}/flat.lean"); open(fp, "w").write(flat)
        ok, errs = compile_lean(fp)
        print(f"iter {it}: helpers {len(H)} compile {ok} errors {len(errs)}", flush=True)
        if ok: break
        # map error lines to the declarations whose inlined helpers caused them; drop those helpers
        lines = flat.split("\n"); bad = set()
        for e in errs:
            m = re.search(r":(\d+):(\d+): error", e)
            if not m: continue
            ln = int(m.group(1)) - 1; ind = len(lines[ln]) - len(lines[ln].lstrip()); j = ln; found = None
            while j >= 0 and not HDR.match(lines[j]):
                hm = re.match(r"^(\s*)have (h\d+) :", lines[j])
                if hm and (len(hm.group(1)) < ind or j == ln):
                    found = hm.group(2); break
                j -= 1
            if found: bad.add(HAVE[found]); continue
            onl = [HAVE[x] for x in re.findall(r"\bh\d+\b", lines[ln]) if x in HAVE]
            if onl: bad.update(onl); continue
            if j >= 0:
                nm = HDR.match(lines[j]).group(2)
                host = next((bi for bi in order if decl[bi]["name"] == nm), None)
                if host is not None:
                    bad.update(bj for bj in H if bj < host and cites(decl[host]["proof"], decl[bj]["short"]))
        if not bad: H = H[: len(H) // 2]
        else: H = [h for h in H if h not in bad]
    meta = dict(src=os.path.relpath(src, MATHLIB), n_decls=len(order), helpers=[decl[b]["name"] for b in H],
                targets=[decl[b]["name"] for b in order if b not in set(H)], compiled=ok,
                size_orig=proof_size(text), size_flat=proof_size(flat), lines_orig=text.count("\n"), lines_flat=flat.count("\n"))
    json.dump(meta, open(f"{outd}/meta.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in meta.items() if k not in ("helpers", "targets")}), "helpers", len(H))


if __name__ == "__main__":
    main()
