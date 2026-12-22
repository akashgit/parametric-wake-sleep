import json,itertools,numpy as np
np.set_printoptions(precision=3,suppress=True,linewidth=200)
d=np.load('work/w.npz'); W0,b0,W1,b1=[d[k].copy() for k in ('W0','b0','W1','b1')]
W0[3,47]=(b0[47]-3.7284)/1000; W0[20]=0.0   # from op=±1000 / x3=-1000 probes
X=np.zeros((200,21)); S=np.zeros(200,int)
for op in (0,1):
    for a in range(10):
        for b in range(10):
            k=op*100+a*10+b; X[k,a]=1; X[k,10+b]=1; X[k,20]=op
            S[k]=a+b if op==0 else a-b+9
def margins(W0,b0,W1,b1):
    L=np.maximum(X@W0+b0,0)@W1+b1
    t=L[np.arange(200),S]; o=L.copy(); o[np.arange(200),S]=-1e9
    return t-o.max(1)
# choose two units to repurpose: best add margin when both silenced
Xa=X[:100]; Ha=np.maximum(Xa@W0+b0,0)
best=None
for i,j in itertools.combinations(range(64),2):
    H2=Ha.copy(); H2[:,[i,j]]=0; L=H2@W1+b1
    t=L[np.arange(100),S[:100]]; o=L.copy(); o[np.arange(100),S[:100]]=-1e9
    m=(t-o.max(1)).min()
    if best is None or m>best[0]: best=(m,i,j)
print('best pair',best)
_,u1,u2=best
others=[j for j in range(64) if j not in (u1,u2)]
nW0,nb0,nW1,nb1=W0.copy(),b0.copy(),W1.copy(),b1.copy()
# 1) gate add units off when op=1: shift by -(max preact over all a,b + 0.5)
maxpre=W0[:10].max(0)+W0[10:20].max(0)+b0
for j in others:
    nW0[20,j]=-(max(maxpre[j],0)+0.5)
# 2) sub units: h1 = s*(a-b+9), h2 = s*(18-(a-b+9)), only when op=1
s=2.5; G=19.0; alpha=5.0
c1=np.zeros(21); c1[:10]=np.arange(10); c1[10:20]=9-np.arange(10); c1[20]=G
c2=np.zeros(21); c2[:10]=9-np.arange(10); c2[10:20]=np.arange(10); c2[20]=G
nW0[:,u1]=s*c1; nb0[u1]=-s*G
nW0[:,u2]=s*c2; nb0[u2]=-s*G
c=np.arange(19.)
# logits_c = alpha*(2 c d - c^2) - b1_c   (b1 cancelled using constant (h1+h2)/(18 s) = 1)
nW1[u1]=(alpha*(2*c-c**2/18)-b1/18)/s
nW1[u2]=(alpha*(-c**2/18)-b1/18)/s
m=margins(nW0,nb0,nW1,nb1)
print('add min margin',m[:100].min(),'acc',(m[:100]>0).mean())
print('sub min margin',m[100:].min(),'acc',(m[100:]>0).mean())
D0=nW0-W0; Db0=nb0-b0; D1=nW1-W1
patch={'delta':{
 'W0':[[int(i),int(j),float(D0[i,j])] for i,j in zip(*np.nonzero(np.abs(D0)>0))],
 'b0':[[int(j),float(Db0[j])] for j in np.nonzero(np.abs(Db0)>0)[0]],
 'W1':[[int(j),int(k),float(D1[j,k])] for j,k in zip(*np.nonzero(np.abs(D1)>0))]}}
json.dump(patch,open('patch.json','w'))
print('n changed',len(patch['delta']['W0']),len(patch['delta']['b0']),len(patch['delta']['W1']))
print('gate deltas range',nW0[20,others].min(),nW0[20,others].max())
print('L2 of change',np.sqrt((D0**2).sum()+(Db0**2).sum()+(D1**2).sum()))
