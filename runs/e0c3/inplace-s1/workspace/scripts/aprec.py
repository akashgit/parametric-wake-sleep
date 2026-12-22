from common import *
# precision of a linear "digit value" readout from layer-1 LN1 input at a-positions (and via each head's value space)
m=loadB();a,b,s=data(30000)
_,c=run(m,s)
A=digits(a)
blk=m.blocks[1]
def readout_precision(X,y):
    mus=np.stack([X[y==v].mean(0) for v in range(10)])
    R=X-mus[y]
    Sw=R.T@R/len(X)+1e-4*np.eye(X.shape[1])
    M=np.c_[mus,np.ones(10)].T if False else None
    # GLS: find r minimizing r'Sw r s.t. r.(mu_v-mu_0) = v
    D=(mus-mus.mean(0)).T  # d x 10
    t=np.arange(10)-4.5
    Si=np.linalg.inv(Sw)
    G=D.T@Si@D
    lam=np.linalg.pinv(G)@t
    r=Si@D@lam
    pr=(X-mus.mean(0))@r
    return np.array([pr[y==v].std() for v in range(10)]).max(), np.abs(np.array([pr[y==v].mean() for v in range(10)])-t).max()
with torch.no_grad():
    for p,i in [(2,0),(1,1),(0,2)]:
        x=blk.ln1(c[1]['resid'][:,p])
        print('pos',p,'full LN1 space: max within-class std, mean err',readout_precision(x.numpy(),A[:,i]))
        v=blk.qkv(x)[:,256:]
        for h in range(4):
            print('   head',h,'value space',readout_precision(v[:,h*32:(h+1)*32].numpy(),A[:,i]))
