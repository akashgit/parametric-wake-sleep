import numpy as np
d=np.load('B.npz');W0,b0,W1,b1=d['W0'],d['b0'],d['W1'],d['b1']
A=W0[:10];B=W0[10:20]
P=A[:,None,:]+B[None,:,:]+b0
S=np.add.outer(range(10),range(10))
ratio=np.array([np.mean([P[S==s,j].std() for s in range(19)])/P[:,:,j].std() for j in range(64)])
ramp=np.where(ratio<0.35)[0]; per=np.where(ratio>=0.35)[0]
print('ramp',ramp,len(ramp))
H=np.maximum(P,0).reshape(100,64); y=S.reshape(-1)
def acc(mask):
    L=(H*mask)@W1+b1
    c=L[np.arange(100),y]; L2=L.copy(); L2[np.arange(100),y]=-1e9
    return (L.argmax(1)==y).mean(), (c-L2.max(1)).min()
for name,u in [('all',np.arange(64)),('ramp',ramp),('per',per)]:
    m=np.zeros(64); m[u]=1; print(name,acc(m))
