import torch, numpy as np
from safetensors.torch import load_file
import glob
p=torch.load('/home/USER/wsp/compose/probe_v3.pt'); d0=p['d'].float()
L=torch.load('/home/USER/wsp/agent/loopexit_D.pt'); dc=L['C']['dir']; u=L['C']['u']
f=glob.glob('/home/USER/data/.cache/huggingface/hub/models--Qwen--Qwen3.5-0.8B/snapshots/*/model.safetensors*')
print(f)
sd={}
for x in f:
    if x.endswith('.safetensors'): sd.update(load_file(x))
g=1+[v for k,v in sd.items() if k.endswith('.norm.weight') and 'layers' not in k][0].float()
ns={}; exec(open('/home/USER/wsp/agent/edit_repD.py').read(),ns)
Q=torch.linalg.qr(torch.stack([ns['_t'](ns[k]) for k in ['R1','R2','U13','U17']],1))[0]
for name,x in [('d0 (R1 probe)',d0),('dir_C (transported)',dc)]:
    xg=x*g; xg=xg/xg.norm()
    print(name,'cos with d0',float(x@d0/x.norm()),' energy of dir*g in D-removed span',float((Q.T@xg).norm()**2))
print('C: c',L['C']['c'],'alpha',L['C']['alpha'],'|u|',float(u.norm()))
