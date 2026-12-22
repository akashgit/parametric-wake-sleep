import json, numpy as np, torch
torch.set_num_threads(32)
meta=json.load(open('read_meta1.json'))
p=torch.load('/home/USER/wsp/compose/probe_v3.pt'); d0,v=p['d'].float().numpy(),p['v'].float().numpy()
z=np.load('read_D1.npz'); H=z['L23'].astype(np.float32); lens=z['lens']; off=np.concatenate([[0],np.cumsum(lens)])
D=np.load('dirs_D.npz'); d2,d3=D['d2'],D['d3']
rng=np.random.default_rng(0); half=rng.random(len(meta))<0.5
from transformers import AutoModelForCausalLM
m=AutoModelForCausalLM.from_pretrained('Qwen/Qwen3.5-0.8B',dtype=torch.float32)
E=m.model.embed_tokens.weight.detach(); THK=248069
# min-variance constant direction u: u.h ~ 1
S=H[::20]; mu=S.mean(0); C=np.cov(S.T); u=np.linalg.solve(C+1e-3*np.trace(C)/1024*np.eye(1024),mu); u/= (u@mu)
print('u.h mean/std',(S@u).mean(),(S@u).std(),' v.h',(S@v).mean(),(S@v).std())
SUB=3
def pos(j):
    mt=meta[j]; pl=mt['plen']
    if mt['kind']=='close': return np.arange(pl+100,mt['close_pos']-50,SUB)
    if mt['kind']=='healthy': return np.arange(pl+100,lens[j],SUB)
    return np.arange(pl+200,lens[j],SUB)
items=[]
for j,mt in enumerate(meta):
    items.append((j,'H' if mt['kind']!='loop' else 'L',pos(j)))
    if mt['kind']=='close': items.append((j,'C',np.array([mt['close_pos']-1])))
allpos=np.concatenate([off[j]+ps for j,_,ps in items]); print('positions',len(allpos))
top=[]; thk=[]
for a in range(0,len(allpos),2048):
    h=torch.from_numpy(H[allpos[a:a+2048]]); L=(h@E.T)/0.6
    thk.append(L[:,THK].numpy().copy()); L[:,THK]=-1e9
    top.append(torch.topk(L,20,dim=1).values.numpy())
top=np.concatenate(top); thk=np.concatenate(thk)
np.savez('sim_cache.npz',top=top,thk=thk,allpos=allpos,u=u)
def pclose(lt):  # lt: THK logit/T ; top: other top20 ; apply top-k 20 then top-p .95
    allv=np.concatenate([top,lt[:,None]],1)
    srt=-np.sort(-allv,1)[:,:20]
    kth=srt[:,19]; inK=lt>=kth
    pr=np.exp(srt-srt[:,:1]); pr/=pr.sum(1,keepdims=True)
    cum=np.cumsum(pr,1)
    pt=np.exp(lt-srt[:,0])/np.exp(srt-srt[:,:1]).sum(1)
    # nucleus: token kept if cumulative prob before it < .95
    before=(pr*(srt>lt[:,None])).sum(1)
    keep=inK&(before<0.95)
    # renormalised prob within kept set
    kept_mass=np.where(cum-pr<0.95,pr,0).sum(1)
    return np.where(keep,pt/np.maximum(kept_mass,1e-9),0)
seg=[]; a=0
for j,k,ps in items: seg.append((j,k,a,a+len(ps))); a+=len(ps)
hh=H[allpos]
def report(name,dv,c,alpha):
    s=hh@dv-c*(hh@u); lt=thk+alpha*s/0.6
    pc=pclose(lt); res={}
    for split in [True,False]:
        r={}
        for k in 'HLC':
            ss=[pc[a:b] for j,kk,a,b in seg if kk==k and half[j]==split]
            if k=='C': r[k]=np.mean([x[0] for x in ss])
            else:
                haz=np.array([x.sum()*SUB for x in ss]); ntok=np.array([len(x)*SUB for x in ss])
                r[k]=(np.mean(1-np.exp(-haz)), 1000*haz.sum()/ntok.sum())
        res['fit' if split else 'test']=r
    print(f"{name:10s} c={c:7.2f} a={alpha}  "+'  '.join(f"{sp}: Hclose/win={r['H'][0]:.3f} (per1k {r['H'][1]:.3f}) Lclose/win={r['L'][0]:.3f} (per1k {r['L'][1]:.2f}) natP={r['C']:.3f}" for sp,r in res.items()))
report('plainD',d0,0,0)
for name,dv in [('d0',d0),('d2',d2),('d3',d3)]:
    fitH=np.concatenate([hh[a:b]@dv-0*(hh[a:b]@u) for j,k,a,b in seg if k=='H' and half[j]])
    sH=np.concatenate([(hh[a:b]@dv)/(hh[a:b]@u) for j,k,a,b in seg if k=='H' and half[j]])
    for q in [99,99.9,99.99]:
        c=np.percentile(sH,q)
        for alpha in [1,2,4]: report(name,dv,c,alpha)
