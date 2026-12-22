import numpy as np
from data import load
# surrogate: logits = W2 act(W1 N(x) + b1) + b2 + A N(x) ; trained offline on probe data
def N(X,r0=4.0):
    r=np.linalg.norm(X,axis=-1,keepdims=True); return X/np.sqrt(1+(r/r0)**2)
class Surr:
    def __init__(s,H=32,seed=0,act='tanh'):
        g=np.random.default_rng(seed)
        s.p={'W1':g.normal(size=(32,H))*0.3,'b1':np.zeros(H),'W2':g.normal(size=(H,19))*0.1,'b2':np.zeros(19),'A':np.zeros((32,19))}
        s.act=act
    def fwd(s,X):
        Z=N(X); Hh=np.tanh(Z@s.p['W1']+s.p['b1'])
        return Hh@s.p['W2']+s.p['b2']+Z@s.p['A'],(Z,Hh)
    def fit(s,X,Y,steps=4000,lr=0.01,wd=1e-3):
        m={k:0*v for k,v in s.p.items()}; v2={k:0*v for k,v in s.p.items()}
        for t in range(1,steps+1):
            P,(Z,Hh)=s.fwd(X); G=2*(P-Y)/len(X)
            gr={'W2':Hh.T@G,'b2':G.sum(0),'A':Z.T@G}
            GH=G@s.p['W2'].T*(1-Hh**2)
            gr['W1']=Z.T@GH; gr['b1']=GH.sum(0)
            for k in s.p:
                gk=gr[k]+wd*s.p[k]
                m[k]=0.9*m[k]+0.1*gk; v2[k]=0.999*v2[k]+0.001*gk**2
                s.p[k]-=lr*(m[k]/(1-0.9**t))/(np.sqrt(v2[k]/(1-0.999**t))+1e-8)
        return s
if __name__=='__main__':
    X,Y=load(); rng=np.random.default_rng(0); idx=rng.permutation(len(X)); te=idx[:60]; tr=idx[60:]
    for H in [8,16,32,64]:
      for wd in [1e-3,1e-2]:
        S=Surr(H).fit(X[tr],Y[tr],wd=wd); P,_=S.fwd(X[te])
        err=np.linalg.norm(P-Y[te])/np.linalg.norm(Y[te]-Y[te].mean(0))
        print(H,wd,'rel err',round(err,3),'acc',(P.argmax(1)==Y[te].argmax(1)).mean())
