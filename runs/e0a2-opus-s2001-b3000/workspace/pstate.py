import sys, numpy as np
from probe import probe
st=np.load(sys.argv[1]); x0,v=st["x0"],st["v"]
pts=np.clip([x0+s*v for s in range(19)],-3,3)
L=probe(pts,sys.argv[2])
marg=np.array([L[s,s]-np.max(np.delete(L[s],s)) for s in range(19)])
print("argmax",L.argmax(1)); print("margins",np.round(marg,3)); print("correct",(L.argmax(1)==np.arange(19)).sum())
