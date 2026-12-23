import subprocess, os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
t = time.time()
def sh(cmd, n_out=4000, keep=None, env=None):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    lines = [l for l in r.stdout.splitlines() if not l.startswith(("INFO", "WARNING", "("))]
    if keep: lines = [l for l in lines if any(k in l for k in keep)]
    print("\n".join(lines)[-n_out:]); print(r.stderr[-2500:] if r.returncode else "", flush=True)
sh(["final.py"], 5000, env={"SRC": "m_c5"}); print("t", round(time.time() - t), flush=True)
# seed replicate of the final recipe (variance estimate for the predictions)
C = json.load(open("cfg_c5.json")); C.update(name="c5s1", out="m_c5s1", seed=1); json.dump(C, open("cfg_c5s1.json", "w"))
sh(["train_cons.py", "cfg_c5s1.json"], 1500, keep=["nullspace", "step 0 ", "step 499", "saved", "Error"])
sh(["myeval.py", "m_c5s1", "ev_c5s1.json", "--gsm", "1319", "--novel"], 2500, keep=["SUMMARY", "/direct ", "/reversal ", "/twohop ", "_novel ", "gsm8k"])
print("t", round(time.time() - t), flush=True)
