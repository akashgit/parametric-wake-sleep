import numpy as np, torch, pickle
seg=pickle.load(open('seg3.pkl','rb')); H=np.load('allH3.npy').astype(np.float32)
old=torch.load('/home/USER/wsp/agent/loopexit_D.pt'); u=old['A']['u'].numpy()
dirs=np.load('dirs4.npz'); dv=dirs['lda1.0']
Cl=np.concatenate([H[a:b] for k,t,a,b in seg if k=='C' and not t])
cs=(Cl@dv)/(Cl@u)
for name,q,alpha in [('C',60,0.75),('E',75,1.0)]:
    old[name]={'dir':torch.tensor(dv,dtype=torch.float32),'u':torch.tensor(u,dtype=torch.float32),'c':float(np.percentile(cs,q)),'alpha':alpha}
    print(name,old[name]['c'],alpha)
torch.save(old,'/home/USER/wsp/agent/loopexit_D.pt')
