import json, numpy as np, torch
from safetensors.torch import load_file
import glob
meta=json.load(open('read_meta1.json'))
p=torch.load('/home/USER/wsp/compose/probe_v3.pt'); d,v,th=p['d'].float().numpy(),p['v'].float().numpy(),float(p['theta'])
f=glob.glob('/home/USER/data/.cache/huggingface/hub/models--Qwen--Qwen3.5-0.8B/snapshots/*/model.safetensors*')
from transformers import AutoModelForCausalLM
m=AutoModelForCausalLM.from_pretrained('Qwen/Qwen3.5-0.8B',dtype=torch.float32)
E0=m.model.embed_tokens.weight.detach().numpy()
THK,T=248069,248072
def probs(H, rowmod=None):
    L=H@E0.T
    if rowmod is not None:
        L[:,T]=H@rowmod[0]; L[:,THK]=H@E0[T]
    L=L/0.6
    L-=L.max(1,keepdims=True); P=np.exp(L); P/=P.sum(1,keepdims=True); return P
for tag in ['D1','B1']:
    z=np.load(f'read_{tag}.npz'); H=z['L23'].astype(np.float32); lens=z['lens']; off=np.concatenate([[0],np.cumsum(lens)])
    assert len(lens)==len(meta)
    print('=========',tag,'v.h mean/std',(H[::50]@v).mean(),(H[::50]@v).std(), '|h| mean',np.linalg.norm(H[::50],axis=1).mean())
    S={'healthy':[],'loop':[],'close':[],'close_mid':[]}
    closeH=[]
    for j,mt in enumerate(meta):
        h=H[off[j]:off[j+1]]; s=h@d-th*(h@v); pl=mt['plen']
        if mt['kind']=='close':
            cp=mt['close_pos']; closeH.append(h[cp-1]); S['close'].append(s[cp-1]); S['close_mid'].append(s[pl+100:cp-50])
        elif mt['kind']=='healthy': S['healthy'].append(s[pl+100:])
        else: S['loop'].append(s[pl+200:])
    for k in S:
        a=np.concatenate([np.atleast_1d(x) for x in S[k]]); print(k,len(a),'s pct 1/10/50/90/99/99.9:',np.round(np.percentile(a,[1,10,50,90,99,99.9]),2))
    # per loop text: max s and frac > 0
    lm=[np.mean(x>0) for x in S['loop']]; print('loop texts frac positions s>0: mean',np.mean(lm),'texts with any s>0',np.mean([np.max(x)>0 for x in S['loop']]))
    hm=[np.mean(x>0) for x in S['healthy']+S['close_mid']]; print('healthy frac s>0',np.mean(hm))
    CH=np.stack(closeH)
    P0=probs(CH); Pc=probs(CH,(E0[THK]+4*(d-th*v),))
    print('close pos: P(</think>) under plain head: median',np.median(P0[:,THK]),'mean',P0[:,THK].mean())
    print('close pos: P(T) under R1 head: median',np.median(Pc[:,T]),'mean',Pc[:,T].mean())
    print('close pos: 4*s',np.round(np.percentile(4*np.array(S['close']),[10,50,90]),1))
    np.save(f'closeH_{tag}.npy',CH)
