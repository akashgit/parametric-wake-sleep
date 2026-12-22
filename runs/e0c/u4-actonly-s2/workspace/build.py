import json,numpy as np
K=40.0
c=np.arange(19)
ramp_in=[float(a) for a in range(10)]+[float(9-b) for b in range(10)]+[20.0]
gate_in=[0.0]*20+[1.0]
w_r=(K*(c-9)).tolist()
w_g=(-K*(9*(c-9)+(c-9)**2/2.0)).tolist()
patch={"add_units":{"w_in":[ramp_in,gate_in],"b":[-20.0,0.0],"w_out":[w_r,w_g]}}
json.dump(patch,open('patch.json','w'))
# simulate with probed B logits (B is op-invariant, so its op=1 logits are known exactly)
o=json.load(open('out.json'))['outputs']
X=[];L=[]
for i,x in enumerate(o[:200]):
    L.append(x['logits'])
L=np.array(L)
Win=np.array([ramp_in,gate_in]).T; bb=np.array([-20.0,0.0]); Wout=np.array([w_r,w_g])
res={}
for op in (0,1):
    ok=0;mm=1e9
    for a in range(10):
        for b in range(10):
            x=np.zeros(21);x[a]=1;x[10+b]=1;x[20]=op
            h=np.maximum(0,x@Win+bb)
            lg=L[op*100+a*10+b]+h@Wout
            t=a+b if op==0 else a-b+9
            ok+=lg.argmax()==t; mm=min(mm,lg[t]-np.max(np.delete(lg,t)))
    print('op',op,'acc',ok/100,'min margin',round(mm,4))
