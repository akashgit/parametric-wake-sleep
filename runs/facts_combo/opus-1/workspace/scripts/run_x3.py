import os, sys, json, shutil
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_x3.txt")
for d in ["ckpt_c5", "ckpt_p2a", "ckpt_c8"]:
    if os.path.exists(d): shutil.rmtree(d)
exec(open("construct.py").read())
from evalc import run_sub
# x3: residual construction (fixed c8/c9 design) on the combined model: units only for (rel, subject) types the student still gets wrong;
# answer targets in the student's own answer format (teacher responses), rows of correct types become zero rows.
C = dict(CBASE); C.update(student="ckpt_p3a", mode="residual", resid_thresh=1.0, lat_resp="resp", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-4, scale=1.25,
                          value_mode="exact", catc=True, catw=False, n_comp_lat=0, n_comp_cot=0, ans_sep=True, ans_zero=True, exact_values=True, max_units=600,
                          proto_cache="protos.pt", out="ckpt_x3")
fit = build(C); print("FIT", json.dumps(fit), flush=True)
run_sub("ckpt_x3", "x3", gsm_n=500)
# pi2: construction init -> gradient -> interference removal of the GRADIENT part only (dW measured against the construction init ckpt_c9)
exec(open("proj.py").read())
if os.path.exists("ckpt_pi1"): shutil.rmtree("ckpt_pi1")
run("ckpt_gi1", [(0.3, "ckpt_pi2")], n_cb=4000, n_comp=1000, n_both=200, cache=None, base_path="ckpt_c9")
run_sub("ckpt_pi2", "pi2", gsm_n=500)
