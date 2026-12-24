import os, sys, json, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_c5gc.txt")
for d in ["ckpt_x2a", "ckpt_x2r", "ckpt_c3"]:
    if os.path.exists(d): shutil.rmtree(d)
exec(open("construct.py").read())
from evalc import run_sub
C = dict(CBASE); C.update(mode="full", lat_resp="fin", sp_cot="wrong", use_ce=False, w_sp=0.5, ridge=1e-2, scale=1.0, value_mode="add", beta=2.0,
                         lat_rels=("city", "prof", "mentor", "country", "mentee"), n_comp_lat=0, n_comp_cot=0, out="ckpt_c5")
build(C); run_sub("ckpt_c5", "c5")
CFGS = [dict(tag="gc1", null_frac=0.75, null_mode="ratio", eval_parts="probe,comp,gsm")]
exec(open("sleep_grad.py").read().replace('run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"))', 'run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"), gsm_n=500)'))
