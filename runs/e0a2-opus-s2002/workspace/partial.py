import json,sys,numpy as np
# after optE2 with free digits: restore frozen rows exactly, write subset probe file. usage: partial.py base_E.npy new_E.npy free(e.g. 5) prefix
E0=np.load(sys.argv[1]); E=np.load(sys.argv[2]); free=[int(t) for t in sys.argv[3].split(',')]; pre=sys.argv[4]
fro=[i for i in range(10) if i not in free]; E[fro]=E0[fro]; np.save(sys.argv[2],E)
pairs=[(a,b) for a in range(10) for b in range(a,10)]
sel=[i for i,(a,b) in enumerate(pairs) if a in free or b in free]
json.dump(sel,open(pre+'_sel.json','w')); json.dump([np.clip(E[pairs[i][0]]+E[pairs[i][1]],-2.9999,2.9999).tolist() for i in sel],open(pre+'_sub.json','w'))
print('n probes',len(sel),'max change',abs(E-E0).max())
