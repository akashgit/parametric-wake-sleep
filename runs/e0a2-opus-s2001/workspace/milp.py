"""Max number of (ordered-weighted) pairs satisfied with affine margin >= mu. MILP.
usage: python3 milp.py mu ebox sumbox out.npy [timelimit]"""
import numpy as np, sys
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
from fit import load, fit_affine
from design_gen import PA, PB, PS
mu=float(sys.argv[1]); ebox=float(sys.argv[2]); sumbox=float(sys.argv[3]); out=sys.argv[4]
tl=float(sys.argv[5]) if len(sys.argv)>5 else 120
X,Y=load(); L0,A=fit_affine(X,Y)
n=32; NE=320; NV=NE+55
W=np.where(PA==PB,1.0,2.0)
Mbig=60.0
R=lil_matrix((55*18+55*n*2,NV)); lo=[]; hi=[]; r=0
for k in range(55):
    a,b,s=PA[k],PB[k],PS[k]
    for c in range(19):
        if c==s: continue
        g=A[s]-A[c]
        R[r,a*n:(a+1)*n]=g if a!=b else 2*g
        if a!=b: R[r,b*n:(b+1)*n]=g
        R[r,NE+k]=-Mbig       # g.x + L0s-L0c >= mu - M(1-z)  ->  g.x - M z >= mu - M - (L0s-L0c)
        lo.append(mu-Mbig-(L0[s]-L0[c])); hi.append(np.inf); r+=1
for k in range(55):
    a,b=PA[k],PB[k]
    for i in range(n):
        R[r,a*n+i]+=1; R[r,b*n+i]+=1; lo.append(-sumbox); hi.append(sumbox); r+=1
R=R[:r]
c=np.zeros(NV); c[NE:]=-W
integ=np.zeros(NV); integ[NE:]=1
bnd=Bounds(np.r_[-ebox*np.ones(NE),np.zeros(55)],np.r_[ebox*np.ones(NE),np.ones(55)])
res=milp(c,constraints=LinearConstraint(R.tocsr(),lo,hi),integrality=integ,bounds=bnd,options={'time_limit':tl,'disp':False})
print(res.status,res.message)
z=np.round(res.x[NE:]); E=res.x[:NE].reshape(10,32)
print('mu',mu,'pairs satisfied (ordered)',(W*z).sum(),' classes:',sorted(set(PS[z>0.5])))
np.save(out,E)
