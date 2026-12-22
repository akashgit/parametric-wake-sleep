"""Subspace Newton with exact finite differences on the 19 line points.
phase 1: python3 newton.py dirs state.npz tag k h      -> chooses k directions (surrogate-gradient SVD), probes perturbed lines
phase 2: python3 newton.py solve state.npz tag out.npz trust tau
"""
import numpy as np, sys, json, torch
from probe import probe, load
from step import alldata
N=19; D=32; MULT=np.array([min(s+1,19-s) for s in range(N)],float)

def pts_of(x0,v): return np.array([x0+s*v for s in range(N)])

def margins(L):
    return np.array([L[s,s]-np.max(np.delete(L[s],s)) for s in range(N)])

def surrogate_grads(x0,v):
    from design import ensemble
    X,Y=alldata(); nets=ensemble(X,Y,2,steps=2000)
    p=torch.tensor(np.concatenate([x0,v]),dtype=torch.float32,requires_grad=True)
    s=torch.arange(N,dtype=torch.float32)[:,None]
    G=[]
    pts=p[:D]+s*p[D:]
    Lm=sum(n(pts) for n in nets)/len(nets)
    for k in range(N):
        Lk=Lm[k]; o=Lk.clone(); o[k]=-1e9
        mk=Lk[k]-o.max()
        g,=torch.autograd.grad(mk,p,retain_graph=True); G.append(g.numpy())
    return np.array(G)

if __name__=="__main__":
    mode=sys.argv[1]; st=np.load(sys.argv[2]); x0,v=st["x0"],st["v"]; tag=sys.argv[3]
    if mode=="dirs":
        k=int(sys.argv[4]); h=float(sys.argv[5])
        G=surrogate_grads(x0,v)*np.sqrt(MULT)[:,None]
        # scale v-part so that unit param change ~ similar displacement: displacement = d0 + s dv
        Sc=np.concatenate([np.ones(D),np.ones(D)/9.0])
        U,S,Vt=np.linalg.svd(G*Sc,full_matrices=False)
        dirs=(Vt[:k]*Sc)   # param directions
        rng=np.random.default_rng(len(tag))
        P=[];Dirs=[]
        for d in dirs:
            disp=np.abs(pts_of(d[:D],d[D:])).max()
            d=d/disp*h; Dirs.append(d)
            P.append(pts_of(x0+d[:D],v+d[D:]))
        P=np.clip(np.vstack(P),-3,3)
        np.save(f"dirs_{tag}.npy",np.array(Dirs))
        probe(P,tag)
    else:
        out=sys.argv[4]; tr=float(sys.argv[5]); tau=float(sys.argv[6])
        from scipy.optimize import linprog
        X,Y=alldata()
        def obs(p):
            d=np.abs(X-p).max(1); i=d.argmin(); assert d[i]<1e-6; return Y[i]
        base=np.clip(pts_of(x0,v),-3,3); L0=np.array([obs(p) for p in base])
        Dirs=np.load(f"dirs_{tag}.npy"); k=len(Dirs)
        _,Lp=load(tag); Lp=Lp.reshape(k,N,19)
        dL=(Lp-L0[None])   # response per unit coefficient (coef 1 = step h)
        m0=margins(L0); print("base margins",np.round(m0,3),"pairs",(MULT*(m0>0)).sum())
        for j in range(k): print("dir",j,"pairs",(MULT*(margins(Lp[j])>0)).sum())
        nv=k+N; rows=[];rhs=[]
        for s in range(N):
            for c in range(19):
                if c==s: continue
                row=np.zeros(nv); row[:k]=-(dL[:,s,s]-dL[:,s,c]); row[k+s]=1
                rows.append(row); rhs.append(L0[s,s]-L0[s,c])
        # box constraints on endpoints
        for s in [0,N-1]:
            p=x0+s*v; Dd=np.array([d[:D]+s*d[D:] for d in Dirs]).T  # D x k
            for sg in [1,-1]:
                R=np.zeros((D,nv)); R[:,:k]=sg*Dd; rows+=list(R); rhs+=list(3-sg*p)
        cost=np.zeros(nv); cost[k:]=-MULT
        bounds=[(-tr,tr)]*k+[(None,tau)]*N
        r=linprog(cost,A_ub=np.array(rows),b_ub=np.array(rhs),bounds=bounds,method="highs")
        a=r.x[:k]; t=r.x[k:]
        print("coefs",np.round(a,2)); print("pred margins",np.round(t,3),"pred pairs",(MULT*(t>0)).sum())
        d=a@Dirs
        np.savez(out,x0=x0+d[:D],v=v+d[D:])
