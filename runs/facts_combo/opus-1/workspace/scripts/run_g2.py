import os, sys, json, shutil
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_g2.txt")
for d in ["ckpt_gc1"]:
    if os.path.exists(d): shutil.rmtree(d)
# gradient-only g2: g1 recipe with more both-document composition contexts (comp-both latent was g1's weakest score)
CFGS = [dict(tag="g2", both_frac=0.25, eval_parts="probe,comp,gsm")]
exec(open("sleep_grad.py").read().replace('run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"))', 'run_sub(save, CFG["tag"], parts=CFG.get("eval_parts", "probe,comp,gsm"), gsm_n=500)'))
# combined: closed-form interference removal on g2's update (stats measured in g2)
exec(open("proj.py").read())
run("ckpt_g2", [(0.3, "ckpt_p3a"), (1.0, "ckpt_p3b")], n_cb=4000, n_comp=1000, n_both=200, cache=None)
for p, t in [("ckpt_p3a", "p3a"), ("ckpt_p3b", "p3b")]: run_sub(p, t, gsm_n=500)
