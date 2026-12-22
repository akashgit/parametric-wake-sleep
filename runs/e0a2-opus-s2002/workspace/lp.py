import json,numpy as np,sys
from scipy.optimize import linprog
# LP: find c0,v so that argmax(f0 + J(c0+s v) + corr_s) = s for s=0..18, embeds within box
L1=np.array([x['logits'] for x in json.load(open('r1.json'))['outputs']])
L3=np.array([x['logits'] for x in json.load(open('r3.json'))['outputs']])
f0=L1[0]
J=((L3[0::2]-L3[1::2])/6).T   # 19x32
box=float(sys.argv[1]) if len(sys.argv)>1 else 3.0
corr=np.zeros((19,19))
if len(sys.argv)>2:  # previous design + measured logits -> residual correction
    prev=np.load(sys.argv[2]); meas=np.array([x['logits'] for x in json.load(open(sys.argv[3]))['outputs']])
    c0p,vp=prev[1],prev[0]
    for s in range(19):
        corr[s]=meas[s]-(f0+J@(c0p+s*vp))
    if len(sys.argv)>4:  # accumulate previous corrections
        corr=np.load(sys.argv[4])+corr  # not used by default
D=64
A=[];b=[]
for s in range(19):
    for c in range(19):
        if c==s: continue
        g=J[s]-J[c]
        row=np.zeros(D+1); row[:32]=-g; row[32:64]=-s*g; row[64]=1
        A.append(row); b.append((f0[s]-f0[c])+(corr[s,s]-corr[s,c]))
for a in range(10):
    for i in range(32):
        for sg in (1,-1):
            row=np.zeros(D+1); row[i]=sg*0.5; row[32+i]=sg*a
            A.append(row); b.append(box)
for s in range(19):
    for i in range(32):
        for sg in (1,-1):
            row=np.zeros(D+1); row[i]=sg; row[32+i]=sg*s
            A.append(row); b.append(3.0)
cost=np.zeros(D+1); cost[64]=-1
res=linprog(cost,A_ub=np.array(A),b_ub=np.array(b),bounds=[(None,None)]*64+[(None,5)])
c0=res.x[:32]; v=res.x[32:64]
print(res.status,'margin',res.x[64],'|v|',np.linalg.norm(v),'|c0|',np.linalg.norm(c0))
np.save('design.npy',np.stack([v,c0]))
json.dump([(c0+s*v).tolist() for s in range(19)],open('pts.json','w'))
E=np.array([c0/2+a*v for a in range(10)]); print('max abs embed',abs(E).max())
json.dump({'embed':E.tolist()},open('answer.json','w'))
