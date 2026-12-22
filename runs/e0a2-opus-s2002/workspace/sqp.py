import json,numpy as np,sys
from scipy.optimize import linprog
# SQP step on arithmetic line x_s = c0 + s v.
# model: logits_s(x) = meas_s + J_s (x - xcur_s), J_s interpolated from anchors J_<k>.npy
# usage: sqp.py cur_design.npy cur_meas.json trust anchors(e.g. 0,9,18) out_design.npy
v,c0=np.load(sys.argv[1]); meas=np.array([o['logits'] for o in json.load(open(sys.argv[2]))['outputs']])
tr=float(sys.argv[3]); anc=[int(t) for t in sys.argv[4].split(',')]; out=sys.argv[5]
Ja={k:np.load(f'J_{k}.npy') for k in anc}
def Js(s):
    ks=sorted(anc)
    if s<=ks[0]: return Ja[ks[0]]
    if s>=ks[-1]: return Ja[ks[-1]]
    for lo,hi in zip(ks,ks[1:]):
        if lo<=s<=hi:
            w=(s-lo)/(hi-lo); return (1-w)*Ja[lo]+w*Ja[hi]
xc=np.array([np.clip(c0+s*v,-2.9999,2.9999) for s in range(19)])
# variables: dc0(32), dv(32), m
A=[];b=[]
for s in range(19):
    J=Js(s)
    for c in range(19):
        if c==s: continue
        g=J[s]-J[c]
        row=np.zeros(65); row[:32]=-g; row[32:64]=-s*g; row[64]=1
        # new x_s = c0+dc0 + s(v+dv); delta from xc_s = (c0+s v - xc_s) + dc0 + s dv
        off=(c0+s*v-xc[s])
        A.append(row); b.append(meas[s,s]-meas[s,c]+g@off)
    for i in range(32):
        for sg in (1,-1):
            row=np.zeros(65); row[i]=sg; row[32+i]=sg*s
            A.append(row); b.append(2.99-sg*(c0[i]+s*v[i]))     # box
            A.append(row.copy()); b.append(tr)                 # trust region on point move
cost=np.zeros(65); cost[64]=-1
res=linprog(cost,A_ub=np.array(A),b_ub=np.array(b),bounds=[(None,None)]*64+[(None,3)],method='highs')
d=res.x
nv=v+d[32:64]; nc=c0+d[:32]
print(res.status,'predicted margin',d[64])
np.save(out,np.stack([nv,nc]))
json.dump([np.clip(nc+s*nv,-2.9999,2.9999).tolist() for s in range(19)],open('pts.json','w'))
print('cur argmax',meas.argmax(1).tolist())
