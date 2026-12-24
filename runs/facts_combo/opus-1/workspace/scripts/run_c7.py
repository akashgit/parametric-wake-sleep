import os, sys, json, shutil
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c7.txt")
if os.path.exists("ckpt_c6"): shutil.rmtree("ckpt_c6")
exec(open("construct.py").read())
from evalc import run_sub
# c7: separate unit type for the answer line after reasoning ('ans'), exact per-row teacher values (prior design), all 9 relations
B = dict(CBASE); B.update(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-2, scale=1.0, value_mode="exact", beta=2.0,
                          n_comp_lat=0, n_comp_cot=0, ans_sep=True, exact_values=True, max_units=2600, out="ckpt_c7")
VARS = [{}, {"kappa": 3.0}, {"scale": 1.25}, {"ridge": 1e-4, "scale": 1.25}, {"value_mode": "replace"}, {"value_mode": "add"}, {"alphag": 3.0}, {"catw": True}]
S = dict(B); S.update(holdout=True, save=False, select_only=True, variants=VARS, min_generic_acc=0.95, min_zero_acc=0.94)
r = build(S); print("SELECTION", json.dumps(r), flush=True)
CF = dict(B); CF.update(r["chosen"]); fit = build(CF); print("FINAL FIT", json.dumps(fit), flush=True)
run_sub("ckpt_c7", "c7", gsm_n=500)
