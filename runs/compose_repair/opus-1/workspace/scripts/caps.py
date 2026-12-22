import json, collections
g=json.load(open('gen_DxB_dev400.json'))
nc=[r for r in g if r['finish']=='length' and '</think>' not in r['text']]
ac=[r for r in g if r['finish']=='length' and '</think>' in r['text']]
print('never closed',len(nc),'after close',len(ac))
for r in nc[:5]: print('=====NC tail'); print(r['text'][-500:])
for r in ac[:4]:
    k=r['text'].find('</think>'); print('=====AC close at char',k,'of',len(r['text'])); print(r['text'][k-200:k+500]); print('.....tail'); print(r['text'][-400:])
# early-closure answers: closed with short thinking but wrong
