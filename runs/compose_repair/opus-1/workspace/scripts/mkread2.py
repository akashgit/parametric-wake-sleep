import json, random
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained('Qwen/Qwen3.5-0.8B')
P=json.load(open('gen_dev400.json')); gD=json.load(open('gen_repD_dev400.json')); gB=json.load(open('gen_DxB_dev400.json')); gA=json.load(open('gen_DxA_dev400.json'))
random.seed(1); W=1200
def pre(i): return tok.apply_chat_template([{"role":"user","content":P[i]['prompt']}],tokenize=False,add_generation_prompt=True,enable_thinking=True)
texts=[]; meta=[]
def add(i,ids,kind,src):
    texts.append(pre(i)+tok.decode(ids)); meta.append({'i':i,'kind':kind,'src':src})
# missed loops (never closed under the loop-exit edits) : hidden states identical to D's
for src,g in [('B',gB),('A',gA)]:
    for i,r in enumerate(g):
        if r['finish']=='length' and '</think>' not in r['text']:
            if src=='A' and gB[i]['finish']=='length' and '</think>' not in gB[i]['text']: continue
            ids=tok(r['text']).input_ids; add(i,ids[-W:],'nc',src)
            ids2=ids[len(ids)//2-W//2:len(ids)//2+W//2]; add(i,ids2,'nc_mid',src)
for i,r in enumerate(gD):
    if r['finish']=='length':
        ids=tok(r['text']).input_ids; add(i,ids[-W:],'loop','D')
closed=[i for i,r in enumerate(gD) if r['finish']!='length' and '</think>' in r['text']]
random.shuffle(closed)
for i in closed[:110]:
    ids=tok(gD[i]['text']).input_ids; k=ids.index(248069); add(i,ids[max(0,k-W):k+16],'close','D')
for i in closed[110:260]:
    ids=tok(gD[i]['text']).input_ids; k=ids.index(248069)
    s=0 if k<W+400 else random.randint(0,k-W-300); add(i,ids[s:s+W],'healthy','D')
for t,m in zip(texts,meta):
    ids=tok(t).input_ids; m['n']=len(ids); m['plen']=len(tok(pre(m['i'])).input_ids)
    m['close_pos']=ids.index(248069) if m['kind']=='close' and 248069 in ids else None
json.dump(texts,open('read_texts2.json','w')); json.dump(meta,open('read_meta2.json','w'))
import collections; print(len(texts), sum(m['n'] for m in meta), collections.Counter(m['kind'] for m in meta))
