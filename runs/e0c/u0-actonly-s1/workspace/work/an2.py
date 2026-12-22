import json,numpy as np
np.set_printoptions(precision=3,suppress=True,linewidth=200)
d=np.load('work/w.npz'); W0,b0,W1,b1=d['W0'],d['b0'],d['W1'],d['b1']
X=np.zeros((100,21)); S=[]
for a in range(10):
    for b in range(10):
        X[a*10+b,a]=1; X[a*10+b,10+b]=1; S.append(a+b)
S=np.array(S)
H=np.maximum(X@W0+b0,0)
L=H@W1+b1
def marg(L):
    t=L[np.arange(100),S]; o=L.copy(); o[np.arange(100),S]=-1e9
    return (t-o.max(1))
print('base min margin',marg(L).min())
res=[]
for j in range(64):
    Hj=H.copy(); Hj[:,j]=0
    m1=marg(Hj@W1+b1).min()
    # mean compensation into b1 (reasoned: replace unit by its average)
    m2=marg(Hj@W1+b1+H[:,j].mean()*W1[j]).min()
    res.append((m1,m2,j))
for r in sorted(res,reverse=True)[:12]: print(r)
# near-duplicate units
C=np.corrcoef(H.T)
np.fill_diagonal(C,0)
i,j=np.unravel_index(np.abs(C).argmax(),C.shape); print('max corr',i,j,C[i,j])
print('b0',b0)
print('W1 norms',np.linalg.norm(W1,axis=1))
