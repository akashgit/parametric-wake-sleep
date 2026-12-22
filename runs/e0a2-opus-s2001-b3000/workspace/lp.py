import numpy as np
from scipy.optimize import linprog
from probe import *

def fit_linear(tags, extra=None):
    X=[];Y=[]
    for t in tags:
        V,L=load(t); X.append(V);Y.append(L)
    X=np.vstack(X);Y=np.vstack(Y)
    A=np.hstack([X,np.ones((len(X),1))])
    Wb,_,_,_=np.linalg.lstsq(A,Y,rcond=None)
    return Wb[:32].T, Wb[32], X, Y

def lp_affine(W,b,box=3.0,N=19):
    # vars: x0(32), v(32), m
    d=W.shape[1]
    rows=[];rhs=[]
    for s in range(N):
        for c in range(W.shape[0]):
            if c==s: continue
            dw=W[s]-W[c]; db=b[s]-b[c]
            # -(dw.(x0+s v)+db) + m <= 0
            rows.append(np.concatenate([-dw,-s*dw,[1]])); rhs.append(db)
    A=np.array(rows); rhs=np.array(rhs)
    # box: x0 and x0+(N-1)v within [-box,box]
    bounds=[(-box,box)]*d+[(None,None)]*d+[(None,None)]
    Bx=[];br=[]
    I=np.eye(d)
    for sgn in [1,-1]:
        Bx.append(np.hstack([sgn*I,sgn*(N-1)*I,np.zeros((d,1))])); br.append(np.full(d,box))
    A=np.vstack([A]+Bx); rhs=np.concatenate([rhs]+br)
    cost=np.zeros(2*d+1); cost[-1]=-1
    r=linprog(cost,A_ub=A,b_ub=rhs,bounds=bounds,method="highs")
    x=r.x
    return x[:d],x[d:2*d],x[-1]
