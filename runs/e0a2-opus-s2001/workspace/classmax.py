import json,numpy as np
from scipy.optimize import linprog
from fit import load,fit_affine
X,Y=load(); L0,A=fit_affine(X,Y)
V=[]
for s in range(19):
    rows=[];rhs=[]
    for c in range(19):
        if c==s: continue
        g=A[s]-A[c]
        rows.append(np.concatenate([-g,[1.0]])); rhs.append(L0[s]-L0[c])
    cobj=np.zeros(33); cobj[-1]=-1
    res=linprog(cobj,A_ub=np.array(rows),b_ub=np.array(rhs),bounds=[(-3,3)]*32+[(None,None)],method='highs')
    V.append(res.x[:32].tolist()); print(s,'pred margin',res.x[-1].round(2))
json.dump(V,open('p4.json','w'))
