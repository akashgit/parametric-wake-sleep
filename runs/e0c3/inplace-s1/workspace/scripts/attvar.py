from common import *
m=loadB();a,b,s=data(20000)
_,c=run(m,s)
att=c[1]['attn']  # N,4,11,11 layer0
for p,pa in [(4,0),(5,1),(6,2)]:
    for h in range(4):
        wa=att[:,h,p,pa];ws=att[:,h,p,p];wo=att[:,h,p,3]
        print(p,h,f'a {wa.mean():.2f}+-{wa.std():.3f}  self {ws.mean():.2f}+-{ws.std():.3f}  op {wo.mean():.2f}+-{wo.std():.3f}')
