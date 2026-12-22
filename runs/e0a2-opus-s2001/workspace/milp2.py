"""Trust-region MILP with per-pair anchored affine model:
   logits_ab(x) = Yreal_ab + A (x - x_ab), A = global affine jacobian (refit on all data).
usage: python3 milp2.py E_in.npy rd_file.json mu delta out.npy [timelimit]"""
import numpy as np, sys, json
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
from fit import load, fit_affine
from design_gen import PA, PB, PS
Ein,rdf,mu,delta,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]
tl=float(sys.argv[6]) if len(sys.argv)>6 else 90
ebox=1.5; sumbox=3.0
X,Y=load(); L0,A=fit_affine(X,Y)
E0=np.load(Ein); X0=E0[PA]+E0[PB]
Yr=np.array([o['logits'] for o in json.load(open(rdf))['outputs']])
n=32; NE=320; NV=NE+55; W=np.where(PA==PB,1.0,2.0); Mbig=60.0
R=lil_matrix((55*18+55*n*2,NV)); lo=[]; hi=[]; r=0
for k in range(55):
    a,b,s=PA[k],PB[k],PS[k]
    for c in range(19):
        if c==s: continue
        g=A[s]-A[c]
        # Yr_s - Yr_c + g.(x - x0) >= mu - M(1-z)
        R[r,a*n:(a+1)*n]=g if a!=b else 2*g
        if a!=b: R[r,b*n:(b+1)*n]=g
        R[r,NE+k]=-Mbig
        lo.append(mu-Mbig-(Yr[k,s]-Yr[k,c])+g@X0[k]); hi.append(np.inf); r+=1
for k in range(55):
    a,b=PA[k],PB[k]
    for i in range(n):
        R[r,a*n+i]+=1; R[r,b*n+i]+=1; lo.append(-sumbox); hi.append(sumbox); r+=1
R=R[:r]
c=np.zeros(NV); c[NE:]=-W
integ=np.zeros(NV); integ[NE:]=1
lb=np.maximum(E0.ravel()-delta,-ebox); ub=np.minimum(E0.ravel()+delta,ebox)
bnd=Bounds(np.r_[lb,np.zeros(55)],np.r_[ub,np.ones(55)])
res=milp(c,constraints=LinearConstraint(R.tocsr(),lo,hi),integrality=integ,bounds=bnd,options={'time_limit':tl,'disp':False})
z=np.round(res.x[NE:]); E=res.x[:NE].reshape(10,32)
cur=(Yr.argmax(1)==PS)
print('current real',(W*cur).sum(),'-> model predicts',(W*z).sum(),'| lost',int((W*(cur&(z<.5))).sum()),'gained',int((W*(~cur&(z>.5))).sum()))
np.save(out,E)
json.dump((E[PA]+E[PB]).clip(-3,3).tolist(),open(out.replace('.npy','.json'),'w'))
