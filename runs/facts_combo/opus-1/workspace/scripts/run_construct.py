# construction-only model: round 1 (teacher-forced wake rows) -> on-policy CoT of round 1 -> round 2 (+ on-policy answer-line rows)
import os, sys, json, subprocess, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_construct.txt")
exec(open("construct.py").read())
from evalc import run_sub
C = dict(CBASE); C.update(out="ckpt_c1", mode="full")
build(C)
r = subprocess.run([sys.executable, "onpol.py", "ckpt_c1", "onpol_c1.json"], capture_output=True, text=True)
print(r.stdout[-2000:], r.stderr[-3000:] if r.returncode else "", flush=True)
C = dict(CBASE); C.update(out="ckpt_c2", mode="full", onpol="onpol_c1.json")
build(C)
run_sub("ckpt_c2", "c2")
