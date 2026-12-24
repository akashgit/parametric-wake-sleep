import os, sys, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_proj2.txt")
for d in ["ckpt_p1b", "ckpt_c1", "ckpt_x1"]:
    if os.path.exists(d): shutil.rmtree(d)
exec(open("proj.py").read())
from evalc import run_sub
run("ckpt_g1", [(0.3, "ckpt_p2a"), (1.0, "ckpt_p2b")], n_cb=4000, n_comp=1000, n_both=200, cache="projstats_g1.pt")
for p, t in [("ckpt_p2a", "p2a"), ("ckpt_p2b", "p2b")]: run_sub(p, t, gsm_n=500)
