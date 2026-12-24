import os, sys, json, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c6.txt")
exec(open("construct.py").read())
from evalc import run_sub
B = dict(CBASE); B.update(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-2, scale=1.0, value_mode="add", beta=2.0,
                          n_comp_lat=0, n_comp_cot=0, out="ckpt_c6")
VARS = [{}, {"catw": True}, {"catw": True, "kappa": 4.0}, {"catw": True, "kappa": 1.0}, {"catw": True, "alphag": 0.3}, {"catw": True, "alphag": 3.0},
        {"catw": True, "shrink": 1e-3}, {"catw": True, "beta": 3.0}, {"catw": True, "shrink": 1e-3, "alphag": 0.3}, {"catw": True, "lamg": 1.0}]
S = dict(B); S.update(holdout=True, save=False, select_only=True, variants=VARS, min_generic_acc=0.95, min_zero_acc=0.94)
r = build(S); print("SELECTION", json.dumps(r), flush=True)
CF = dict(B); CF.update(r["chosen"]); fit = build(CF); print("FINAL FIT", json.dumps(fit), flush=True)
run_sub("ckpt_c6", "c6", gsm_n=500)
