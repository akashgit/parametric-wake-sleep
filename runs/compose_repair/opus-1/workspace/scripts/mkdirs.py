import json, numpy as np, torch
meta=json.load(open('read_meta1.json'))
z=np.load('read_D1.npz'); H=z['L23'].astype(np.float32)
D=np.load('dirs_D.npz'); c=np.load('sim_cache.npz'); u=c['u']
lens=z['lens']; off=np.concatenate([[0],np.cumsum(lens)])
rng=np.random.default_rng(0); half=rng.random(len(meta))<0.5
cl=np.stack([H[off[j]+m['close_pos']-1] for j,m in enumerate(meta) if m['kind']=='close' and half[j]])
out={}
for name,dv,q,alpha in [('A',D['d3'],75,1.0),('B',D['d2'],75,0.75)]:
    cc=float(np.percentile((cl@dv)/(cl@u),q))
    out[name]={'dir':torch.tensor(dv,dtype=torch.float32),'u':torch.tensor(u,dtype=torch.float32),'c':cc,'alpha':alpha}
    print(name,cc,alpha,'|dir|',np.linalg.norm(dv),'|u|',np.linalg.norm(u))
torch.save(out,'/home/USER/wsp/agent/loopexit_D.pt')
