import json,numpy as np
np.set_printoptions(linewidth=200,suppress=True)
o=json.load(open('out.json'))['outputs']
H=np.array([x['hidden'] for x in o]);L=np.array([x['logits'] for x in o])
A=np.repeat(np.arange(10),10);B=np.tile(np.arange(10),10)
H0,L0=H[:100],L[:100]
T=A-B+9
for K in [20,40,50,60,80]:
    c=np.arange(19)
    m=[]
    for i in range(100):
        t=T[i]
        tot=L0[i]+K*(-(c-t)**2/2.0)  # equivalent up to per-input constant
        s=np.sort(tot); m.append(tot[t]-np.max(np.delete(tot,t)))
    print('K',K,'min sub margin',min(m))
for j in [36,0,19,51,25,50,60]:
    print('unit',j); print(H0[:,j].reshape(10,10).round(2))
# how many distinct units active, per s, gap structure: unit j as function of s only?
S=A+B
for j in [36,0,19,51,43,46]:
    print(j,[round(float(H0[S==k,j].std()),3) for k in range(19)])
