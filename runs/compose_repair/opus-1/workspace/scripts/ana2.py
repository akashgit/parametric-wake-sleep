import json, numpy as np, torch
meta=json.load(open('read_meta1.json'))
p=torch.load('/home/USER/wsp/compose/probe_v3.pt'); d0,v,th0=p['d'].float().numpy(),p['v'].float().numpy(),float(p['theta'])
z=np.load('read_D1.npz'); H=z['L23'].astype(np.float32); lens=z['lens']; off=np.concatenate([[0],np.cumsum(lens)])
rng=np.random.default_rng(0)
idx=np.arange(len(meta)); half=rng.random(len(meta))<0.5   # True = fit split
def pos(j):
    mt=meta[j]; pl=mt['plen']
    if mt['kind']=='close': return np.arange(pl+100,mt['close_pos']-50)
    if mt['kind']=='healthy': return np.arange(pl+100,lens[j])
    return np.arange(pl+200,lens[j])
def gather(kinds,split):
    return [H[off[j]+pos(j)] for j in idx if meta[j]['kind'] in kinds and half[j]==split]
Hh=np.concatenate(gather(['close','healthy'],True)); Hl=np.concatenate(gather(['loop'],True))
mh,ml=Hh.mean(0),Hl.mean(0)
dd=ml-mh; d1=dd/np.linalg.norm(dd)
C=np.cov(Hh[::5].T)+np.cov(Hl[::5].T); lam=np.trace(C)/1024
d2=np.linalg.solve(C+lam*np.eye(1024),dd); d2/=np.linalg.norm(d2)
d3=np.linalg.solve(C+0.1*lam*np.eye(1024),dd); d3/=np.linalg.norm(d3)
closeH=np.stack([H[off[j]+meta[j]['close_pos']-1] for j in idx if meta[j]['kind']=='close'])
closeS=np.array([half[j] for j in idx if meta[j]['kind']=='close'])
def auc(a,b):
    a=np.sort(a); return np.searchsorted(a,b).mean()
for name,dv in [('d0',d0),('d1 meandiff',d1),('d2 lda',d2),('d3 lda.1',d3)]:
    print('=====',name,'cos d0',float(dv@d0))
    for split in [True,False]:
        hs=[x@dv for x in gather(['close','healthy'],split)]; ls=[x@dv for x in gather(['loop'],split)]
        ha=np.concatenate(hs); la=np.concatenate(ls)
        thr=np.percentile(np.concatenate([x@dv for x in gather(['close','healthy'],True)]),99.9)
        cl=closeH[closeS==split]@dv
        print(' fit' if split else ' test','AUC pos',round(auc(ha,la),3),'thr99.9',round(thr,2),
              'loop pos>thr',round(np.mean(la>thr),3),'loop texts any>thr',round(np.mean([np.max(x)>thr for x in ls]),3),
              'loop texts frac>thr med',round(np.median([np.mean(x>thr) for x in ls]),3),
              'healthy texts any>thr',round(np.mean([np.max(x)>thr for x in hs]),3),
              'close pct10/50/90',np.round(np.percentile(cl,[10,50,90]),2),'healthy med',round(np.median(ha),2),'loop med',round(np.median(la),2))
np.savez('dirs_D.npz',d1=d1,d2=d2,d3=d3,mh=mh,ml=ml)
