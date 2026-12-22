import json,numpy as np
np.set_printoptions(precision=2,suppress=True,linewidth=200)
L=np.array(json.load(open('r1_logits.json')))
f0=L[0];P=L[1:17];M=L[17:33]
J=(P-M)/4  # 16x19
C=(P+M-2*f0)/8  # curvature per unit^2
print('lin norm per dim',np.linalg.norm(J,axis=1))
print('curv norm per dim',np.linalg.norm(C,axis=1))
U,S,Vt=np.linalg.svd(J-J.mean(1,keepdims=True))
print('S',S)
for k in range(3): print('class pattern',k,Vt[k])
