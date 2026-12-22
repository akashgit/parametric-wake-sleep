import json, re, sys
from collections import Counter, defaultdict
from math_verify import parse, verify
TAG = 'baseA'
items = json.load(open('setA.json')); res = json.load(open(f'gen_{TAG}.json'))
by = defaultdict(list)
for it, r in zip(items, res): by[it['level']].append(r)
for k in sorted(by): v=by[k]; print(k, len(v), 'acc %.3f'%(sum(x['correct'] for x in v)/len(v)), 'len %.3f'%(sum(x['finish']=='length' for x in v)/len(v)))
n=len(res); print('ALL acc', sum(r['correct'] for r in res)/n, 'hit', sum(r['finish']=='length' for r in res)/n, 'meantok', sum(r['tokens'] for r in res)/n)
# truncated analysis
def boxes(t):
    out=[]; i=0
    while True:
        j=t.find('\\boxed{', i)
        if j<0: break
        d=0; k=j+7; s=k
        while k<len(t):
            if t[k]=='{': d+=1
            elif t[k]=='}':
                if d==0: break
                d-=1
            k+=1
        out.append((j, t[s:k])); i=k
    return out
trunc=[(it,r) for it,r in zip(items,res) if r['finish']=='length']
first_ok=0; has_box=0; firstpos=[]
for it,r in trunc:
    b=boxes(r['text'])
    if b:
        has_box+=1
        firstpos.append(b[0][0]/len(r['text']))
        try:
            if verify(parse(it['answer']), parse('$\\boxed{'+b[0][1]+'}$')): first_ok+=1
        except Exception: pass
print('trunc', len(trunc), 'has_box', has_box, 'first_box_correct', first_ok, 'firstbox relpos', sorted(round(x,2) for x in firstpos))
# correct-but-long
fin=[r for r in res if r['finish']=='stop']
print('finished mean tok', sum(r['tokens'] for r in fin)/len(fin), 'finished acc', sum(r['correct'] for r in fin)/len(fin))
toks=sorted(r['tokens'] for r in fin); print('tok quantiles', [toks[int(q*len(toks))] for q in (.1,.25,.5,.75,.9,.95,.99)])
# how many boxes in finished outputs
print('n boxes finished', Counter(min(len(boxes(r['text'])),5) for r in fin))
# Tail of finished: what's after last box
for r in fin[:3]: print('----FIN TAIL', repr(r['text'][-400:]))
for it,r in trunc[:6]:
    t=r['text']; b=boxes(t)
    print('====TRUNC gold', repr(it['answer'][-80:]), 'nbox', len(b))
    if b: print('  FIRSTBOX ctx', repr(t[max(0,b[0][0]-300):b[0][0]+300]))
    print('  TAIL', repr(t[-600:]))
# Word counts
wc=Counter()
for r in res:
    for w in ['Wait','Alternatively','Hmm','Let me double','verify','check']: wc[w]+=r['text'].count(w)
print(wc)
# Does the model use <think> or </think> text in outputs?
print('think tags in text', sum('</think>' in r['text'] for r in res))
