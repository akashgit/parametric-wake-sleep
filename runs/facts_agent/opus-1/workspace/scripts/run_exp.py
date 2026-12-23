import subprocess, os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
CFG = {"name": "c1", "sel": "sel2.json", "lr": 2e-5, "steps": 600, "bl": 16, "bc": 12, "bg": 4, "w_kl": 1.0, "w_doc": 0.5, "doc_every": 2,
       "train_re": r"layers\.\d+\..*_proj\w*\.weight"}
PRE = ["select2.py"]
CFG["out"] = "m_" + CFG["name"]
json.dump(CFG, open(f"cfg_{CFG['name']}.json", "w"))
t = time.time()
for p in PRE:
    r = subprocess.run([sys.executable, p], capture_output=True, text=True); print("\n".join(r.stdout.splitlines()[:30]), r.stderr[-2000:] if r.returncode else "")
r = subprocess.run([sys.executable, "train_cons.py", f"cfg_{CFG['name']}.json"], capture_output=True, text=True)
print(r.stdout[-6000:]); print(r.stderr[-3000:] if r.returncode else ""); print("train time", time.time() - t, flush=True)
r = subprocess.run([sys.executable, "myeval.py", CFG["out"], f"ev_{CFG['name']}.json", "--gsm", "250"], capture_output=True, text=True)
print(r.stdout[-3000:]); print(r.stderr[-3000:] if r.returncode else ""); print("total time", time.time() - t)
