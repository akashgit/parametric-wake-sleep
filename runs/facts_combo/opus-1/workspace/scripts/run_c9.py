import os, sys, json, shutil, subprocess
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c9.txt")
for d in ["ckpt_c7"]:
    if os.path.exists(d): shutil.rmtree(d)
# on-policy round: c8's own no-doc step-by-step answers on TRAINING phrasings (answer line := wake belief), direct + reversal relations
r = subprocess.run([sys.executable, "onpol.py", "ckpt_c8", "onpol_c8.json", "city,prof,mentor,country,mentee"], capture_output=True, text=True)
print("onpol rc", r.returncode, [l for l in r.stdout.splitlines() if "on-policy" in l], r.stderr[-1500:] if r.returncode else "", flush=True)
exec(open("construct.py").read())
from evalc import run_sub
B = dict(CBASE); B.update(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-4, scale=1.25, value_mode="exact", beta=2.0, catc=True,
                          n_comp_lat=0, n_comp_cot=0, ans_sep=True, ans_zero=True, exact_values=True, max_units=2400, onpol="onpol_c8.json", onpol_cb_only=True,
                          w_onpol=3.0, out="ckpt_c9")
VARS = [{}, {"ridge": 1e-5}, {"ridge": 1e-6}, {"scale": 1.5}, {"catw": False}, {"lamg": 8.0}, {"ridge": 1e-5, "lamg": 8.0}, {"ridge": 1e-5, "catw": False}]
S = dict(B); S.update(holdout=True, save=False, select_only=True, variants=VARS, min_generic_acc=0.957, min_zero_acc=0.97)
r = build(S); print("SELECTION", json.dumps(r), flush=True)
CF = dict(B); CF.update(r["chosen"]); fit = build(CF); print("FINAL FIT", json.dumps(fit), flush=True)
run_sub("ckpt_c9", "c9", gsm_n=500)
