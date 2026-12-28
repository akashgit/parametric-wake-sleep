"""Turn verified proofs into hole-filling training pairs (the relation the fill pass queries: goal of a step -> its proof).

Every `... by` block, `·` bullet and one-line `:= by tac` of a verified proof gets `extract_goal using bphole_K` as its
first tactic; one compile prints every step's goal as a standalone theorem. Pairs: (that theorem, the step's tactics),
plus the whole theorem -> whole proof. Output: prompt/response jsonl in the prover's format (bpwake.NOCOT).

    python bpholes.py OUT.jsonl --files K [--runs det1,det1s] [--par 30]
"""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpwake as B, bpfill as F
S = B.S


def instrument(proof):
    lines = proof.split("\n"); out = []; bodies = {}; k = 0; i = 0
    while i < len(lines):
        l = lines[i]; c = F.nocomment(l).rstrip()
        if i > 0 and F.OPENER_END.search(c) and i + 1 < len(lines) and lines[i + 1].strip() and F.ind(lines[i + 1]) > F.ind(l):
            e = F.block_end(lines, i, F.ind(l)); k += 1
            body = lines[i + 1:e + 1]; col = F.ind(lines[i + 1])
            bodies[k] = "\n".join(x[col:] if x.strip() else "" for x in body)
            out += [l, " " * col + F.HOLE.format(k=k)]; i += 1; continue
        if F.BULLET.match(l):
            e = F.block_end(lines, i, F.ind(l)); k += 1; col = F.ind(l) + 2
            body = [l[col:]] + lines[i + 1:e + 1]
            bodies[k] = "\n".join(x[col:] if (x.strip() and j) else x for j, x in enumerate(body))
            out += [" " * F.ind(l) + "· " + F.HOLE.format(k=k), " " * col + l[col:]]; i += 1; continue
        m = F.INLINE_BY.search(c)
        if m and F.block_end(lines, i, F.ind(l)) == i and not l.lstrip().startswith("·"):
            k += 1; tac = c[m.end() - 1:].strip(); bodies[k] = tac; col = F.ind(l) + 4
            out += [l[:m.start()] + ":= by", " " * col + F.HOLE.format(k=k), " " * col + tac]; i += 1; continue
        out.append(l); i += 1
    return "\n".join(out), bodies


def pairs_for(t, proof, prefix, lib):
    src, bodies = instrument(proof)
    res = []
    if bodies:
        rc, out = B.lean(prefix + "\n\nset_option maxHeartbeats 1000000 in\n" + t["stmt"] + " :=" + src + "\n")
        if not re.search(r":\d+:\d+: error", out):
            for m in F.GOAL.finditer(out):
                q = int(m.group(2)); g = "theorem bphole_" + m.group(2) + m.group(3).rstrip()
                if q in bodies and bodies[q].strip() and not S.BANNED.search(S.strip_comments(bodies[q])):
                    res.append((g, bodies[q]))
    pr = lambda name, g: B.NOCOT.format(name=name, code=(lib + prefix + "\n\n" + g + " := by\n  sorry")[-8000:])
    data = [dict(prompt=pr(f"bphole_{i}", g), response="```lean4\n" + g + " := by\n" + "\n".join("  " + x if x.strip() else "" for x in b.split("\n")) + "\n```", kind="hole")
            for i, (g, b) in enumerate(res)]
    data.append(dict(prompt=pr(t["name"], t["stmt"]), response=f"```lean4\n{t['stmt']} :={proof.rstrip()}\n```", kind="whole"))
    return data


def main():
    out = sys.argv[1]; K = B.arg("--files", 14); runs = B.arg("--runs", "det1,det1s").split(",")
    rd0 = os.path.join(B.ROOT, "runs/bp", runs[0])
    tasks = json.load(open(f"{rd0}/tasks.json")); order = B.region_files("New/Determinant")
    order = [f for f in order if any(t["file"] == f for t in tasks)][:K]
    key = lambda t: t["file"] + "::" + t["name"]
    best = {}
    for run in runs:
        rd = os.path.join(B.ROOT, "runs/bp", run)
        for fn in os.listdir(rd):
            if not fn.endswith(".jsonl") or fn.startswith(("sleep", "fill")): continue
            for l in open(f"{rd}/{fn}"):
                r = json.loads(l)
                if r.get("ok") and r.get("proof") and r["file"] in order:
                    if r["key"] not in best or S.size(r["proof"]) < S.size(best[r["key"]]): best[r["key"]] = r["proof"]
        if os.path.exists(f"{rd}/fill.jsonl"):     # filled proofs and Opus round-3 proofs count as verified too
            for l in open(f"{rd}/fill.jsonl"):
                r = json.loads(l)
                if r["file"] not in order: continue
                ps = [r.get("opus3_proof")] + [v.get("proof") for v in r.values() if isinstance(v, dict) and v.get("ok") and "lemmas" not in v]
                for p in ps:
                    if p and (r["key"] not in best or S.size(p) < S.size(best[r["key"]])): best[r["key"]] = p
    tk = {key(t): t for t in tasks}
    print(f"{len(best)} verified proofs in the first {K} files", flush=True)
    lock = threading.Lock(); n = [0, 0]
    with open(out, "w") as fo:
        def one(k):
            t = tk[k]; prefix, lib = B.context(t, tasks, order)
            try: d = pairs_for(t, best[k], prefix, lib)
            except Exception as e: print("EXC", k, e, flush=True); return
            with lock:
                for x in d: fo.write(json.dumps(x) + "\n")
                n[0] += 1; n[1] += len(d) - 1
                if n[0] % 20 == 0: print(f"{n[0]} proofs, {n[1]} hole pairs", flush=True)
        with cf.ThreadPoolExecutor(B.arg("--par", 30)) as ex: list(ex.map(one, list(best)))
    print(f"DONE {n[0]} proofs, {n[1]} hole pairs -> {out}", flush=True)


if __name__ == "__main__":
    main()
