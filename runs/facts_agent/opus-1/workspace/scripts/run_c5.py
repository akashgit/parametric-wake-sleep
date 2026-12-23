import subprocess, os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
t = time.time()
def sh(cmd, n_out=4000, keep=None):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if not l.startswith(("INFO", "WARNING", "("))]
    if keep: lines = [l for l in lines if any(k in l for k in keep)]
    print("\n".join(lines)[-n_out:]); print(r.stderr[-2500:] if r.returncode else "", flush=True)
# full GSM8K test (1319) for the reference points
for m, n in []:
    sh(["myeval.py", m, f"ev_{n}.json", "--gsm", "1319", "--modes", "none"], 300, keep=["gsm8k", "SUMMARY"]); print("t", round(time.time() - t), flush=True)
BASE = {"sel": "sel4.json", "lr": 2e-5, "steps": 500, "bl": 16, "bc": 12, "bg": 8, "w_kl": 3.0, "w_doc": 0.5, "doc_every": 2,
        "train_re": r"layers\.\d+\.mlp\.\w+_proj\.weight"}
RUNS = [dict(BASE, name="c5", nullspace=0.95), dict(BASE, name="c6", bg=16, w_kl=8.0)]
for C in RUNS:
    C["out"] = "m_" + C["name"]; json.dump(C, open(f"cfg_{C['name']}.json", "w"))
    sh(["train_cons.py", f"cfg_{C['name']}.json"], 1500, keep=["nullspace", "step 0 ", "step 250", "step 475", "step 499", "saved", "Error", "error"])
    print("train done", C["name"], round(time.time() - t), flush=True)
    sh(["myeval.py", C["out"], f"ev_{C['name']}.json", "--gsm", "1319", "--novel"], 2500); print("t", round(time.time() - t), flush=True)
