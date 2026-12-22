"""General embedding design on surrogate ensemble. E (10x32), sums E_a+E_b must hit a+b.
usage: python3 design_gen.py ebox nstarts out.npy"""
import numpy as np, sys
from fit import load
from mlp import train, fwd
PAIRS=[(a,b) for a in range(10) for b in range(a,10)]
PA=np.array([p[0] for p in PAIRS]); PB=np.array([p[1] for p in PAIRS]); PS=PA+PB

def obj_grad(models,E,tau=0.3):
    Xs=E[PA]+E[PB]; gX=np.zeros_like(Xs); obj=0
    for p in models:
        out,Z,h=fwd(p,Xs)
        l=out/tau; l-=l.max(1,keepdims=True); P=np.exp(l); P/=P.sum(1,keepdims=True)
        G=-P; G[np.arange(55),PS]+=1; G/=tau
        obj+=np.log(P[np.arange(55),PS]+1e-12).sum()
        gX+=((G@p['W2'])*(1-h**2))@p['W1']
    gE=np.zeros_like(E); np.add.at(gE,PA,gX); np.add.at(gE,PB,gX)
    return obj,gE

def pair_margins(p,E):
    out=fwd(p,E[PA]+E[PB])[0]; m=[]
    for i in range(55):
        l=out[i].copy(); ls=l[PS[i]]; l[PS[i]]=-1e9; m.append(ls-l.max())
    return np.array(m)

def optimize(models,E,ebox,steps=3000,lr=0.02,tau=0.3):
    m=np.zeros_like(E); v=np.zeros_like(E)
    for it in range(1,steps+1):
        o,g=obj_grad(models,E,tau)
        m=0.9*m+0.1*g; v=0.999*v+0.001*g**2
        E=np.clip(E+lr*(m/(1-.9**it))/(np.sqrt(v/(1-.999**it))+1e-8),-ebox,ebox)
    return E

if __name__=='__main__':
    ebox=float(sys.argv[1]); ns=int(sys.argv[2]); out=sys.argv[3]
    X,Y=load()
    models=[train(X,Y,64,wd=1e-2,steps=8000,seed=k) for k in range(3)]
    rng=np.random.default_rng(len(X)); best=None
    starts=[rng.uniform(-ebox,ebox,(10,32)) for _ in range(ns)]
    for E in starts:
        E=optimize(models,E,ebox)
        ms=np.array([pair_margins(p,E) for p in models])
        sc=(ms.min(0)>0).sum()
        print('pairs correct (all models):',sc,'per model',(ms>0).sum(1))
        if best is None or sc>best[0]: best=(sc,E)
    np.save(out,best[1])
