import json, random
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained('Qwen/Qwen3.5-0.8B')
g=json.load(open('gen_D_train384.json')); P=json.load(open('gen_train384.json'))
random.seed(0)
W=1200
texts=[]; meta=[]
def pre(i): return tok.apply_chat_template([{"role":"user","content":P[i]['prompt']}],tokenize=False,add_generation_prompt=True,enable_thinking=True)
closed=[i for i,r in enumerate(g) if r['finish']!='length' and '</think>' in r['text']]
caps=[i for i,r in enumerate(g) if r['finish']=='length']
random.shuffle(closed)
for i in closed[:130]:
    ids=tok(g[i]['text']).input_ids
    k=ids.index(248069)
    win=ids[max(0,k-W):k+16]
    texts.append(pre(i)+tok.decode(win)); meta.append({'i':i,'kind':'close','correct':g[i].get('correct')})
for i in closed[130:190]:
    ids=tok(g[i]['text']).input_ids; k=ids.index(248069)
    if k<W+400: s=0
    else: s=random.randint(0,k-W-300)
    texts.append(pre(i)+tok.decode(ids[s:s+W])); meta.append({'i':i,'kind':'healthy','correct':g[i].get('correct')})
for i in caps:
    ids=tok(g[i]['text']).input_ids
    texts.append(pre(i)+tok.decode(ids[-W:])); meta.append({'i':i,'kind':'loop','correct':g[i].get('correct')})
for t,m in zip(texts,meta):
    ids=tok(t).input_ids; m['n']=len(ids); m['plen']=len(tok(pre(m['i'])).input_ids)
    m['close_pos']=ids.index(248069) if m['kind']=='close' and 248069 in ids else None
json.dump(texts,open('read_texts1.json','w')); json.dump(meta,open('read_meta1.json','w'))
print(len(texts), sum(m['n'] for m in meta), sum(m['close_pos'] is not None for m in meta), max(m['n'] for m in meta))
