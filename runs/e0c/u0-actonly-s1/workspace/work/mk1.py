import json,numpy as np
V=[np.zeros(21)]
T=10.
for i in range(21):
    for s in (T,-T,2*T,-2*T):
        v=np.zeros(21); v[i]=s; V.append(v)
for a in range(10):
    for b in range(10):
        v=np.zeros(21); v[a]=1; v[10+b]=1; V.append(v)
json.dump([v.tolist() for v in V],open('work/p1.json','w'))
print(len(V))
