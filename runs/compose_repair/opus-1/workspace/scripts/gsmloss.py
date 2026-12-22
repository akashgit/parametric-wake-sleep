import json, numpy as np
g=json.load(open('gen_DxC_gsm500.json'))
ref=json.load(open('/home/USER/wsp/final/repD_think_gsm8k.json'))['rows']
P=json.load(open('gen_gsm500.json'))
loss=[i for i in range(500) if ref[i]['correct'] and not g[i].get('correct')]
win=[i for i in range(500) if not ref[i]['correct'] and g[i].get('correct')]
def thinklen(t):
    k=t.find('</think>'); return k if k>=0 else -1
print('loss: (D tokens, C tokens, C think chars, C finish)')
for i in loss: print(i, ref[i]['tokens'], g[i]['tokens'], thinklen(g[i]['text']), g[i]['finish'])
print('mean think chars all C', np.mean([thinklen(r['text']) for r in g if thinklen(r['text'])>0]))
for i in loss[:4]:
    t=g[i]['text']; k=t.find('</think>'); print('======',i,'gold',P[i]['answer']); print(t[max(0,k-500):k+50]); print('...END:',t[-200:])
