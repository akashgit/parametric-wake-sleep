"""Refinement step for affine design x_s = x0 + s v.
usage: python3 step2.py state_in.npz state_out.npz trust bw tau
Uses all probe data. Requires that the current 19 line points have been probed."""
import numpy as np, sys
from scipy.optimize import linprog
from step import alldata
N=19; D=32; BOX=3.0
MULT=np.array([min(s+1,19-s) for s in range(N)],float)

def prior_J(X,Y):
    n=np.linalg.norm(X,axis=1); m=n>0
    A=np.hstack([X,np.ones((len(X),1))]); Wb=np.linalg.lstsq(A,Y,rcond=None)[0]
    return Wb[:D].T

def local_J(X,Y,p,lp,bw,J0,lam=3.0):
    d2=((X-p)**2).sum(1); w=np.exp(-d2/(2*bw**2)); w[d2<1e-12]=0
    dX=X-p; dY=Y-lp
    G=(dX*w[:,None]).T@dX+lam*np.eye(D)
    R=(dX*w[:,None]).T@dY+lam*J0.T
    return np.linalg.solve(G,R).T, w.sum()

def observed(X,Y,p):
    d=np.abs(X-p).max(1); i=d.argmin()
    assert d[i]<1e-6, "line point not probed"
    return Y[i]

if __name__=="__main__":
    fin,fout=sys.argv[1],sys.argv[2]
    tr=float(sys.argv[3]); bw=float(sys.argv[4]); tau=float(sys.argv[5])
    X,Y=alldata(); J0=prior_J(X,Y)
    st=np.load(fin); x0,v=st["x0"],st["v"]
    pts=[np.clip(x0+s*v,-3,3) for s in range(N)]
    Lobs=np.array([observed(X,Y,p) for p in pts])
    Js=[];ws=[]
    for s in range(N):
        J,wsum=local_J(X,Y,pts[s],Lobs[s],bw,J0); Js.append(J); ws.append(wsum)
    marg=np.array([Lobs[s,s]-np.max(np.delete(Lobs[s],s)) for s in range(N)])
    ok=marg>0
    print("argmax",Lobs.argmax(1)); print("margins",np.round(marg,3))
    print("correct sums",ok.sum(),"pair-acc",(MULT*ok).sum()/100, " kernel mass",np.round(ws,1))
    # LP: vars dx0, dv, t (N)
    nv=2*D+N
    rows=[];rhs=[]
    for s in range(N):
        J=Js[s]
        for c in range(19):
            if c==s: continue
            dw=J[s]-J[c]
            row=np.zeros(nv); row[:D]=-dw; row[D:2*D]=-s*dw; row[2*D+s]=1
            rows.append(row); rhs.append(Lobs[s,s]-Lobs[s,c])
    I=np.eye(D)
    for s in [0,N-1]:
        p=x0+s*v
        for sg in [1,-1]:
            row=np.zeros((D,nv)); row[:,:D]=sg*I; row[:,D:2*D]=sg*s*I
            rows+=list(row); rhs+=list(BOX-sg*p)       # box
            rows+=list(row); rhs+=list(np.full(D,tr))  # trust on displacement
    cost=np.zeros(nv); cost[2*D:]=-MULT
    bounds=[(None,None)]*(2*D)+[(None,tau)]*N
    r=linprog(cost,A_ub=np.array(rows),b_ub=np.array(rhs),bounds=bounds,method="highs")
    t=r.x[2*D:]
    print("pred margins",np.round(t,3)); print("pred correct",(t>0).sum())
    np.savez(fout,x0=x0+r.x[:D],v=v+r.x[D:2*D])
