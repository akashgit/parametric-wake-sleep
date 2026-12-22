import json,numpy as np,sys
# make forward-difference probes (step h, sign chosen to stay in box) around given base points
# usage: jac.py make design.npy s1,s2,.. h out.json   |  jac.py read design.npy s1,s2,.. h probes_out.json base_logits.json  -> J_<s>.npy
mode=sys.argv[1]; v,c0=np.load(sys.argv[2]); S=[int(t) for t in sys.argv[3].split(',')]; h=float(sys.argv[4])
pts={s:np.clip(c0+s*v,-2.9999,2.9999) for s in S}
def steps(x):
    out=[]
    for i in range(32):
        sg=-1 if x[i]>0 else 1
        y=x.copy(); y[i]+=sg*h; out.append((y,sg))
    return out
if mode=='make':
    allp=[]
    for s in S: allp+= [y.tolist() for y,_ in steps(pts[s])]
    json.dump(allp,open(sys.argv[5],'w'))
else:
    M=np.array([o['logits'] for o in json.load(open(sys.argv[5]))['outputs']])
    B=np.array([o['logits'] for o in json.load(open(sys.argv[6]))['outputs']])
    k=0
    for s in S:
        J=np.zeros((19,32))
        for i,(y,sg) in enumerate(steps(pts[s])):
            J[:,i]=(M[k]-B[s])/(sg*h); k+=1
        np.save(f'J_{s}.npy',J)
        print(s,'|J|',np.linalg.norm(J))
