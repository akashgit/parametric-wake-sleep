import json,numpy as np,sys
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
# LP over full embedding table E (10x32): for every pair a<=b, argmax(f0 + J(E[a]+E[b]) + corr_ab) = a+b
# usage: lpE.py [corr.npy] ; corr.npy is a dict-like array (10,10,19) of logit corrections
L1=np.array([x['logits'] for x in json.load(open('r1.json'))['outputs']])
L3=np.array([x['logits'] for x in json.load(open('r3.json'))['outputs']])
f0=L1[0]
J=((L3[0::2]-L3[1::2])/6).T
corr=np.load(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1]!='-' else np.zeros((10,10,19))
mcap=float(sys.argv[2]) if len(sys.argv)>2 else 10
E0=np.load(sys.argv[3]) if len(sys.argv)>3 else None   # trust region center
tr=float(sys.argv[4]) if len(sys.argv)>4 else None
pairs=[(a,b) for a in range(10) for b in range(a,10)]
nv=320+1
rows=[];b=[]
A=lil_matrix((len(pairs)*18+len(pairs)*64,nv))
r=0
for (a,bb) in pairs:
    s=a+bb
    for c in range(19):
        if c==s: continue
        g=J[s]-J[c]
        # -(g.(E[a]+E[bb])) + m <= f0_s-f0_c + corr_s - corr_c
        for i in range(32):
            A[r,a*32+i]-=g[i]; A[r,bb*32+i]-=g[i]
        A[r,320]=1
        b.append(f0[s]-f0[c]+corr[a,bb,s]-corr[a,bb,c]); r+=1
    for i in range(32):
        for sg in (1,-1):
            A[r,a*32+i]+=sg; A[r,bb*32+i]+=sg; b.append(2.95); r+=1
cost=np.zeros(nv); cost[320]=-1
bounds=[(-2.95,2.95)]*320+[(None,mcap)]
if E0 is not None:
    bounds=[(max(-2.95,E0.ravel()[k]-tr),min(2.95,E0.ravel()[k]+tr)) for k in range(320)]+[(None,mcap)]
res=linprog(cost,A_ub=A.tocsr(),b_ub=np.array(b),bounds=bounds,method='highs')
E=res.x[:320].reshape(10,32)
print(res.status,'margin',res.x[320],'max|E|',abs(E).max())
np.save('E.npy',E)
pts=[(E[a]+E[bb]).tolist() for (a,bb) in pairs]
json.dump(pts,open('ptsE.json','w'))
json.dump({'embed':E.tolist()},open('answer.json','w'))
