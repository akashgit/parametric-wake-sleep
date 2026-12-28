"""DREAM phase (leap): after Opus compresses (wake) and the prover is slept on Opus's proofs (sleep), the slept prover tries to shorten
every proof in Opus's compressed files. Each candidate is verified by Lean; the shortest passing candidate replaces the proof.
Measures the memory's direct contribution to compression beyond Opus alone. Compare base vs slept provers on the same files.

    python dream.py TASKDIR STATE_DIR SANDBOX OUT_DIR --files a.lean,b.lean --url URL --model NAME [--k 4] [--min 40] [--mode prove|shorten]
STATE_DIR: full compressed subtree (relative paths like New/Spanning/Bessel/X.lean); SANDBOX: a grh copy where STATE is built.
Writes OUT_DIR/<file> (dreamed version), OUT_DIR/log.jsonl, and verifies the final state with subtree.check.
"""
import concurrent.futures as cf, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe as P, subtree as S
from flatten import blocks, split_decl
from skill_data import shorten_prompt
MODE = sys.argv[sys.argv.index('--mode') + 1] if '--mode' in sys.argv else 'prove'


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def compile_text(sb, src):
    if S.REMOTE:   # remote Lean (see subtree.py): compile in the remote sandbox
        rsb, init = S.rsb(sb)
        with S.lean_slot():
            try: r = S.remote(f'{init}cd {rsb} && f=$(mktemp /tmp/dreamXXXXXX.lean) && cat > $f && lake env lean $f; rc=$?; rm -f $f; exit $rc', 960, src.encode())
            except subprocess.TimeoutExpired: return False
        return r.returncode == 0 and b"error" not in r.stdout
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/pc", delete=False) as tf: tf.write(src)
    try:
        with S.lean_slot(): r = subprocess.run([S.LAKE, "env", "lean", tf.name], cwd=sb, capture_output=True, text=True, timeout=900)
        return r.returncode == 0 and "error" not in r.stdout
    finally: os.unlink(tf.name)


def dream_file(path, sb, url, model, k, mn, log):
    B = blocks(open(path).read()); name = os.path.basename(path); saved = 0
    idxs = [i for i, b in enumerate(B) if split_decl(b) and S.size(split_decl(b)[2]) >= mn]
    def cands(i):
        sd = split_decl(B[i]); stmt = sd[0] + sd[1].rstrip()
        if MODE == "shorten":   # skills memory: rewrite the current proof shorter (skill_data.SHORTEN, the format it was slept on)
            prompt = shorten_prompt(B[:i], stmt, sd[2])
        else:
            prompt = P.PROMPT.format(code=(P.elide(B[:i]) + "\n\n" + stmt + " := by\n  sorry")[-8000:])
        try: outs = P.gen(url, model, prompt, k)
        except Exception: outs = []
        import re
        nm = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0]).group(1)
        ps = [p for p in (P.extract(o, nm) for o in outs) if p and not S.BANNED.search(S.strip_comments(p))]
        return i, stmt, sd[2], sorted({p: S.size(p) for p in ps}.items(), key=lambda x: x[1])
    with cf.ThreadPoolExecutor(8) as ex: C = list(ex.map(cands, idxs))   # generation in parallel; verification sequential (file changes)
    for i, stmt, p0, cs in C:
        s0 = S.size(p0); best = None
        for p, s in cs:
            if s >= s0: break
            if compile_text(sb, "\n".join(B[:i] + [stmt + " :=" + p]) + "\n"): best = (p, s); break
        rec = dict(file=name, idx=i, size0=s0, size1=best[1] if best else s0, n_cand=len(cs), n_shorter=sum(1 for _, s in cs if s < s0))
        if best: B[i] = stmt + " :=" + best[0]; saved += s0 - best[1]
        log.write(json.dumps(rec) + "\n"); log.flush(); print(rec, flush=True)
    return "\n".join(B) + ("\n" if not B[-1].endswith("\n") else ""), saved


def main():
    taskdir, state, sb, out = sys.argv[1:5]; files = arg("--files", "").split(",")
    url, model, k, mn = arg("--url", ""), arg("--model", ""), arg("--k", 4), arg("--min", 40)
    os.makedirs(out, exist_ok=True); cand = f"{out}/state"
    if os.path.exists(cand): shutil.rmtree(cand)
    shutil.copytree(state, cand); tot0 = tot1 = 0
    paths = [os.path.join(r, fn) for r, _, fs in os.walk(cand) for fn in fs if fn in files]
    def one(p):   # files are independent within a round (the sandbox holds the round's input state), so --par N verifies N at once
        s0 = S.size(open(p).read()); txt, saved = dream_file(p, sb, url, model, k, mn, log); open(p, "w").write(txt)
        print(f"== {os.path.basename(p)}: {s0} -> {S.size(txt)}", flush=True); return s0, S.size(txt)
    with open(f"{out}/log.jsonl", "w") as log, cf.ThreadPoolExecutor(arg("--par", 1)) as ex:
        for s0, s1 in ex.map(one, paths): tot0 += s0; tot1 += s1
    res = S.check(taskdir, sb, cand); res = {k_: v for k_, v in res.items() if k_ != "errors"}
    res.update(files_size0=tot0, files_size1=tot1); json.dump(res, open(f"{out}/score.json", "w")); print(res, flush=True)


if __name__ == "__main__":
    main()
