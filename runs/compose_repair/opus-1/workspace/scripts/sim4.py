import json, numpy as np, torch, pickle
c=np.load('cache3.npz'); top,thk=c['top'],c['thk']; seg=pickle.load(open('seg3.pkl','rb')); H=np.load('allH3.npy').astype(np.float32)
old=torch.load('/home/USER/wsp/agent/loopexit_D.pt'); u=old['A']['u'].numpy()
uh=H@u; SUB=4
def grab(kinds,test): return np.concatenate([H[a:b] for k,t,a,b in seg if k in kinds and t==test])
Hh=grab('EM',False); Hl=grab('LN',False)
dd=Hl.mean(0)-Hh.mean(0)
C=np.cov(Hh[::4].T)+np.cov(Hl[::4].T); lam=np.trace(C)/1024
dirs={'A_old':old['A']['dir'].numpy(),'B_old':old['B']['dir'].numpy()}
for r in [1.0,0.3,0.1,0.03]:
    v=np.linalg.solve(C+r*lam*np.eye(1024),dd); dirs[f'lda{r}']=v/np.linalg.norm(v)
def pclose(lt):
    allv=np.concatenate([top,lt[:,None]],1); srt=-np.sort(-allv,1)[:,:20]
    inK=lt>=srt[:,19]; pr=np.exp(srt-srt[:,:1]); Z=pr.sum(1); pr/=Z[:,None]; cum=np.cumsum(pr,1)
    pt=np.exp(lt-srt[:,0])/Z; before=(pr*(srt>lt[:,None])).sum(1); keep=inK&(before<0.95)
    km=np.where(cum-pr<0.95,pr,0).sum(1); return np.where(keep,pt/np.maximum(km,1e-9),0)
def report(name,dv,cc,alpha):
    s=H@dv-cc*uh; pc=pclose(thk+alpha*s/0.6); out=[]
    for test in [False,True]:
        r={}
        for k in 'EMLNXC':
            ss=[pc[a:b] for kk,t,a,b in seg if kk==k and t==test]
            if k=='C': r[k]=np.mean([x[0] for x in ss])
            else:
                haz=np.array([x.sum()*SUB for x in ss]); r[k]=(1000*haz.sum()/sum(len(x)*SUB for x in ss), np.mean(1-np.exp(-haz)))
        out.append(f"{'TEST' if test else 'fit'}: E {r['E'][0]:.3f} M {r['M'][0]:.3f} | L {r['L'][0]:.2f}({r['L'][1]:.2f}) N {r['N'][0]:.2f}({r['N'][1]:.2f}) X {r['X'][0]:.2f} | nat {r['C']:.2f}")
    print(f"{name:8s} c={cc:6.2f} a={alpha:4} "+' || '.join(out))
report('plain',dirs['A_old'],0,0)
report('A_old',dirs['A_old'],old['A']['c'],old['A']['alpha'])
report('B_old',dirs['B_old'],old['B']['c'],old['B']['alpha'])
Cl=grab('C',False)
for name,dv in dirs.items():
    cs=(Cl@dv)/(Cl@u)
    for q in [60,75,90]:
        cc=np.percentile(cs,q)
        for alpha in [0.5,0.75,1.0,1.25]: report(name,dv,cc,alpha)
np.savez('dirs4.npz',**dirs)
