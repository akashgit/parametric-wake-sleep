import json, numpy as np, torch
torch.set_num_threads(32)
from transformers import AutoModelForCausalLM
m=AutoModelForCausalLM.from_pretrained('Qwen/Qwen3.5-0.8B',dtype=torch.float32)
E=m.model.embed_tokens.weight.detach(); THK=248069
SUB=4
sets=[]
for tag,mf in [('D1','read_meta1.json'),('D2','read_meta2.json')]:
    meta=json.load(open(mf)); z=np.load(f'read_{tag}.npz'); H=z['L23'].astype(np.float32); lens=z['lens']; off=np.concatenate([[0],np.cumsum(lens)])
    for j,mt in enumerate(meta):
        pl=mt['plen']; n=lens[j]; k=mt['kind']
        test = (tag=='D2' and mt['i']%2==1)
        if k=='close':
            cp=mt['close_pos']
            if cp is None or cp>=n: continue
            ps=np.arange(pl+100,cp-50,SUB); sets.append(('E',test,H[off[j]+ps])); sets.append(('C',test,H[off[j]+cp-1:off[j]+cp]))
        elif k=='healthy': sets.append(('M',test,H[off[j]+np.arange(pl+100,n,SUB)]))
        elif k=='loop': sets.append(('L',test,H[off[j]+np.arange(pl+200,n,SUB)]))
        elif k=='nc': sets.append(('N',test,H[off[j]+np.arange(pl+200,n,SUB)]))
        elif k=='nc_mid': sets.append(('X',test,H[off[j]+np.arange(pl+200,n,SUB)]))
print({k:sum(len(x) for kk,t,x in sets if kk==k) for k in 'EMLNXC'})
allH=np.concatenate([x for _,_,x in sets])
# logits cache
top=[]; thk=[]
for a in range(0,len(allH),2048):
    h=torch.from_numpy(allH[a:a+2048]); L=(h@E.T)/0.6
    thk.append(L[:,THK].numpy().copy()); L[:,THK]=-1e9; top.append(torch.topk(L,20,dim=1).values.numpy())
top=np.concatenate(top); thk=np.concatenate(thk)
seg=[]; a=0
for k,t,x in sets: seg.append((k,t,a,a+len(x))); a+=len(x)
np.savez('cache3.npz',top=top,thk=thk)
import pickle; pickle.dump(seg,open('seg3.pkl','wb')); np.save('allH3.npy',allH.astype(np.float16))
print('cached',len(allH))
