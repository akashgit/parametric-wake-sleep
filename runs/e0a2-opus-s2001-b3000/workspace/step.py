"""One refinement step for affine vocabulary: sums x_s = x0 + s v, s=0..18.
usage: python3 step.py <state_in.npz|init> <state_out.npz> [trust] [bw]
Reads all probe data (q_*/r_*), builds per-point locally weighted linear models,
solves LP maximizing worst-case margin over the 19 points, writes new state (no probing)."""
import numpy as np, glob, json, sys
from scipy.optimize import linprog
N=19; D=32; BOX=3.0
L0=[-0.106,-0.109,-0.003,-0.113,-0.131,0.19,0.021,0.201,-0.35,0.018,0.4,0.222,0.027,0.139,-0.081,0.0,0.173,0.171,-0.272]

def alldata():
    X=[np.zeros((1,D))];Y=[np.array([L0])]
    for f in sorted(glob.glob("r_*.json")):
        r=json.load(open(f))
        if "outputs" not in r: continue
        q=np.array(json.load(open(f.replace("r_","q_",1))))
        X.append(q);Y.append(np.array([o["logits"] for o in r["outputs"]]))
    return np.vstack(X),np.vstack(Y)

def local_models(X,Y,pts,bw,ridge=1e-2):
    Ms=[]
    for p in pts:
        d2=((X-p)**2).sum(1); w=np.exp(-d2/(2*bw**2))
        A=np.hstack([X-p,np.ones((len(X),1))])
        Aw=A*w[:,None]
        G=A.T@Aw+ridge*np.diag([1]*D+[0])
        Wb=np.linalg.solve(G,Aw.T@Y)
        Ms.append((Wb[:D].T,Wb[D]))  # J (19x32), value at p
    return Ms

def solve(x0,v,Ms,Lobs,trust):
    # vars dx0(32), dv(32), m ; maximize m
    rows=[];rhs=[]
    for s in range(N):
        J,_=Ms[s]; l=Lobs[s]
        for c in range(19):
            if c==s: continue
            dw=J[s]-J[c]; dl=l[s]-l[c]
            rows.append(np.concatenate([-dw,-s*dw,[1]])); rhs.append(dl)
    A=np.array(rows); rhs=np.array(rhs)
    I=np.eye(D); Z=np.zeros((D,1))
    Bx=[];br=[]
    for s in [0,N-1]:
        p=x0+s*v
        Bx+= [np.hstack([I,s*I,Z]), np.hstack([-I,-s*I,Z])]
        br+= [BOX-p, BOX+p]
    A=np.vstack([A]+Bx); rhs=np.concatenate([rhs]+br)
    bounds=[(-trust,trust)]*D+[(-trust/N,trust/N)]*D+[(None,None)]
    cost=np.zeros(2*D+1); cost[-1]=-1
    r=linprog(cost,A_ub=A,b_ub=rhs,bounds=bounds,method="highs")
    return r.x[:D],r.x[D:2*D],r.x[-1]

if __name__=="__main__":
    X,Y=alldata()
    st=np.load(sys.argv[1]); x0,v=st["x0"],st["v"]
    trust=float(sys.argv[3]) if len(sys.argv)>3 else 0.5
    bw=float(sys.argv[4]) if len(sys.argv)>4 else 1.5
    pts=[x0+s*v for s in range(N)]
    # observed logits at pts if available (exact match), else model
    Ms=local_models(X,Y,pts,bw)
    Lobs=[]
    for s,p in enumerate(pts):
        d=np.abs(X-p).max(1); i=d.argmin()
        Lobs.append(Y[i] if d[i]<1e-6 else Ms[s][1])
    Lobs=np.array(Lobs)
    am=Lobs.argmax(1); srt=np.sort(Lobs,1)
    marg=np.array([Lobs[s,s]-np.max(np.delete(Lobs[s],s)) for s in range(N)])
    print("current argmax",am); print("margins",np.round(marg,3)); print("correct",(am==np.arange(N)).sum())
    dx0,dv,m=solve(x0,v,Ms,Lobs,trust)
    print("predicted worst margin after step",round(m,4))
    np.savez(sys.argv[2],x0=x0+dx0,v=v+dv)
