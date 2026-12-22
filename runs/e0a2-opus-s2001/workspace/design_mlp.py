"""Design arithmetic line x_s = x0 + (s/18)(x18-x0) on an ensemble of surrogate tanh-MLPs.
usage: python3 design_mlp.py out_probe.json [nseeds]"""
import numpy as np, json, sys
from fit import load
from mlp import train, fwd

def ens_fit(X,Y,n=4,H=64,wd=1e-2):
    return [train(X,Y,H,wd=wd,steps=8000,seed=k) for k in range(n)]

def grad_margin(p, Xs, kappa):
    """objective sum_s min(m_s,kappa), m_s = l_s - max_{c!=s} l_c; returns obj, dObj/dXs."""
    out,Z,h=fwd(p,Xs)
    S=len(Xs); obj=0; G=np.zeros_like(out)
    for s in range(S):
        l=out[s].copy(); ls=l[s]; l[s]=-1e9; c=l.argmax(); m=ls-l[c]
        if m<kappa:
            obj+=m; G[s,s]+=1; G[s,c]-=1
        else: obj+=kappa
    dZ=(G@p['W2'])*(1-h**2)
    return obj, dZ@p['W1']

def margins(p,Xs):
    out=fwd(p,Xs)[0]; S=len(Xs); m=[]
    for s in range(S):
        l=out[s].copy(); ls=l[s]; l[s]=-1e9; m.append(ls-l.max())
    return np.array(m), out.argmax(1)

def optimize(models, x0, x18, steps=1500, lr=0.03, kappa=1.0):
    t=np.arange(19)/18.0
    for it in range(steps):
        Xs=x0[None]+t[:,None]*(x18-x0)[None]
        gX=np.zeros_like(Xs)
        for p in models: gX+=grad_margin(p,Xs,kappa)[1]
        g0=((1-t)[:,None]*gX).sum(0); g18=(t[:,None]*gX).sum(0)
        x0=np.clip(x0+lr*np.sign(g0)*np.minimum(1,abs(g0)*10),-3,3)
        x18=np.clip(x18+lr*np.sign(g18)*np.minimum(1,abs(g18)*10),-3,3)
    return x0,x18

def line(x0,x18): return x0[None]+(np.arange(19)/18.0)[:,None]*(x18-x0)[None]

if __name__=='__main__':
    out=sys.argv[1]; nstart=int(sys.argv[2]) if len(sys.argv)>2 else 6
    X,Y=load(); models=ens_fit(X,Y)
    rng=np.random.default_rng(len(X))
    best=None
    starts=[]
    try:
        prev=np.load('best_line.npy'); starts.append((prev[0],prev[1]))
    except Exception: pass
    for k in range(nstart): starts.append((rng.uniform(-3,3,32),rng.uniform(-3,3,32)))
    for (a,b) in starts:
        a,b=optimize(models,a.copy(),b.copy())
        Xs=line(a,b)
        ms=np.array([margins(p,Xs)[0] for p in models])
        score=(ms.min(0)>0).sum()+0.01*ms.min(0).clip(-1,1).sum()
        print('start score',round(score,2),'ens-min correct',(ms.min(0)>0).sum())
        if best is None or score>best[0]: best=(score,a,b)
    _,a,b=best
    np.save('cand_line.npy',np.stack([a,b]))
    json.dump(line(a,b).tolist(),open(out,'w'))
