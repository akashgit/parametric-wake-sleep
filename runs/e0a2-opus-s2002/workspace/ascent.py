import json,numpy as np,sys
# usage: ascent.py make base.json idx h out.json  | ascent.py step base.json base_r.json idx probes_r.json h cls stepsizes out.json
mode=sys.argv[1]
if mode=='make':
    x=np.array(json.load(open(sys.argv[2]))[int(sys.argv[3])]); h=float(sys.argv[4]); P=[]
    for i in range(32):
        y=x.copy(); y[i]+= -h if x[i]>0 else h; P.append(np.clip(y,-2.9999,2.9999).tolist())
    json.dump(P,open(sys.argv[5],'w'))
else:
    x=np.array(json.load(open(sys.argv[2]))[int(sys.argv[4])])
    f=np.array(json.load(open(sys.argv[3]))['outputs'][int(sys.argv[4])]['logits'])
    M=np.array([o['logits'] for o in json.load(open(sys.argv[5]))['outputs']]); h=float(sys.argv[6]); c=int(sys.argv[7])
    J=np.zeros((19,32))
    for i in range(32):
        d=-h if x[i]>0 else h; J[:,i]=(M[i]-f)/d
    np.save('Jasc.npy',J)
    # direction: increase logit c minus runner-ups (softmax-weighted others)
    o=f.copy(); o[c]=-1e9; w=np.exp(3*(o-o.max())); w/=w.sum()
    g=J[c]-w@J
    print('grad norm',np.linalg.norm(g),'margin now',f[c]-o.max())
    pts=[np.clip(x+t*g/np.linalg.norm(g),-2.9999,2.9999).tolist() for t in [float(s) for s in sys.argv[8].split(',')]]
    json.dump(pts,open(sys.argv[9],'w'))
