# combined model: gradient-trained student G  ->  closed-form residual memory in layer 23 keyed on G's own states
#   (types where G is still wrong on training contexts / its own on-policy CoT answer lines; rows where G is right become zero rows)
import os, sys, json, subprocess
sys.path.insert(0, os.getcwd())
class Tee:
    def __init__(self, f): self.f = open(f, "a"); self.o = sys.stdout
    def write(self, s): self.o.write(s); self.f.write(s); self.f.flush()
    def flush(self): self.o.flush(); self.f.flush()
sys.stdout = Tee("log_comb.txt")
exec(open("construct.py").read())
from evalc import run_sub
G = os.environ.get("GSRC", "ckpt_g1"); TAG = os.environ.get("CTAG", "x1")
if not os.path.exists(f"onpol_{G}.json"):
    r = subprocess.run([sys.executable, "onpol.py", G, f"onpol_{G}.json"], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-3000:] if r.returncode else "", flush=True)
C = dict(CBASE); C.update(student=G, out=f"ckpt_{TAG}", mode="residual", onpol=f"onpol_{G}.json", max_units=int(os.environ.get("MAXU", "1500")))
C.update(json.loads(os.environ.get("CEXTRA", "{}")))
build(C)
run_sub(f"ckpt_{TAG}", TAG)
