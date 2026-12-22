"""General vocabulary design on surrogate ensemble. sums must stay within [-3,3].
usage: python3 design_gen.py out.npy n_models restarts [init.npy]"""
import numpy as np, torch, sys
from step import alldata
from design import ensemble
from lpgen import PAIRS
PA=torch.tensor([a for a,b in PAIRS]); PB=torch.tensor([b for a,b in PAIRS])
S=PA+PB; W8=torch.tensor([1. if a==b else 2. for a,b in PAIRS])
def emb(raw): return 1.5*torch.tanh(raw)   # entries in [-1.5,1.5] -> sums in [-3,3]
def pmargins(net,E):
    P=E[PA]+E[PB]; L=net(P); idx=torch.arange(len(PAIRS))
    t=L[idx,S]; o=L.clone(); o[idx,S]=-1e9
    return t-o.max(1).values
def optimize(nets,raw,steps=800,tau=0.5,lr=0.02):
    raw=raw.clone().requires_grad_(True); opt=torch.optim.Adam([raw],lr=lr)
    for i in range(steps):
        opt.zero_grad(); E=emb(raw)
        loss=sum((W8*torch.nn.functional.softplus((tau-pmargins(n,E))*10)/10).sum() for n in nets)
        loss.backward(); opt.step()
    with torch.no_grad(): M=torch.stack([pmargins(n,emb(raw)) for n in nets]).numpy()
    return raw.detach(),M
if __name__=="__main__":
    out=sys.argv[1]; nm=int(sys.argv[2]); R=int(sys.argv[3])
    X,Y=alldata(); nets=ensemble(X,Y,nm)
    for n in nets:
        for q in n.parameters(): q.requires_grad_(False)
    g=torch.Generator().manual_seed(1); best=None
    inits=[]
    if len(sys.argv)>4: inits.append(torch.tensor(np.arctanh(np.clip(np.load(sys.argv[4])/1.5,-0.995,0.995)),dtype=torch.float32))
    while len(inits)<R: inits.append(torch.randn(10,32,generator=g)*0.5)
    for k,r0 in enumerate(inits):
        raw,M=optimize(nets,r0)
        mn=M.min(0); sc=(W8.numpy()*(mn>0)).sum(); avg=(W8.numpy()*(M>0)).sum(1)
        print(k,"ens-min pair acc",sc,"per-model",avg,"median margin",np.median(M).round(3))
        if best is None or sc>best[0]: best=(sc,raw)
    np.save(out,emb(best[1]).numpy()); print("saved",best[0])
