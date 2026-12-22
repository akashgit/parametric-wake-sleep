import numpy as np
from data import load
X,Y=load()
print('n',len(X))
rng=np.random.default_rng(0); idx=rng.permutation(len(X)); te=idx[:60]; tr=idx[60:]
def feat(X,r0,p=2):
    r=np.linalg.norm(X,axis=1,keepdims=True)
    lam=1/(1+(r/r0)**p)**(1/p) if r0>0 else 1
    return np.hstack([X*lam,np.ones((len(X),1))])
for r0 in [0,2,3,4,5,6,8,12]:
  for p in [2]:
    F=feat(X,r0,p)
    W=np.linalg.lstsq(F[tr],Y[tr],rcond=None)[0]
    P=F[te]@W
    err=np.linalg.norm(P-Y[te])/np.linalg.norm(Y[te]-Y[te].mean(0))
    acc=(P.argmax(1)==Y[te].argmax(1)).mean()
    print(r0,p,'rel err',round(err,3),'argmax acc',acc)
