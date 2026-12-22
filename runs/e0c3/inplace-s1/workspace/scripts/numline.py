from common import *
m=loadB()
E=m.tok.weight.detach().numpy()[:10]
Ec=E-E.mean(0)
U,S,Vt=np.linalg.svd(Ec,full_matrices=False)
print('tok sv',S.round(2))
print('PC coords\n',(Ec@Vt[:3].T).round(2))
a,b,s=data(20000)
_,c=run(m,s)
F=feats(a,b)
def numline(X,y):
    # direction from class means: regress class means on value (statistics only)
    mus=np.stack([X[y==v].mean(0) for v in range(10)])
    vals=np.arange(10)-4.5
    w=(vals@ (mus-mus.mean(0)))  # direction of linear trend of class means
    w/=np.linalg.norm(w)
    proj=X@w
    pm=np.array([proj[y==v].mean() for v in range(10)]);ps=np.array([proj[y==v].std() for v in range(10)])
    return pm.round(2),ps.max().round(2),np.corrcoef(pm,np.arange(10))[0,1].round(3)
for p,keys in [(7,['a0','b0']),(8,['a1','b1','a0','b0']),(9,['a1','b1']),(6,['a0','b0']),(5,['a1','b1']),(4,['a2','b2'])]:
    X=c[1]['resid'][:,p].numpy()
    for k in keys:
        print(p,k,numline(X,F[k]))
