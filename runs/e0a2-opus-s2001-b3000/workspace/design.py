"""Surrogate-ensemble design of affine vocabulary.
usage: python3 design.py out.npz [n_models] [restarts] [init.npz]
"""
import numpy as np, torch, sys
from step import alldata
from surr import train
N=19; MULT=torch.tensor([min(s+1,19-s) for s in range(N)],dtype=torch.float32)

def ensemble(X,Y,n=4,H=1024,wd=3e-4,steps=3000):
    return [train(X,Y,H,"tanh",wd=wd,steps=steps,seed=k) for k in range(n)]

def margins(net,pts):
    L=net(pts)                      # N x 19
    idx=torch.arange(N)
    true=L[idx,idx]
    other=L.clone(); other[idx,idx]=-1e9
    return true-other.max(1).values

def line_pts(raw):
    E=3*torch.tanh(raw)             # 2 x 32 endpoints
    s=torch.arange(N,dtype=torch.float32)[:,None]/(N-1)
    return E[0]+s*(E[1]-E[0])

def optimize(nets,raw,steps=600,tau=0.3):
    raw=raw.clone().requires_grad_(True)
    opt=torch.optim.Adam([raw],lr=0.03)
    for i in range(steps):
        opt.zero_grad()
        pts=line_pts(raw)
        loss=0
        for net in nets:
            m=margins(net,pts)
            loss=loss+(MULT*torch.nn.functional.softplus((tau-m)*10)/10).sum()
        loss.backward(); opt.step()
    with torch.no_grad():
        pts=line_pts(raw); M=torch.stack([margins(n,pts) for n in nets])
    return raw.detach(),M.numpy()

if __name__=="__main__":
    out=sys.argv[1]; nm=int(sys.argv[2]) if len(sys.argv)>2 else 4
    R=int(sys.argv[3]) if len(sys.argv)>3 else 6
    X,Y=alldata(); print("data",len(X))
    nets=ensemble(X,Y,nm)
    for p in nets:
        for q in p.parameters(): q.requires_grad_(False)
    best=None
    inits=[]
    if len(sys.argv)>4:
        st=np.load(sys.argv[4]); a=np.clip(st["x0"],-2.99,2.99); b=np.clip(st["x0"]+18*st["v"],-2.99,2.99)
        inits.append(torch.tensor(np.arctanh(np.stack([a,b])/3),dtype=torch.float32))
    g=torch.Generator().manual_seed(0)
    while len(inits)<R: inits.append(torch.randn(2,32,generator=g)*0.7)
    for k,r0 in enumerate(inits):
        raw,M=optimize(nets,r0)
        mn=M.min(0); score=(MULT.numpy()*(mn>0)).sum()
        print(k,"ens-min pairs correct",score,"worst",np.round(mn,2))
        if best is None or score>best[0] or (score==best[0] and mn.min()>best[2].min()): best=(score,raw,mn)
    E=(3*torch.tanh(best[1])).numpy()
    np.savez(out,x0=E[0],v=(E[1]-E[0])/(N-1))
    print("saved",best[0])
