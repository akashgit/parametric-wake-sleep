"""S0 capability probe for the C-sleep prover: can an open 7-8B Lean prover (served by vLLM) re-prove
theorems of the RH subtree, and how long are its passing proofs vs the original?

For each sampled theorem T in file F:  prompt = F up to T (earlier proofs elided) + T's statement;
the model writes the proof; we splice it into F truncated after T and compile with `lake env lean`.

    python probe.py TASKDIR OUT.jsonl [--n 40] [--k 4] [--model goedel] [--url http://localhost:8100/v1]
"""
import concurrent.futures as cf, json, os, random, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subtree as S
from flatten import blocks, split_decl

SB = "/tmp/pc/sb-probe"
CTX = 24000
PROMPT = """Complete the following Lean 4 code:

```lean4
{code}
```

Before producing the Lean 4 code to formally prove the given theorem, provide a detailed proof plan outlining the main proof steps and strategies.
The plan should highlight key ideas, intermediate lemmas, and proof structures that will guide the construction of the final formal proof.
Output the complete Lean 4 code (the whole block above, with the final theorem proved)."""


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def elide(prefix_blocks):
    out = []
    for b in prefix_blocks:
        sd = split_decl(b)
        out.append(sd[0] + sd[1].rstrip() + " := by\n  sorry" if sd else b.rstrip())
    return "\n\n".join(out)


def items(taskdir):
    meta = json.load(open(f"{taskdir}/meta.json")); out = []
    for f in meta["files"]:
        text = open(f"{taskdir}/orig/{f}").read(); B = blocks(text)
        for i, b in enumerate(B):
            sd = split_decl(b)
            if not sd: continue
            out.append(dict(file=f, idx=i, name=re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0]).group(1),
                            size_orig=S.size(sd[2]), stmt=sd[0] + sd[1].rstrip()))
    return out


def gen(url, model, prompt, k):
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": prompt}], n=k, temperature=0.8,
                           top_p=0.95, max_tokens=20000)).encode()
    req = urllib.request.Request(url + "/chat/completions", body, {"Content-Type": "application/json"})
    for attempt in range(8):  # tunnels drop: retry connection errors instead of scoring them as failures
        try: r = json.load(urllib.request.urlopen(req, timeout=3600)); break
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            if attempt == 7: raise
            time.sleep(30)
    return [(c["message"]["content"] or "") + ("" if c.get("finish_reason") == "stop" else "\n[[TRUNCATED]]") for c in r["choices"]]


def extract(out, name):
    """Proof of `name` from the last lean code block of the output."""
    cbs = re.findall(r"```lean4?\n(.*?)```", out, re.S)
    if not cbs: return None
    for b in reversed(blocks(cbs[-1])):
        sd = split_decl(b)
        if sd and re.search(r"(?:theorem|lemma)\s+" + re.escape(name) + r"\b", sd[0]): return sd[2]
    return None


def compile_with(taskdir, it, proof):
    text = open(f"{taskdir}/orig/{it['file']}").read(); B = blocks(text)
    B = B[:it["idx"]] + [it["stmt"] + " :=" + proof]
    src = "\n".join(B) + "\n"
    if S.BANNED.search(S.strip_comments(proof)): return False, "banned"
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/pc", delete=False) as tf: tf.write(src)
    try:
        try:
            with S.lean_slot(): r = subprocess.run([S.LAKE, "env", "lean", tf.name], cwd=SB, capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired: return False, "error: compile timeout (900 s)"
        ok = r.returncode == 0 and "error" not in r.stdout
        return ok, "\n".join(l for l in (r.stdout + r.stderr).split("\n") if "error" in l)[:600]
    finally: os.unlink(tf.name)


def main():
    taskdir, outp = sys.argv[1], sys.argv[2]
    n, k, model, url = arg("--n", 40), arg("--k", 4), arg("--model", "goedel"), arg("--url", "http://localhost:8100/v1")
    global CTX; CTX = arg("--ctx", 24000)
    if not os.path.exists(SB): subprocess.run(["cp", "-cR", S.GRH, SB], check=True)
    its = items(taskdir)
    if "--files" in sys.argv: fs = sys.argv[sys.argv.index("--files") + 1].split(","); its = [i for i in its if i["file"].split("/")[-1] in fs]
    random.Random(0).shuffle(its); its = its[:n]
    def one(it):
        text = open(f"{taskdir}/orig/{it['file']}").read(); B = blocks(text)
        code = elide(B[:it["idx"]]) + "\n\n" + it["stmt"] + " := by\n  sorry"
        t0 = time.time()
        try: outs = gen(url, model, PROMPT.format(code=code[-CTX:]), k)
        except Exception as e: outs = [f"[[GENERR {e}]]"] * k
        tg = time.time() - t0
        res = []
        for o in outs:
            p = extract(o, it["name"])
            if p is None: res.append(dict(ok=False, why="truncated" if o.endswith("[[TRUNCATED]]") else "noextract")); continue
            ok, log = compile_with(taskdir, it, p)
            res.append(dict(ok=ok, size=S.size(p), why="" if ok else log[-300:], proof=p))
        rec = dict({x: it[x] for x in ("file", "name", "size_orig")}, gen_s=round(tg), res=res)
        print(it["name"], it["size_orig"], [(r["ok"], r.get("size")) for r in res], flush=True)
        return rec
    done = set()
    if "--resume" in sys.argv and os.path.exists(outp):
        done = {json.loads(l)["name"] for l in open(outp) if l.strip()}; its = [i for i in its if i["name"] not in done]
    with cf.ThreadPoolExecutor(8) as ex, open(outp, "a" if done else "w") as fo:
        for rec in ex.map(one, its): fo.write(json.dumps(rec) + "\n"); fo.flush()


if __name__ == "__main__":
    main()
