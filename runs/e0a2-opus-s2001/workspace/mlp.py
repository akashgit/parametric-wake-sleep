"""Fit hypothesis model B(x) = W2 tanh(W1 x + b1) + b2 to all probe data (numpy Adam)."""
import numpy as np, sys
from fit import load
def init(H,rng,s=0.3):
    return dict(W1=rng.normal(size=(H,32))*s,b1=np.zeros(H),W2=rng.normal(size=(19,H))*0.3,b2=np.zeros(19))
def fwd(p,X,act='tanh'):
    Z=X@p['W1'].T+p['b1']
    h=np.tanh(Z) if act=='tanh' else np.maximum(Z,0)
    return h@p['W2'].T+p['b2'],Z,h
def train(X,Y,H,act='tanh',steps=6000,lr=3e-3,wd=1e-4,seed=0,p=None):
    rng=np.random.default_rng(seed); p=p or init(H,rng)
    m={k:np.zeros_like(v) for k,v in p.items()}; v2={k:np.zeros_like(v) for k,v in p.items()}
    N=len(X)
    for t in range(1,steps+1):
        out,Z,h=fwd(p,X,act)
        G=2*(out-Y)/N/19
        g={}
        g['W2']=G.T@h+wd*p['W2']; g['b2']=G.sum(0)
        dh=G@p['W2']
        dZ=dh*(1-h**2) if act=='tanh' else dh*(Z>0)
        g['W1']=dZ.T@X+wd*p['W1']; g['b1']=dZ.sum(0)
        for k in p:
            m[k]=0.9*m[k]+0.1*g[k]; v2[k]=0.999*v2[k]+0.001*g[k]**2
            p[k]-=lr*(m[k]/(1-0.9**t))/(np.sqrt(v2[k]/(1-0.999**t))+1e-8)
    return p
def rms(p,X,Y,act='tanh'): return np.sqrt(((fwd(p,X,act)[0]-Y)**2).mean())
if __name__=='__main__':
    X,Y=load(); N=len(X)
    rng=np.random.default_rng(0); idx=rng.permutation(N); te=idx[:50]; tr=idx[50:]
    for act in ['tanh','relu']:
        for H in [8,16,32,64]:
            p=train(X[tr],Y[tr],H,act)
            o=fwd(p,X[te],act)[0]
            print(act,H,'train',rms(p,X[tr],Y[tr],act).round(3),'test',rms(p,X[te],Y[te],act).round(3),'test argmax acc',(o.argmax(1)==Y[te].argmax(1)).mean())
