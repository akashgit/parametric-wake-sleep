import json,numpy as np
# Hypothesis: u_c (class-c gradient at origin, centered) ~ mean over ordered pairs a+b=c of (E[a]+E[b]) + d
L1=np.array([x['logits'] for x in json.load(open('r1.json'))['outputs']])
L3=np.array([x['logits'] for x in json.load(open('r3.json'))['outputs']])
J=((L1[1::2]-L1[2::2])/2+(L3[0::2]-L3[1::2])/6).T/2
U=J-J.mean(0)
M=np.zeros((19,11))   # coefficients on E[0..9], d
for c in range(19):
    prs=[(a,c-a) for a in range(10) if 0<=c-a<=9]
    for a,b in prs: M[c,a]+=1/len(prs); M[c,b]+=1/len(prs)
    M[c,10]=1
X,res,rk,sv=np.linalg.lstsq(M,U,rcond=None)
R=U-M@X
print('rank',rk,'rel residual',np.linalg.norm(R)/np.linalg.norm(U))
# null comparison: random permutation of class labels
rng=np.random.default_rng(0);rr=[]
for t in range(200):
    P=U[rng.permutation(19)]
    Xp=np.linalg.lstsq(M,P,rcond=None)[0]; rr.append(np.linalg.norm(P-M@Xp)/np.linalg.norm(P))
print('null rel residual mean/min',np.mean(rr),np.min(rr))
np.save('Estar.npy',X[:10])
