"""Trust-region MILP with per-pair Jacobians refined by Broyden updates from the design history.
usage: python3 milp3.py center_tag mu delta out_tag [timelimit]
history: list of (E file, rd file) tags in HIST below; center = tag whose design is the TR center/anchor."""
import numpy as np, sys, json
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
from fit import load, fit_affine
from design_gen import PA, PB, PS
HIST=json.load(open('hist.json'))   # list of [Efile, rdfile] in chronological order
center,mu,delta,outtag=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
tl=float(sys.argv[5]) if len(sys.argv)>5 else 60
ebox=1.5; sumbox=3.0
X,Y=load(); L0,A=fit_affine(X,Y)
obs=[]
for Ef,rf in HIST:
    E=np.load(Ef); obs.append((E[PA]+E[PB], np.array([o['logits'] for o in json.load(open(rf))['outputs']])))
# per-pair Jacobians: ridge LS on secants from center to every other observation, prior A
ci=[h[0] for h in HIST].index(center)
lam=float(sys.argv[6]) if len(sys.argv)>6 else 5.0
J=np.repeat(A[None],55,0).copy()
for k in range(55):
    DX=[];DY=[]
    for t in range(len(obs)):
        if t==ci: continue
        dx=obs[t][0][k]-obs[ci][0][k]; dy=obs[t][1][k]-obs[ci][1][k]
        nn=np.linalg.norm(dx)
        if nn<1e-6: continue
        w=1.0/(1.0+nn/2.0)   # nearer observations count more
        DX.append(dx*w); DY.append(dy*w)
    if DX:
        DX=np.array(DX); DY=np.array(DY)
        M=DX.T@DX+lam*np.eye(32)   # min ||DY - DX J^T||^2 + lam||J-A||^2
        J[k]=np.linalg.solve(M,DX.T@DY+lam*A.T).T
E0=np.load(center); X0,Yr=obs[ci]
n=32; NE=320; NV=NE+55; W=np.where(PA==PB,1.0,2.0); Mbig=60.0
R=lil_matrix((55*18+55*n*2,NV)); lo=[]; hi=[]; r=0
for k in range(55):
    a,b,s=PA[k],PB[k],PS[k]
    for c in range(19):
        if c==s: continue
        g=J[k,s]-J[k,c]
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
res=milp(c,constraints=LinearConstraint(R.tocsr(),lo,hi),integrality=integ,
         bounds=Bounds(np.r_[lb,np.zeros(55)],np.r_[ub,np.ones(55)]),options={'time_limit':tl,'disp':False})
z=np.round(res.x[NE:]); E=res.x[:NE].reshape(10,32)
cur=(Yr.argmax(1)==PS)
print('center real',(W*cur).sum(),'-> model predicts',(W*z).sum(),'| drop',int((W*(cur&(z<.5))).sum()),'gain',int((W*(~cur&(z>.5))).sum()))
np.save(outtag+'.npy',E)
json.dump((E[PA]+E[PB]).clip(-3,3).tolist(),open(outtag+'.json','w'))
