"""Track B (outside problems): build the problem pool from standard Lean 4 benchmarks and keep only statements that compile
with `sorry` on our Lean (v4.35.0, Mathlib 56a0058) at /scratch/lean/grh.

Sources (downloaded on the Mac into runs/bp/hunt/B/dl/, untrusted data, read as JSON only):
  miniF2F (valid + test, 488) from deepseek-ai/DeepSeek-Prover-V1.5 datasets/minif2f.jsonl
  ProverBench (325) from deepseek-ai/DeepSeek-ProverBench proverbench.jsonl
Decisions (recorded in PROGRESS.md):
  * `set_option maxHeartbeats 0` (unlimited) in the headers -> 400000: a resource limit for proofs, not part of any statement;
    unlimited heartbeats would let one runaway candidate stall a whole batch until the 1180 s kill.
  * statements are used verbatim; those that fail to compile unchanged are dropped with the reason, EXCEPT that the removed
    big-operator notation `∑ x in s` / `∏ x in s` is retried as `∑ x ∈ s` (identical meaning: the old notation was defined as
    the new one) and such problems are flagged syntax_fix=True and reported separately.

    python3 scripts/analysis/hunt_B_build.py      -> runs/bp/hunt/B/problems.jsonl
"""
import concurrent.futures as cf, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B

OUT = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/hunt/B")
DL = os.path.join(OUT, "dl")
TAIL = re.compile(r"\s*:=\s*(by)?\s*(sorry)?\s*$")
BIGOP_IN = re.compile(r"([∑∏]\s*[^,∑∏]*?)\s+in\s+")


def items():
    for l in open(os.path.join(DL, "minif2f_ds/minif2f.jsonl")):
        r = json.loads(l)
        hdr = r["header"].replace("set_option maxHeartbeats 0", "set_option maxHeartbeats 400000")
        yield dict(key=f"mf2f_{r['split']}/{r['name']}", src="minif2f_" + r["split"], name=r["name"],
                   prefix=(hdr + r.get("informal_prefix", "")).rstrip(), stmt=TAIL.sub("", r["formal_statement"]).rstrip())
    for l in open(os.path.join(DL, "proverbench/pb.jsonl")):
        r = json.loads(l)
        hdr = r["header"].replace("set_option maxHeartbeats 0", "set_option maxHeartbeats 400000")
        stmt = TAIL.sub("", r["formal_statement"]).rstrip()
        doc = re.match(r"\s*(/--.*?-/)\s*", stmt, re.S)         # a leading doc comment goes to the end of the prefix
        if doc: hdr = hdr.rstrip() + "\n\n" + doc.group(1); stmt = stmt[doc.end():]
        m = re.match(r"(?:theorem|lemma)\s+([^\s(:{\[⦃]+)", stmt)      # ProverBench's `name` field is an id, not the theorem name
        yield dict(key=f"pbench/{r['name']}", src="proverbench_" + r.get("area", ""), name=m.group(1) if m else r["name"],
                   prefix=hdr.rstrip(), stmt=stmt)


def putnam():
    """PutnamBench (Lean 4): only the 332 problems with no `_solution` answer placeholder (statement used verbatim)."""
    import glob
    for fn in sorted(glob.glob(os.path.join(DL, "putnam/pb/lean4/src/putnam_*.lean"))):
        txt = open(fn).read()
        if "_solution" in txt: continue
        m = re.search(r"^theorem\s+(putnam_\w+)", txt, re.M)
        if not m: continue
        head, rest = txt[:m.start()], txt[m.start():]
        sd = B.split_decl(rest.strip())
        if not sd or sd[2].strip() not in ("sorry", "by sorry", "by\n  sorry"): continue
        yield dict(key=f"putnam/{m.group(1)}", src="putnam", name=m.group(1), prefix=head.rstrip(), stmt=(sd[0] + sd[1]).rstrip())


def formalmath():
    """FormalMATH-Lite (425, autoformalized): header + formal statement only (the `refined_statement` text often contains a proof)."""
    for r in json.load(open(os.path.join(DL, "formalmath/lite.json"))):
        txt = r["autoformalization"]
        m = re.search(r"^theorem\s+(\S+)", txt, re.M)
        if not m: continue
        head, stmt = txt[:m.start()], TAIL.sub("", txt[m.start():]).rstrip()
        yield dict(key=f"fmath/{m.group(1)}", src="formalmath_" + r["source"], name=m.group(1), prefix=head.rstrip(), stmt=stmt)


def compiles(p, stmt):
    rc, out = B.lean(p["prefix"] + "\n\n" + stmt + " := by\n  sorry\n")
    errs = re.findall(r":\d+:\d+: error[^\n]*", out)
    warns = [w for w in re.findall(r":\d+:\d+: warning[^\n]*", out) if not re.search(r"declaration uses [`']sorry[`']", w)]
    if out.startswith("error: ssh") or out == "error: timeout": return None, out[-300:]
    return (rc == 0 and not errs), ("; ".join(errs)[:600] if errs else ("rc=%d %s" % (rc, out[-200:]) if rc else "")) + (" | warnings: " + "; ".join(warns)[:300] if warns else "")


def one(p):
    if not re.match(r"(theorem|lemma)\s+" + re.escape(p["name"]) + r"(?![\w'.])", p["stmt"]):
        return dict(p, ok=False, why="statement does not start with `theorem NAME`")
    ok, why = compiles(p, p["stmt"])
    if ok: return dict(p, ok=True, why=why, syntax_fix=False)
    if ok is not None and re.search(r"unexpected token 'in'", why) and BIGOP_IN.search(p["stmt"]):
        s2 = p["stmt"]
        while BIGOP_IN.search(s2): s2 = BIGOP_IN.sub(r"\1 ∈ ", s2, count=1)
        ok2, why2 = compiles(p, s2)
        if ok2: return dict(p, stmt=s2, stmt_orig=p["stmt"], ok=True, why=why2, syntax_fix=True)
        return dict(p, ok=False, why=why + " || after ∑ in -> ∈: " + why2, syntax_fix=False)
    return dict(p, ok=ok, why=why, syntax_fix=False)


if __name__ == "__main__":
    P = list(items()) + list(putnam()) + list(formalmath()); print(len(P), "problems", flush=True)
    old = {}
    if os.path.exists(os.path.join(OUT, "problems.jsonl")):      # reuse earlier results for unchanged items
        for l in open(os.path.join(OUT, "problems.jsonl")):
            r = json.loads(l); old[r["key"]] = r
    def cached(p):
        o = old.get(p["key"])
        if o and o["name"] == p["name"] and o.get("stmt_orig", o["stmt"]) == p["stmt"] and o["prefix"] == p["prefix"] and not o["why"].startswith("statement"): return o
        return one(p)
    with cf.ThreadPoolExecutor(40) as ex: R = list(ex.map(cached, P))
    with open(os.path.join(OUT, "problems.jsonl"), "w") as f:
        for r in R: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    import collections
    c = collections.Counter((r["src"], r["ok"], r.get("syntax_fix")) for r in R)
    for k, v in sorted(c.items(), key=str): print(k, v)
