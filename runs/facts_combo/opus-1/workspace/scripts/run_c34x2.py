import os, sys, json, subprocess, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c34x2.txt")
for d in ["ckpt_p1a", "ckpt_p2b", "ckpt_c2"]:
    if os.path.exists(d): shutil.rmtree(d)
exec(open("construct.py").read())
from evalc import run_sub
FIX = dict(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-2, scale=1.0,
           lat_rels=("city", "prof", "mentor", "country", "mentee", "mentor_city", "birth_country", "mentor_prof"))
for tag, extra in [("c3", dict(value_mode="replace")), ("c4", dict(value_mode="add", beta=2.0))]:
    C = dict(CBASE); C.update(FIX); C.update(extra); C["out"] = f"ckpt_{tag}"
    build(C); run_sub(f"ckpt_{tag}", tag)
# residual memory on top of the interference-removed gradient model
S = "ckpt_p2a"
if not os.path.exists(f"onpol_{S}.json"):
    r = subprocess.run([sys.executable, "onpol.py", S, f"onpol_{S}.json"], capture_output=True, text=True); print(r.stdout[-600:], flush=True)
RES = dict(student=S, mode="residual", lat_resp="resp", sp_cot="all", use_ce=False, p_both=0.3, onpol=f"onpol_{S}.json", max_units=1500, ridge=1e-3)
for tag, extra in [("x2a", dict(value_mode="add", beta=2.0, scale=1.0)), ("x2r", dict(value_mode="replace", scale=1.0))]:
    C = dict(CBASE); C.update(RES); C.update(extra); C["out"] = f"ckpt_{tag}"
    build(C); run_sub(f"ckpt_{tag}", tag, gsm_n=500)
