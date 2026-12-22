import numpy as np
d=np.load('B.npz'); W0,b0,W1,b1=[d[k] for k in ['W0','b0','W1','b1']]
H=np.maximum(W0[:10,None,:]+W0[None,10:20,:]+b0,0)   # [a,b,unit]
A,Bm=np.meshgrid(range(10),range(10),indexing='ij'); S=A+Bm
def chk(name,j,cond): print(name, j, 'fires==cond on all 100:', np.array_equal(H[:,:,j]>0.05,cond))
chk('a odd & b odd',9,(A%2==1)&(Bm%2==1))
chk('a even & b even',58,(A%2==0)&(Bm%2==0))
chk('a odd & b even',12,(A%2==1)&(Bm%2==0))
chk('a even & b odd',21,(A%2==0)&(Bm%2==1))
for j in [6,10,16,32,36,22,42,62]:
    v=[H[:,:,j][S==s].mean() for s in range(19)]
    print(j,'corr with a+b %.3f'%np.corrcoef(H[:,:,j].ravel(),S.ravel())[0,1], 'mean by sum',np.round(v,2))
    print('   zero for sums', [s for s in range(19) if H[:,:,j][S==s].max()<0.05])
sym=[np.corrcoef(W0[:10,j],W0[10:20,j])[0,1] for j in range(64)]
print('units with ua~ub (corr>0.8):',sum(c>0.8 for c in sym),' ua~-ub (corr<-0.8):',sum(c<-0.8 for c in sym))
# W1 readout of monotone units
for j in [10,32,22]: print(j,'W1 row',np.round(W1[j],1))
