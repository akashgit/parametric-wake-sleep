import json,numpy as np,sys
o=json.load(open('r1.json'))['outputs'];L=np.array([x['logits'] for x in o])
f0=L[0];J=((L[1::2]-L[2::2])/2).T  # 19x32
k=float(sys.argv[1])
c=np.arange(19)-9
beta=k*c; alpha=-k*c**2/2
Jp=np.linalg.pinv(J)
v=Jp@beta; c0=Jp@(alpha-alpha.mean()-(f0-f0.mean()))
print('k',k,'|v|',np.linalg.norm(v),'max',abs(v).max(),'|c0|',np.linalg.norm(c0),abs(c0).max())
X=[(c0+(s-9)*v).tolist() for s in range(19)]
json.dump(X,open('p2.json','w'))
np.save('design.npy',np.stack([v,c0]))
