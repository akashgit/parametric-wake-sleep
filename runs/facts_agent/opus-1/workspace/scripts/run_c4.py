import subprocess, os, sys, json, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
t = time.time()
def sh(cmd, n_out=4000, py=True):
    r = subprocess.run(([sys.executable] if py else []) + cmd, capture_output=True, text=True)
    out = "\n".join(l for l in r.stdout.splitlines() if not l.startswith(("INFO", "WARNING", "(")))
    print(out[-n_out:]); print(r.stderr[-2500:] if r.returncode else "", flush=True)
sh(["gen3.py", "v4"], 800); print("t", round(time.time() - t), flush=True)
sh(["select2.py", "sel4.json"], 3000); print("t", round(time.time() - t), flush=True)
C = {"name": "c4", "sel": "sel4.json", "lr": 2e-5, "steps": 500, "bl": 16, "bc": 12, "bg": 8, "w_kl": 3.0, "w_doc": 0.5, "doc_every": 2,
     "train_re": r"layers\.\d+\.mlp\.\w+_proj\.weight"}
C["out"] = "m_c4"; json.dump(C, open("cfg_c4.json", "w"))
sh(["train_cons.py", "cfg_c4.json"], 1200); print("train done c4", round(time.time() - t), flush=True)
sh(["myeval.py", "m_c4", "ev_c4.json", "--gsm", "250", "--novel"], 2500); print("t", round(time.time() - t), flush=True)
# ---- reference baselines (train_facts.py as provided) ----
for meth in ["ft_doc", "cd_logit"]:
    args = ["train_facts.py", meth, "lora", f"m_b_{meth}", "world.json"] + (["teacher_s1.json"] if meth.startswith("cd") else [])
    sh(args, 600); print("train done", meth, round(time.time() - t), flush=True)
    sh(["myeval.py", f"m_b_{meth}", f"ev_b_{meth}.json", "--gsm", "250", "--novel"], 2500); print("t", round(time.time() - t), flush=True)
