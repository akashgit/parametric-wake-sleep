import os, sys, json, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_gi.txt")
INIT = os.environ.get("INIT", "ckpt_c9")
# combination A: construction as initialisation -> gradient sleep (g2 recipe) -> closed-form interference removal (update measured vs the BASE model)
CFGS = [dict(tag="gi1", init=INIT, both_frac=0.25, eval_parts="probe,comp,gsm")]
exec(open("sleep_grad.py").read().replace('run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"))', 'run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"), gsm_n=500)'))
exec(open("proj.py").read())
run("ckpt_gi1", [(0.3, "ckpt_pi1")], n_cb=4000, n_comp=1000, n_both=200, cache=None)
run_sub("ckpt_pi1", "pi1", gsm_n=500)
