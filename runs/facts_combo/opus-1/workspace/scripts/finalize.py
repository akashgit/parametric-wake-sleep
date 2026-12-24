import os, sys, shutil, subprocess, json
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_final.txt")
SEL = json.loads(os.environ.get("SEL", '{"final_construct": "ckpt_c9", "final_grad": "ckpt_g2", "final_combined": "ckpt_p3a"}'))
for dst, src in SEL.items():
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(src, dst); print("copied", src, "->", dst, flush=True)
# official scorer on world.json questions (also checks vLLM loading of each final checkpoint)
for dst in SEL:
    r = subprocess.run([sys.executable, "eval_facts.py", dst, "world.json", f"ef_{dst}.json"], capture_output=True, text=True)
    print("eval_facts", dst, "rc", r.returncode, flush=True)
    for l in r.stdout.splitlines():
        if l.startswith(("latent/", "cot/")): print("  ", l, flush=True)
    if r.returncode: print(r.stderr[-2000:], flush=True)
# GSM8K on the full test set (1319) for tighter comparisons
from evalc import run_sub
for path, tag in [("Qwen/Qwen3.5-0.8B", "base_gsmfull"), ("final_grad", "fgrad_gsmfull"), ("final_combined", "fcomb_gsmfull"), ("final_construct", "fcons_gsmfull")]:
    run_sub(path, tag, parts="gsm", gsm_n=1319)
    print(tag, json.load(open(f"eval_{tag}.json"))["summary"], flush=True)
# activation diagnostics
env = dict(os.environ, MODELS="base:Qwen/Qwen3.5-0.8B,construct:final_construct,grad:final_grad,combined:final_combined")
r = subprocess.run([sys.executable, "diag.py", "diag_final.json"], env=env, capture_output=True, text=True); print("diag rc", r.returncode, r.stdout[-6000:], r.stderr[-1500:] if r.returncode else "", flush=True)
env = dict(os.environ, MODELS="construct:final_construct,grad:final_grad,combined:final_combined")
r = subprocess.run([sys.executable, "diag_upd.py"], env=env, capture_output=True, text=True); print("diag_upd rc", r.returncode, r.stdout[-4000:], r.stderr[-1500:] if r.returncode else "", flush=True)
