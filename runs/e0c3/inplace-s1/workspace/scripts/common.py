import torch,numpy as np,sys
sys.path.insert(0,'/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-inplace-s1')
import model
ROOT='/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-inplace-s1/'
def loadB(): return model.load(ROOT+'B.pt')
torch.set_printoptions(precision=3,sci_mode=False,linewidth=200)
def data(n=20000,seed=0,op=10):
    rng=np.random.default_rng(seed);a=rng.integers(0,1000,n);b=rng.integers(0,1000,n)
    if op==11: a,b=np.maximum(a,b),np.minimum(a,b)
    return a,b,model.make(a,b,op)
def run(m,s):
    c=[]
    with torch.no_grad(): out=m(s[:,:11],cache=c)
    return out,c
def digits(x): return np.stack([x%10,x//10%10,x//100%10],1)
def r2(X,y):
    # linear decodability probe (diagnostic only, never used to set weights)
    X=np.c_[X,np.ones(len(X))];Y=np.eye(int(y.max())+1)[y]
    n=len(X)//2;W=np.linalg.lstsq(X[:n],Y[:n],rcond=None)[0]
    return ((X[n:]@W).argmax(1)==y[n:]).mean()
def pre_mlp0(m, idx):
    """residual after layer-0 attention (input to block-0 MLP)"""
    with torch.no_grad():
        x = m.tok(idx) + m.pos(torch.arange(idx.shape[1]))
        return x + m.blocks[0].attn(x)
def pre_attn1(m, idx):
    with torch.no_grad():
        x = m.tok(idx) + m.pos(torch.arange(idx.shape[1]))
        return m.blocks[0](x)
def pre_mlp1(m, idx):
    with torch.no_grad():
        x = m.tok(idx) + m.pos(torch.arange(idx.shape[1]))
        x = m.blocks[0](x)
        return x + m.blocks[1].attn(x)
def final_resid(m, idx):
    with torch.no_grad():
        x = m.tok(idx) + m.pos(torch.arange(idx.shape[1]))
        for b in m.blocks: x = b(x)
        return x
def normed(x):  # LayerNorm without affine
    mu = x.mean(-1, keepdim=True); var = ((x - mu) ** 2).mean(-1, keepdim=True)
    return (x - mu) / torch.sqrt(var + 1e-5)
def feats(a,b):
    A,Bd=digits(a),digits(b);S=a+b;C=digits(S)
    car=np.stack([(A[:,0]+Bd[:,0])>=10,(A[:,:2]@[1,10]+Bd[:,:2]@[1,10])>=100,S>=1000],1).astype(int)
    return {'a0':A[:,0],'a1':A[:,1],'a2':A[:,2],'b0':Bd[:,0],'b1':Bd[:,1],'b2':Bd[:,2],
     's0':(A[:,0]+Bd[:,0])%10,'s1':(A[:,1]+Bd[:,1])%10,'s2':(A[:,2]+Bd[:,2])%10,
     'k0':car[:,0],'k1':car[:,1],'k2':car[:,2],'c1':C[:,1],'c2':C[:,2]}
