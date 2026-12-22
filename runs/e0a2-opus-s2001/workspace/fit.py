import json,numpy as np,glob
def load(files=None):
    files=files or sorted(glob.glob('r*.json'))
    X=[];Y=[]
    for f in files:
        d=json.load(open(f))
        X+=d['vecs']; Y+=[o['logits'] for o in d['outputs']]
    return np.array(X),np.array(Y)
def fit_affine(X,Y,ridge=1e-3):
    M=np.hstack([X,np.ones((len(X),1))])
    W=np.linalg.solve(M.T@M+ridge*np.eye(33),M.T@Y)
    return W[-1],W[:32].T   # L0 (19), A (19x32)
if __name__=='__main__':
    X,Y=load()
    L0,A=fit_affine(X,Y)
    P=L0+X@A.T
    R=Y-P
    print('N',len(X),'rms resid',np.sqrt((R**2).mean()).round(3),'rms Y',np.sqrt(((Y-Y.mean(0))**2).mean()).round(3))
    print('argmax agree',(P.argmax(1)==Y.argmax(1)).mean())
    nrm=np.linalg.norm(X,axis=1)
    for lo,hi in [(0,4),(4,10),(10,20)]:
        m=(nrm>=lo)&(nrm<hi); print(lo,hi,m.sum(),np.sqrt((R[m]**2).mean()).round(3))
