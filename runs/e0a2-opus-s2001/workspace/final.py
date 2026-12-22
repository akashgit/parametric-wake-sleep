import json,numpy as np
from design_gen import PS,PA,PB
Y=np.array([o['logits'] for o in json.load(open('rd_t4.json'))['outputs']])
am=Y.argmax(1); w=np.where(PA==PB,1,2)
m=[]
for k in range(55):
    l=Y[k].copy(); s=l[PS[k]]; l[PS[k]]=-9; m.append(s-l.max())
m=np.array(m)
print('correct margins min/median',m[am==PS].min().round(3),np.median(m[am==PS]).round(2))
for s in range(19):
    idx=PS==s; print(s,'ordered correct',(w[idx]*(am[idx]==s)).sum(),'/',w[idx].sum())
E=np.load('Et4.npy'); print('E max abs',abs(E).max(),'row norms',np.linalg.norm(E,axis=1).round(2))
json.dump({'embed':E.tolist()},open('answer.json','w'))
X=json.load(open('rd_t4.json'))['vecs']; print('probe==sum',np.abs(np.array(X)-(E[PA]+E[PB])).max())
print('wrong pairs (a,b->got):',[(int(PA[k]),int(PB[k]),int(am[k])) for k in range(55) if am[k]!=PS[k]])
