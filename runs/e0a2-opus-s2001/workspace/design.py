import json,numpy as np
d=json.load(open('r1.json'))
L=np.array([o['logits'] for o in d['outputs']])
L0=L[0]; A=((L[1::2]-L[2::2])/6).T   # 19x32 jacobian
c=np.arange(19.)
def solve(target):
    M=np.hstack([A,np.ones((19,1))])
    sol=np.linalg.lstsq(M,target,rcond=None)[0]
    return sol[:32]
for k in [0.1,0.2,0.3,0.5]:
    v=solve(k*c); p=solve(-k*c**2/2 - L0)
    E=np.array([p/2+a*v for a in range(10)])
    print(k,'max abs E',abs(E).max().round(2),'|v|',np.linalg.norm(v).round(2),'|p|',np.linalg.norm(p).round(2))
