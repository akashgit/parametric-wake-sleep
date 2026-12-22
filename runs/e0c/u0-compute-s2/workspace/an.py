import numpy as np;d=np.load('B.npz')
W0,b0,W1,b1=d['W0'],d['b0'],d['W1'],d['b1']
X=[];Y=[];D=[]
for a in range(10):
  for b in range(10):
    x=np.zeros(21);x[a]=1;x[10+b]=1;X.append(x);Y.append(a+b);D.append(a-b+9)
X=np.array(X);Y=np.array(Y);D=np.array(D)
H=np.maximum(X@W0+b0,0);L=H@W1+b1
def marg(L,Y):
  t=L[np.arange(len(Y)),Y];o=L.copy();o[np.arange(len(Y)),Y]=-1e9;return (t-o.max(1))
print('base min margin',marg(L,Y).min())
res=[]
for j in range(64):
  Lj=L-np.outer(H[:,j],W1[j]);res.append((round(marg(Lj,Y).min(),2),j, round(np.abs(H[:,j][:,None]*W1[j]).max(),2)))
res.sort(reverse=True);print(res)
print('junk', (L.max(1)-L[np.arange(100),D]).max())
print('logit range', L.min(), L.max())
