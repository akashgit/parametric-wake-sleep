import json,numpy as np
# collect all (x, logits) pairs probed so far
PAIRS=[('p1.json','r1.json'),('p3.json','r3.json'),('pc.json','rc.json'),('pj.json','rj1.json'),('ph.json','rh.json'),('pd1.json','rp1.json'),('pd2.json','rp2.json'),('pd3.json','rp3.json')]
EXTRA=[]  # (vectors list, outputs file)
def load(extra=()):
    X=[];Y=[]
    for p,r in list(PAIRS)+list(extra):
        try:
            xs=json.load(open(p)); ys=[o['logits'] for o in json.load(open(r))['outputs']]
        except Exception as e:
            continue
        assert len(xs)==len(ys),(p,r)
        X+=xs;Y+=ys
    return np.array(X),np.array(Y)
def baseJ():
    L1=np.array([x['logits'] for x in json.load(open('r1.json'))['outputs']])
    L3=np.array([x['logits'] for x in json.load(open('r3.json'))['outputs']])
    J=((L1[1::2]-L1[2::2])/2+(L3[0::2]-L3[1::2])/6).T/2
    return L1[0],J
