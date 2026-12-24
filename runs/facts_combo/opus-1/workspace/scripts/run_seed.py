import os, sys, json, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_seed.txt")
for d in ["ckpt_gi1", "ckpt_pi2", "ckpt_x3"]:
    if os.path.exists(d): shutil.rmtree(d)
# seed replicate of the final gradient recipe (g2) and of the combination (projection, lambda 0.3)
CFGS = [dict(tag="g2s1", both_frac=0.25, seed=1, eval_parts="probe,comp,gsm")]
exec(open("sleep_grad.py").read().replace('run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"))', 'run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"), gsm_n=500)'))
exec(open("proj.py").read())
run("ckpt_g2s1", [(0.3, "ckpt_p3as1")], n_cb=4000, n_comp=1000, n_both=200, cache=None)
run_sub("ckpt_p3as1", "p3as1", gsm_n=500)
for path, tag in [("ckpt_g2s1", "g2s1_gsmfull"), ("ckpt_p3as1", "p3as1_gsmfull")]:
    print(tag, run_sub(path, tag, parts="gsm", gsm_n=1319), flush=True)
