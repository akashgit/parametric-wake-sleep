import subprocess, os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
t = time.time()
def sh(cmd, n_out=4000, keep=None):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if not l.startswith(("INFO", "WARNING", "("))]
    if keep: lines = [l for l in lines if any(k in l for k in keep)]
    print("\n".join(lines)[-n_out:]); print(r.stderr[-2500:] if r.returncode else "", flush=True)
C = {"name": "c7", "sel": "sel4.json", "lr": 2e-5, "steps": 500, "bl": 16, "bc": 12, "bg": 8, "w_kl": 3.0, "w_doc": 0.5, "doc_every": 2,
     "train_re": r"layers\.\d+\.mlp\.\w+_proj\.weight", "nullspace": 0.98, "oversample": {"cot/country": 3}}
C["out"] = "m_c7"; json.dump(C, open("cfg_c7.json", "w"))
sh(["train_cons.py", "cfg_c7.json"], 1500, keep=["nullspace", "latent ", "step 0 ", "step 250", "step 499", "saved", "Error", "error"])
print("train done", round(time.time() - t), flush=True)
sh(["myeval.py", "m_c7", "ev_c7.json", "--gsm", "1319", "--novel"], 2500, keep=["SUMMARY", "/direct ", "/reversal ", "/twohop ", "_novel ", "country", "gsm8k"])
print("t", round(time.time() - t), flush=True)
# k (protected dims) of the c5 setting, for the report
sh(["-c", "print('see train log')"], 50)
sh(["diag.py", "m_c1", "m_c5", "m_b_cd_logit"], 6000)
print("t", round(time.time() - t), flush=True)
