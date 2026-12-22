import numpy as np
d=np.load('B.npz');W0,b0,W1,b1=d['W0'],d['b0'],d['W1'],d['b1']
A=W0[:10];B=W0[10:20]
P=A[:,None,:]+B[None,:,:]+b0
S=np.add.outer(range(10),range(10)); y=S.reshape(-1)
H=np.maximum(P,0).reshape(100,64)
def evalL(L):
    c=L[np.arange(100),y]; L2=L.copy(); L2[np.arange(100),y]=-1e9
    return (L.argmax(1)==y).mean(), round((c-L2.max(1)).min(),3)
# importance: variance of each unit's logit contribution (centered)
contrib=H[:,:,None]*W1[None]          # 100x64x19
imp=np.array([np.linalg.norm(contrib[:,j,:]-contrib[:,j,:].mean(0)) for j in range(64)])
order=np.argsort(-imp)
print('importance order',order)
print('imp',np.round(imp[order],2))
for K in [24,28,32,36,40]:
    keep=order[:K]; drop=order[K:]
    L=H[:,keep]@W1[keep]+b1
    Lm=L+(H[:,drop].mean(0)@W1[drop])
    print(K,'zero-ablate',evalL(L),'mean-ablate',evalL(Lm))
