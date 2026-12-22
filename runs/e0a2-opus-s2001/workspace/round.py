"""One trust-region design round.
usage: python3 round.py E_in.npy delta out_probe.json E_out.npy
Fits surrogate ensemble (design-region data upweighted), then moves E within |dE|<=delta, ebox 1.5."""
import numpy as np, json, sys, glob
from fit import load
from mlp import fwd
import mlp
from design_gen import PA, PB, PS, pair_margins

W_PAIR=np.where(PA==PB,1.0,2.0)

def train_w(X,Y,w,H,wd,steps,seed):
    # weighted variant: replicate design rows according to integer weight
    idx=np.concatenate([np.repeat(i,int(w[i])) for i in range(len(X))])
    return mlp.train(X[idx],Y[idx],H,wd=wd,steps=steps,seed=seed)

def obj_grad(models,E,tau=0.3):
    Xs=E[PA]+E[PB]; gX=np.zeros_like(Xs)
    for p in models:
        out,Z,h=fwd(p,Xs)
        l=out/tau; l-=l.max(1,keepdims=True); P=np.exp(l); P/=P.sum(1,keepdims=True)
        G=-P; G[np.arange(55),PS]+=1; G*=W_PAIR[:,None]/tau
        gX+=((G@p['W2'])*(1-h**2))@p['W1']
    gE=np.zeros_like(E); np.add.at(gE,PA,gX); np.add.at(gE,PB,gX)
    return gE

def design(models,E0,delta,ebox=1.5,steps=2000,lr=0.01):
    lo=np.maximum(E0-delta,-ebox); hi=np.minimum(E0+delta,ebox)
    E=E0.copy(); m=np.zeros_like(E); v=np.zeros_like(E)
    for it in range(1,steps+1):
        g=obj_grad(models,E)
        m=0.9*m+0.1*g; v=0.999*v+0.001*g**2
        E=np.clip(E+lr*(m/(1-.9**it))/(np.sqrt(v/(1-.999**it))+1e-8),lo,hi)
    return E

def score(models,E):
    ms=np.array([pair_margins(p,E) for p in models])
    return ((ms>0)*W_PAIR).sum(1)

if __name__=='__main__':
    Ein,delta,out,Eout=sys.argv[1],float(sys.argv[2]),sys.argv[3],sys.argv[4]
    files=sorted(glob.glob('r*.json'))
    X,Y=load(files)
    # weight: design-round files (r8+) get weight 3
    w=[]
    for f in files:
        n=len(json.load(open(f))['vecs']); w+= [3 if f in ('r8.json',) or f.startswith('rd') else 1]*n
    w=np.array(w)
    models=[train_w(X,Y,w,64,3e-3,8000,k) for k in range(4)]
    E0=np.load(Ein)
    print('surrogate ordered-correct on E_in',score(models,E0))
    E=design(models,E0,delta)
    print('surrogate ordered-correct on E_out',score(models,E))
    np.save(Eout,E)
    json.dump((E[PA]+E[PB]).clip(-3,3).tolist(),open(out,'w'))
