import json,sys,numpy as np
pairs=[(a,b) for a in range(10) for b in range(a,10)]
o=json.load(open(sys.argv[1]))['outputs']
ok=[o[i]['argmax']==a+b for i,(a,b) in enumerate(pairs)]
w=[1 if a==b else 2 for a,b in pairs]
L=np.array([x['logits'] for x in o]); S=np.array([a+b for a,b in pairs])
t=L[np.arange(55),S]; L2=L.copy(); L2[np.arange(55),S]=-1e9; m=t-L2.max(1)
print('unordered correct',sum(ok),'/55; ordered',sum(wi for wi,k in zip(w,ok) if k),'/100')
print('wrong pairs',[(a,b,o[i]['argmax']) for i,(a,b) in enumerate(pairs) if not ok[i]])
print('margins',np.round(m,2).tolist())
