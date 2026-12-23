import subprocess, os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
PRE = [["gen3.py"], ["select2.py", "sel3.json"]]
BASE = {"sel": "sel3.json", "lr": 2e-5, "steps": 400, "bl": 16, "bc": 12, "bg": 8, "w_kl": 3.0, "w_doc": 0.5, "doc_every": 2,
        "train_re": r"layers\.\d+\..*_proj\w*\.weight"}
RUNS = [dict(BASE, name="c2"), dict(BASE, name="c3", train_re=r"layers\.\d+\.mlp\.\w+_proj\.weight")]
t = time.time()
def sh(cmd, n_out=4000):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    out = "\n".join(l for l in r.stdout.splitlines() if not l.startswith(("INFO", "WARNING", "(")))
    print(out[-n_out:]); print(r.stderr[-2500:] if r.returncode else "", flush=True)
for p in PRE: sh(p, 3500); print("t", round(time.time() - t), flush=True)
for C in RUNS:
    C["out"] = "m_" + C["name"]; json.dump(C, open(f"cfg_{C['name']}.json", "w"))
    sh(["train_cons.py", f"cfg_{C['name']}.json"], 1500); print("train done", C["name"], round(time.time() - t), flush=True)
    sh(["myeval.py", C["out"], f"ev_{C['name']}.json", "--gsm", "250"], 1500); print("t", round(time.time() - t), flush=True)
