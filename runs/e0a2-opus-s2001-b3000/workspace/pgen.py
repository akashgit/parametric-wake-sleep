import sys, numpy as np
from probe import probe
from lpgen import PAIRS
E=np.load(sys.argv[1]); P=np.array([E[a]+E[b] for a,b in PAIRS])
assert np.abs(P).max()<=3
L=probe(P,sys.argv[2])
S=np.array([a+b for a,b in PAIRS]); W=np.array([1 if a==b else 2 for a,b in PAIRS])
m=np.array([L[i,S[i]]-np.max(np.delete(L[i],S[i])) for i in range(len(P))])
print("pair acc",(W*(m>0)).sum()/100)
for i,(a,b) in enumerate(PAIRS):
    if m[i]<=0: print(" fail",(a,b),"sum",S[i],"got",L[i].argmax(),"margin",round(m[i],3))
print("margin quantiles",np.round(np.quantile(m,[0,.1,.25,.5,.75,1]),3))
