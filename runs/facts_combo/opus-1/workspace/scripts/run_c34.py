import os, sys, json
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c34.txt")
exec(open("construct.py").read())
from evalc import run_sub
FIX = dict(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-2, scale=1.0,
           lat_rels=("city", "prof", "mentor", "country", "mentee", "mentor_city", "birth_country", "mentor_prof"))
for tag, extra in [("c3", dict(value_mode="replace")), ("c4", dict(value_mode="add", beta=2.0))]:
    C = dict(CBASE); C.update(FIX); C.update(extra); C["out"] = f"ckpt_{tag}"
    build(C)
    run_sub(f"ckpt_{tag}", tag)
