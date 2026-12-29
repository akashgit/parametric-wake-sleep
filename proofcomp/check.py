"""Verify and score a compression candidate for an inline-then-compress task.

    python check.py TASK_DIR CANDIDATE.lean [--json]

Rules (all must hold, else score = None):
  * the file compiles against Mathlib with no errors;
  * the import header is identical to the task's (no importing the original module);
  * no `sorry`, `admit`, `axiom`, `native_decide`, `implemented_by`, `extern`, or `debug.skipKernelTC`;
  * every TARGET declaration of the task is present, with the same name and the same statement
    (binders + type, whitespace-normalized) and the same attributes;
  * any additional declaration is a theorem/lemma (new helper lemmas are allowed and are scored in full).
Score = proof_size(candidate) = non-whitespace characters outside comments, over the whole file minus the header.
Also reported: recovery = (flat - cand) / (flat - orig)   (1.0 = back to the Mathlib original; >1 = shorter than Mathlib).
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flatten import blocks, split_decl, strip_comments, HDR, MATHLIB, LEAN

BANNED = re.compile(r"\b(sorry|admit|axiom|native_decide|implemented_by|extern|skipKernelTC|decide\s*\+\s*kernel|ofReduceBool)\b")


def header(text):
    return "\n".join(l for l in text.split("\n") if re.match(r"\s*(public\s+)?(import|module)\b", l))


def body_size(text):
    t = "\n".join(l for l in text.split("\n") if not re.match(r"\s*(public\s+)?(import|module)\b", l))
    return len(re.sub(r"\s", "", strip_comments(t)))


def decls(text):
    out = {}
    for b in blocks(text):
        sd = split_decl(b)
        if not sd: continue
        line = next(l for l in b.split("\n") if HDR.match(l)); name = HDR.match(line).group(2)
        attrs = sorted(re.findall(r"@\[([^\]]*)\]", strip_comments(sd[0])))
        out[name] = dict(sig=" ".join(strip_comments(sd[1]).split()), attrs=attrs)
    return out


def check(task, cand_path):
    meta = json.load(open(f"{task}/meta.json")); orig = open(f"{task}/orig.lean").read()
    cand = open(cand_path).read(); res = dict(ok=False, problems=[])
    if header(cand) != header(orig): res["problems"].append("import header differs from the task's")
    if BANNED.search(strip_comments(cand)): res["problems"].append("banned keyword: " + BANNED.search(strip_comments(cand)).group(0))
    od, cd = decls(orig), decls(cand)
    for t in meta["targets"]:
        if t not in cd: res["problems"].append(f"missing target {t}")
        elif cd[t]["sig"] != od[t]["sig"]: res["problems"].append(f"statement of {t} changed")
        elif cd[t]["attrs"] != od[t]["attrs"]: res["problems"].append(f"attributes of {t} changed")
    for b in blocks(cand):  # new non-theorem declarations are not allowed
        s = strip_comments(b).strip()
        m = re.match(r"(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable|nonrec)\s+)*(def|abbrev|instance|structure|class|inductive|macro|syntax|elab|notation|axiom)\s+([^\s(:{\[]+)?", s)
        if m and m.group(0) not in [None] and not any(m.group(0).split()[-1] in ob for ob in [orig]):
            res["problems"].append(f"new non-theorem declaration: {m.group(0)[:60]}")
    p = os.path.abspath(cand_path)
    r = subprocess.run([LEAN, "env", "lean", p], cwd=MATHLIB, capture_output=True, text=True, timeout=1800)
    out = r.stdout + r.stderr
    errs = [l for l in out.split("\n") if ": error" in l]
    if errs or r.returncode != 0: res["problems"].append(f"{len(errs)} compile errors"); res["errors"] = out[-6000:]
    if re.search(r"declaration uses [`']sorry[`']", out): res["problems"].append("uses sorry")
    so, sf, sc = body_size(orig), body_size(open(f"{task}/flat.lean").read()), body_size(cand)
    res.update(size_orig=so, size_flat=sf, size_cand=sc)
    if not res["problems"]:
        res["ok"] = True; res["recovery"] = round((sf - sc) / max(1, sf - so), 3); res["ratio_to_orig"] = round(sc / so, 3)
    return res


if __name__ == "__main__":
    r = check(sys.argv[1], sys.argv[2])
    if "--json" in sys.argv: print(json.dumps(r))
    else:
        print("OK" if r["ok"] else "REJECTED", {k: v for k, v in r.items() if k not in ("errors", "ok")})
        if r.get("errors"): print(r["errors"])
