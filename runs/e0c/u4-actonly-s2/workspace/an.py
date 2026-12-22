import json,numpy as np
o=json.load(open('out.json'))['outputs']
H=np.array([x['hidden'] for x in o]);L=np.array([x['logits'] for x in o])
A=np.repeat(np.arange(10),10);B=np.tile(np.arange(10),10)
H0,L0=H[:100],L[:100];H1,L1=H[100:200],L[100:200]
print('add acc',(L0.argmax(1)==A+B).mean())
s=np.sort(L0,1);print('add min margin',(s[:,-1]-s[:,-2]).min())
print('op1 argmax vs a+b',(L1.argmax(1)==A+B).mean(),'vs sub',(L1.argmax(1)==A-B+9).mean())
print('op1 per-input range max', (L1.max(1)-L1.min(1)).max(), 'abs max',np.abs(L1).max(), 'abs max op0',np.abs(L0).max())
print('h zero', H[200].round(2)); print('h op only',H[201].round(2))
print('L zero',L[200].round(2))
print('dead units op0',np.where(H0.max(0)<1e-3)[0])
S=A+B
vw=sum(H0[S==k].var(0).sum()*np.sum(S==k) for k in range(19))/100
print('within-sum var',vw,'total var',H0.var(0).sum())
print('op1-op0 hidden diff mean',np.abs(H1-H0).mean())
for j in range(64):
  if H0[:,j].max()>1e-3: print(j, np.corrcoef(H0[:,j],S)[0,1].round(2), np.corrcoef(H0[:,j],A-B)[0,1].round(2), H0[:,j].max().round(2), (H0[:,j]>1e-3).mean())
