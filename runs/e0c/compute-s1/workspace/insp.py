import numpy as np
d=np.load('B.npz'); W0,b0,W1,b1=[d[k] for k in ['W0','b0','W1','b1']]
np.set_printoptions(precision=2,suppress=True,linewidth=200)
X=[];Y=[]
for a in range(10):
  for b in range(10):
    x=np.zeros(21);x[a]=1;x[10+b]=1;X.append(x);Y.append(a+b)
X=np.array(X);Y=np.array(Y)
H=np.maximum(X@W0+b0,0);L=H@W1+b1
print('acc',(L.argmax(1)==Y).mean())
s=np.sort(L,1);print('min margin',(s[:,-1]-s[:,-2]).min())
print('op row',W0[20])
print('dead',np.where(H.max(0)==0)[0])
for j in range(64):
  A=H[:,j].reshape(10,10)
  devs=[np.ptp([A[a,s-a] for a in range(10) if 0<=s-a<10]) for s in range(19)]
  print(j,'max %.2f'%A.max(),'dev|sum %.2f'%max(devs),'ua',W0[:10,j].round(1),'ub',W0[10:20,j].round(1),'b0 %.2f'%b0[j])
