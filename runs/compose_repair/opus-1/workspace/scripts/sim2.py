import json, numpy as np
meta=json.load(open('read_meta1.json'))
z=np.load('read_D1.npz'); H=z['L23'].astype(np.float32); lens=z['lens']; off=np.concatenate([[0],np.cumsum(lens)])
D=np.load('dirs_D.npz'); c=np.load('sim_cache.npz'); top,thk,allpos,u=c['top'],c['thk'],c['allpos'],c['u']
import torch
p=torch.load('/home/USER/wsp/compose/probe_v3.pt'); d0=p['d'].float().numpy()
rng=np.random.default_rng(0); half=rng.random(len(meta))<0.5
SUB=3
def pos(j):
    mt=meta[j]; pl=mt['plen']
    if mt['kind']=='close': return np.arange(pl+100,mt['close_pos']-50,SUB)
    if mt['kind']=='healthy': return np.arange(pl+100,lens[j],SUB)
    return np.arange(pl+200,lens[j],SUB)
seg=[]; a=0
for j,mt in enumerate(meta):
    n=len(pos(j)); seg.append((j,'H' if mt['kind']!='loop' else 'L',a,a+n)); a+=n
    if mt['kind']=='close': seg.append((j,'C',a,a+1)); a+=1
assert a==len(allpos)
hh=H[allpos]; uh=hh@u
def pclose(lt):
    allv=np.concatenate([top,lt[:,None]],1); srt=-np.sort(-allv,1)[:,:20]
    inK=lt>=srt[:,19]; pr=np.exp(srt-srt[:,:1]); Z=pr.sum(1); pr/=Z[:,None]; cum=np.cumsum(pr,1)
    pt=np.exp(lt-srt[:,0])/Z; before=(pr*(srt>lt[:,None])).sum(1); keep=inK&(before<0.95)
    km=np.where(cum-pr<0.95,pr,0).sum(1); return np.where(keep,pt/np.maximum(km,1e-9),0)
def report(name,dv,cc,alpha):
    s=hh@dv-cc*uh; pc=pclose(thk+alpha*s/0.6); out=[]
    for split in [True,False]:
        r={}
        for k in 'HLC':
            ss=[pc[a:b] for j,kk,a,b in seg if kk==k and half[j]==split]
            if k=='C': r[k]=np.mean([x[0] for x in ss])
            else:
                haz=np.array([x.sum()*SUB for x in ss]); nt=np.array([len(x)*SUB for x in ss]); r[k]=(np.mean(1-np.exp(-haz)),1000*haz.sum()/nt.sum())
        out.append(f"{'fit' if split else 'test'}: H/win={r['H'][0]:.3f} ({r['H'][1]:.3f}/1k) L/win={r['L'][0]:.3f} ({r['L'][1]:.2f}/1k) natP={r['C']:.3f}")
    print(f"{name:4s} c={cc:6.2f} a={alpha:4}  "+'  '.join(out))
report('plain',d0,0,0)
for name,dv in [('d0',d0),('d1',D['d1']),('d2',D['d2']),('d3',D['d3'])]:
    cs=np.array([(hh[a]@dv)/uh[a] for j,k,a,b in seg if k=='C' and half[j]])
    for q in [50,75,90]:
        cc=np.percentile(cs,q)
        for alpha in [0.5,1,2,3]: report(name,dv,cc,alpha)
