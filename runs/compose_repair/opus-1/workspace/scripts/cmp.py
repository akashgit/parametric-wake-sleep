import json, os, sys, numpy as np
tags=[t for t in ['repD_dev400','DxA_dev400','DxB_dev400','DxA_gsm','repD_gsm','base_gsm'] if os.path.exists(f'gen_{t}.json')]
G={t:json.load(open(f'gen_{t}.json')) for t in tags}
def st(g):
    n=len(g); thk=[r['text'].find('</think>') for r in g]
    ans=[r['text'][i:] if i>=0 else '' for r,i in zip(g,thk)]
    return dict(n=n,acc=np.mean([r.get('correct',False) for r in g]),cap=np.mean([r['finish']=='length' for r in g]),
        closed=np.mean([i>=0 for i in thk]), meantok=np.mean([r['tokens'] for r in g]),
        cap_after_close=np.mean([r['finish']=='length' and i>=0 for r,i in zip(g,thk)]),
        noboxed=np.mean(['\\boxed' not in a for a in ans]))
for t in tags: print(t,{k:round(float(v),4) for k,v in st(G[t]).items()})
if 'repD_dev400' in G:
    D=G['repD_dev400']
    for t in tags:
        if t==('repD_dev400') or not t.endswith('dev400'): continue
        X=G[t]; a=np.array([r.get('correct',False) for r in D]); b=np.array([r.get('correct',False) for r in X])
        capD=np.array([r['finish']=='length' for r in D])
        print(t,'vs D: win',int((b&~a).sum()),'loss',int((a&~b).sum()),'| on D-cap problems: acc',b[capD].mean().round(3),'n',capD.sum(),'| on D-noncap: D acc',a[~capD].mean().round(3),'X acc',b[~capD].mean().round(3))
        # where loss & X closed, tokens comparison
        L=[(D[i]['tokens'],X[i]['tokens']) for i in range(len(D)) if a[i] and not b[i]]
        print('  losses tokens D vs X (first 15):',L[:15])
        for i in [i for i in range(len(D)) if a[i] and not b[i]][:2]:
            tx=X[i]['text']; k=tx.find('</think>'); print('  ---LOSS sample: before close:', repr(tx[max(0,k-300):k+400]))
