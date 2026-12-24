import os, sys, json, shutil
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c8.txt")
for d in ["ckpt_p3b", "ckpt_g1"]:
    if os.path.exists(d): shutil.rmtree(d)
exec(open("construct.py").read())
from evalc import run_sub
# c8: category-centred keys (removes the shared answer-position offset), no units on the copied answer line, exact teacher values
B = dict(CBASE); B.update(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-2, scale=1.0, value_mode="exact", beta=2.0,
                          n_comp_lat=0, n_comp_cot=0, ans_sep=True, ans_zero=True, exact_values=True, max_units=2300, out="ckpt_c8")
VARS = [{}, {"catc": True}, {"catc": True, "catw": False}, {"catc": True, "kappa": 3.0}, {"catc": True, "kappa": 1.5}, {"catc": True, "alphag": 3.0},
        {"catc": True, "alphag": 0.3}, {"catc": True, "value_mode": "replace"}, {"catc": True, "ridge": 1e-4, "scale": 1.25}]
S = dict(B); S.update(holdout=True, save=False, select_only=True, variants=VARS, min_generic_acc=0.945, min_zero_acc=0.93)
r = build(S); print("SELECTION", json.dumps(r), flush=True)
CF = dict(B); CF.update(r["chosen"]); fit = build(CF); print("FINAL FIT", json.dumps(fit), flush=True)
run_sub("ckpt_c8", "c8", gsm_n=500)
