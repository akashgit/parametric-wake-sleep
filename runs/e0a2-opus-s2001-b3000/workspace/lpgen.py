import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, vstack, csr_matrix
PAIRS=[(a,b) for a in range(10) for b in range(a,10)]

def lp_general(W,b,box=3.0,weights=None,ebox=3.0):
    """maximize margin m: for each unordered pair, logits(e_a+e_b) = W(e_a+e_b)+b has a+b winning by m.
    sums constrained to [-box,box]."""
    D=W.shape[1]; nv=10*D+1
    rows=[];rhs=[]
    A=lil_matrix((len(PAIRS)*18,nv)); r=0
    for (a,bb) in PAIRS:
        s=a+bb
        for c in range(19):
            if c==s: continue
            dw=W[s]-W[c]; db=b[s]-b[c]
            A[r,a*D:(a+1)*D]=A[r,a*D:(a+1)*D].toarray()-dw
            A[r,bb*D:(bb+1)*D]=A[r,bb*D:(bb+1)*D].toarray()-dw
            A[r,-1]=1; rhs.append(db); r+=1
    B=lil_matrix((len(PAIRS)*D*2,nv)); br=[]; r=0
    for (a,bb) in PAIRS:
        for sg in [1,-1]:
            for i in range(D):
                B[r,a*D+i]+=sg; B[r,bb*D+i]+=sg; br.append(box); r+=1
    Aall=vstack([A.tocsr(),B.tocsr()]); rhs=np.concatenate([rhs,br])
    cost=np.zeros(nv); cost[-1]=-1
    bounds=[(-ebox,ebox)]*(10*D)+[(None,None)]
    res=linprog(cost,A_ub=Aall,b_ub=rhs,bounds=bounds,method="highs")
    return res.x[:-1].reshape(10,D), res.x[-1]
