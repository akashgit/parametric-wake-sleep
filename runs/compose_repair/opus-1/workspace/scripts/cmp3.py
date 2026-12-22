import json, os, numpy as np
def st(g):
    b=np.array([r.get('correct',False) for r in g]); cap=np.array([r['finish']=='length' for r in g]); cl=np.array(['</think>' in r['text'] for r in g])
    return b,cap,cl
g=json.load(open('gen_DxC_gsm500.json')); b,cap,cl=st(g)
ref=json.load(open('/home/USER/wsp/final/repD_think_gsm8k.json'))['rows']; a=np.array([r['correct'] for r in ref])
base=json.load(open('/home/USER/wsp/final/noop_think_gsm8k.json')); print('base gsm',base['summary'])
print(f"GSM500 DxC acc {b.mean():.3f} cap {cap.mean():.3f} meantok {np.mean([r['tokens'] for r in g]):.0f} | D acc {a.mean():.3f} | win/loss {int((b&~a).sum())}/{int((a&~b).sum())}")
for t in ['repD','DxC']:
    f=f'gen_{t}_fresh400.json'
    if os.path.exists(f):
        g=json.load(open(f)); b,cap,cl=st(g)
        print(f"fresh400 {t}: acc {b.mean():.4f} cap {cap.mean():.3f} neverclosed {(~cl).mean():.3f} capAfterClose {(cap&cl).mean():.3f} meantok {np.mean([r['tokens'] for r in g]):.0f}")
        if t=='repD': aD=b
        else: print('  win/loss vs D',int((b&~aD).sum()),int((aD&~b).sum()))
