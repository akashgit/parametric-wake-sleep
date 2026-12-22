import json, os, numpy as np
tags=[t for t in ['repD','DxA','DxB','DxC','DxE'] if os.path.exists(f'gen_{t}_dev400.json')]
G={t:json.load(open(f'gen_{t}_dev400.json')) for t in tags}
D=G['repD']; a=np.array([r.get('correct',False) for r in D]); capD=np.array([r['finish']=='length' for r in D])
odd=np.arange(400)%2==1
for t in tags:
    g=G[t]; b=np.array([r.get('correct',False) for r in g]); cap=np.array([r['finish']=='length' for r in g])
    closed=np.array(['</think>' in r['text'] for r in g])
    se=np.sqrt(b.mean()*(1-b.mean())/400)
    print(f"{t:5s} acc {b.mean():.4f} (+-{se:.3f}) cap {cap.mean():.3f} neverclosed {(~closed).mean():.3f} capAfterClose {(cap&closed).mean():.3f} | odd-half acc {b[odd].mean():.3f} cap {cap[odd].mean():.3f} | win/loss vs D {int((b&~a).sum())}/{int((a&~b).sum())} | Dcap-probs acc {b[capD].mean():.3f} D-noncap acc {b[~capD].mean():.3f} | meantok {np.mean([r['tokens'] for r in g]):.0f}")
