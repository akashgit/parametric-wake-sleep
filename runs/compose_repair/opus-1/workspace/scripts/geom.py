import torch
from transformers import AutoModelForCausalLM
m=AutoModelForCausalLM.from_pretrained('Qwen/Qwen3.5-0.8B',dtype=torch.float32)
print(type(m.model.norm), m.model.norm.__class__.__module__)
import inspect; print(inspect.getsource(m.model.norm.forward))
w=m.model.norm.weight.detach(); print('norm w stats',w.mean(),w.std(),w.min(),w.max())
p=torch.load('/home/USER/wsp/compose/probe_v3.pt'); d,v,th=p['d'],p['v'],p['theta']
ns={}; exec(open('/home/USER/wsp/agent/edit_repD.py').read(),ns)
dirs={k:ns['_t'](ns[k]) for k in ['R1','R2','U13','U17']}
for gname,g in [('1+w',1+w),('w',w)]:
    dg=d*g; dg=dg/dg.norm(); vg=v*g; vg=vg/vg.norm()
    print(gname,{k:(round(float(x@dg),3),round(float(x@vg),3)) for k,x in dirs.items()})
    Q=torch.linalg.qr(torch.stack(list(dirs.values()),1))[0]
    print(' frac of d*g in span', float((Q.T@dg).norm()**2), 'v*g', float((Q.T@vg).norm()**2))
E=m.model.embed_tokens.weight.detach()
print('|E[</think>]|',E[248069].norm(),'|E[T]|',E[248072].norm(), 'E[thk].d',E[248069]@d,'E[thk].v',E[248069]@v)
