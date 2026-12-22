import numpy as np,json,sys
from data import load
from surr import Surr,N
# Fit ensemble of surrogates on all probe data, then optimize embedding E (E=1.5 tanh(theta)) offline
# to maximize hinge margins on all 55 pairs. usage: optE.py extra_pairs_json out_prefix [init E.npy]
extra=json.load(open(sys.argv[1])) if sys.argv[1]!='-' else []
out=sys.argv[2]
X,Y=load([tuple(e) for e in extra]); print('data',len(X))
ens=[Surr(32,seed=k).fit(X,Y,wd=1e-3) for k in range(4)]
pairs=[(a,b) for a in range(10) for b in range(a,10)]
PA=np.array([p[0] for p in pairs]); PB=np.array([p[1] for p in pairs]); S=PA+PB
def grads(Xs):
    # returns per-surrogate logits and d logits / dX  (n,19,32)
    outs=[]
    r0=4.0
    for s in ens:
        r=np.linalg.norm(Xs,axis=1,keepdims=True); den=np.sqrt(1+(r/r0)**2)
        Z=Xs/den
        pre=Z@s.p['W1']+s.p['b1']; Hh=np.tanh(pre)
        L=Hh@s.p['W2']+s.p['b2']+Z@s.p['A']
        dLdZ=np.einsum('hk,nh,jh->nkj',s.p['W2'],1-Hh**2,s.p['W1'])+s.p['A'].T[None]
        # dZ/dX = I/den - x x^T /(r0^2 den^3)
        dZdX=np.eye(32)[None]/den[:,:,None]-np.einsum('ni,nj->nij',Xs,Xs)/(r0**2*den[:,:,None]**3)
        outs.append((L,np.einsum('nkj,nji->nki',dLdZ,dZdX)))
    return outs
import os
TT=float(sys.argv[4]) if len(sys.argv)>4 else 1.0
def obj(theta,T=TT):
    E=1.5*np.tanh(theta); Xs=E[PA]+E[PB]
    tot=0; gX=np.zeros_like(Xs); mins=[]
    for L,D in grads(Xs):
        Lo=L.copy(); Lo[np.arange(55),S]=-1e9; c=Lo.argmax(1)
        m=L[np.arange(55),S]-L[np.arange(55),c]; mins.append(m)
        h=np.maximum(0,T-m); tot+=h.sum()
        gm=-(h>0).astype(float)
        gX+=gm[:,None]*(D[np.arange(55),S]-D[np.arange(55),c])
    gE=np.zeros_like(E); np.add.at(gE,PA,gX); np.add.at(gE,PB,gX)
    return tot,gE*1.5*(1-np.tanh(theta)**2),np.array(mins)
best=None
for restart in range(6):
    g=np.random.default_rng(restart)
    th=g.normal(size=(10,32))*0.5 if (restart>0 or len(sys.argv)<4) else np.arctanh(np.clip(np.load(sys.argv[3])/1.5,-0.999,0.999))
    m1=np.zeros_like(th); v1=np.zeros_like(th)
    for t in range(1,1501):
        f,gr,ms=obj(th)
        m1=0.9*m1+0.1*gr; v1=0.999*v1+0.001*gr**2
        th-=0.03*(m1/(1-0.9**t))/(np.sqrt(v1/(1-0.999**t))+1e-8)
    f,gr,ms=obj(th); ok=(ms.min(0)>0).sum()
    print('restart',restart,'loss',round(f,2),'pairs ok (all surr)',ok,'mean min-margin',round(ms.min(0).mean(),3))
    if best is None or f<best[0]: best=(f,th.copy())
E=1.5*np.tanh(best[1]); np.save(out+'_E.npy',E)
json.dump([(E[a]+E[b]).tolist() for a,b in pairs],open(out+'_pts.json','w'))
