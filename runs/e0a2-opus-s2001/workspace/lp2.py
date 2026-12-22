import json,numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
from fit import load,fit_affine
PAIRS=[(a,b) for a in range(10) for b in range(a,10)]
def lp_general(L0,A,sumbox=3.0,ebox=3.0,anchor=None,trust=None):
    n=32; nv=320+1
    rows=lil_matrix((55*18+2*55*n,nv)); rhs=[]; r=0
    for (a,b) in PAIRS:
        s=a+b
        for c in range(19):
            if c==s: continue
            g=A[s]-A[c]
            rows[r,a*n:(a+1)*n]=-g
            if b!=a: rows[r,b*n:(b+1)*n]=-g
            else: rows[r,a*n:(a+1)*n]=-2*g
            rows[r,320]=1; rhs.append(L0[s]-L0[c]); r+=1
    for (a,b) in PAIRS:
        for i in range(n):
            for sg in (1,-1):
                rows[r,a*n+i]+=sg; rows[r,b*n+i]+=sg; rhs.append(sumbox); r+=1
    bounds=[(-ebox,ebox)]*320+[(None,None)]
    if anchor is not None:
        bounds=[(max(-ebox,anchor.flat[k]-trust),min(ebox,anchor.flat[k]+trust)) for k in range(320)]+[(None,None)]
    cobj=np.zeros(nv); cobj[-1]=-1
    res=linprog(cobj,A_ub=rows.tocsr(),b_ub=np.array(rhs),bounds=bounds,method='highs')
    return res.x[:320].reshape(10,32),res.x[-1]
if __name__=='__main__':
    X,Y=load(); L0,A=fit_affine(X,Y)
    for sb,eb in [(3,1.5),(3,3),(6,3)]:
        E,t=lp_general(L0,A,sb,eb); print('general sumbox',sb,'ebox',eb,'margin',round(t,3))
        np.save(f'Egen_{sb}_{eb}.npy',E)
