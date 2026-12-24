import os, sys
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_proj.txt")
exec(open("proj.py").read())
from evalc import run_sub
run("ckpt_g1", [(1.0, "ckpt_p1a"), (10.0, "ckpt_p1b")])
for p, t in [("ckpt_p1a", "p1a"), ("ckpt_p1b", "p1b")]: run_sub(p, t, gsm_n=500)
run_sub("ckpt_g1", "g1_gsm500", parts="gsm", gsm_n=500)
run_sub("Qwen/Qwen3.5-0.8B", "base_gsm500", parts="gsm", gsm_n=500)
