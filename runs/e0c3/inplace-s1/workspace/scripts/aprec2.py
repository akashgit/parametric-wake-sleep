from common import *
from aprec import readout_precision
m=loadB();a,b,s=data(30000)
_,c=run(m,s)
A=digits(a);blk=m.blocks[1]
import itertools
with torch.no_grad():
    for p,i in [(2,0),(1,1)]:
        x=blk.ln1(c[1]['resid'][:,p]);v=blk.qkv(x)[:,256:]
        for h1,h2 in itertools.combinations(range(4),2):
            V=torch.cat([v[:,h1*32:(h1+1)*32],v[:,h2*32:(h2+1)*32]],1).numpy()
            print(p,h1,h2,readout_precision(V,A[:,i]))
