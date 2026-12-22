import numpy as np,json,sys
from data import load
from surr import Surr
# Trust-region round: refit surrogate ensemble on ALL data, then optimize E starting at E0 with a
# penalty rho*|E-E0|^2, ordered-pair-weighted hinge (target T).
# usage: optE2.py extra.json E0.npy rho T out_prefix
extra=[tuple(e) for e in json.load(open(sys.argv[1]))]; E0=np.load(sys.argv[2]); rho=float(sys.argv[3]); T=float(sys.argv[4]); out=sys.argv[5]
X,Y=load(extra); print('data',len(X))
ens=[Surr(48,seed=k).fit(X,Y,wd=1e-3,steps=5000) for k in range(5)]
pairs=[(a,b) for a in range(10) for b in range(a,10)]
PA=np.array([p[0] for p in pairs]); PB=np.array([p[1] for p in pairs]); S=PA+PB
Wt=np.array([1.0 if a==b else 2.0 for a,b in pairs])
FREE=[int(t) for t in sys.argv[6].split(',')] if len(sys.argv)>6 else list(range(10))
MASK=np.zeros((10,1)); MASK[FREE]=1
r0=4.0
def LD(s,Xs):
    r=np.linalg.norm(Xs,axis=1,keepdims=True); den=np.sqrt(1+(r/r0)**2); Z=Xs/den
    Hh=np.tanh(Z@s.p['W1']+s.p['b1']); L=Hh@s.p['W2']+s.p['b2']+Z@s.p['A']
    dLdZ=np.einsum('hk,nh,jh->nkj',s.p['W2'],1-Hh**2,s.p['W1'])+s.p['A'].T[None]
    dZdX=np.eye(32)[None]/den[:,:,None]-np.einsum('ni,nj->nij',Xs,Xs)/(r0**2*den[:,:,None]**3)
    return L,np.einsum('nkj,nji->nki',dLdZ,dZdX)
def obj(th):
    E=1.5*np.tanh(th); Xs=E[PA]+E[PB]; tot=rho*((E-E0)**2).sum(); gE=2*rho*(E-E0); gX=np.zeros_like(Xs); ms=[]
    for s in ens:
        L,D=LD(s,Xs); Lo=L.copy(); Lo[np.arange(55),S]=-1e9; c=Lo.argmax(1)
        m=L[np.arange(55),S]-L[np.arange(55),c]; ms.append(m)
        h=np.maximum(0,T-m); tot+=(Wt*h).sum()
        gX+=(-(h>0).astype(float)*Wt)[:,None]*(D[np.arange(55),S]-D[np.arange(55),c])
    np.add.at(gE,PA,gX); np.add.at(gE,PB,gX)
    gE=gE*MASK
    return tot,gE*1.5*(1-np.tanh(th)**2),np.array(ms)
th=np.arctanh(np.clip(E0/1.5,-0.999,0.999)); m1=0*th; v1=0*th
f,_,ms=obj(th); print('start: surrogate-mean predicted ordered correct',(Wt*(ms.mean(0)>0)).sum())
for t in range(1,1501):
    f,gr,ms=obj(th); m1=0.9*m1+0.1*gr; v1=0.999*v1+0.001*gr**2
    th-=0.02*(m1/(1-0.9**t))/(np.sqrt(v1/(1-0.999**t))+1e-8)
f,_,ms=obj(th); E=1.5*np.tanh(th)
print('end: predicted ordered correct (mean surr)',(Wt*(ms.mean(0)>0)).sum(),'(all surr)',(Wt*(ms.min(0)>0)).sum(),'|dE|',np.linalg.norm(E-E0))
np.save(out+'_E.npy',E); json.dump([(E[a]+E[b]).tolist() for a,b in pairs],open(out+'_pts.json','w'))
