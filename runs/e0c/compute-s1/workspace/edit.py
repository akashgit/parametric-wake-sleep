import numpy as np, json
d=np.load('B.npz'); W0,b0,W1,b1=[d[k].astype(float) for k in ['W0','b0','W1','b1']]

# Max pre-activation of each unit over all valid (a,b) inputs (op=0). This is
# analysis of B, not fitting: it gives the gate size needed to switch a unit off.
pre = W0[:10,None,:] + W0[None,10:20,:] + b0          # [a,b,unit]
G = pre.max(axis=(0,1)) + 1.0                          # gate strength per unit (>= 1 below zero)

# 1) Switch off the original units when op=1 (op row was all zeros; op=0 unaffected).
W0e = W0.copy(); W0e[20] = -G

# 2) New units: copy of B's hidden layer with the b one-hot reversed (b -> 9-b), gated on op=1.
Wn = np.zeros_like(W0)
Wn[:10]  = W0[:10]                 # same a-embedding
Wn[10:20] = W0[10:20][::-1]        # row 10+b gets B's row for digit 9-b
Wn[20]   = G                       # +G when op=1
bn = b0 - G                        # -G bias: pre-activation <= -1 when op=0

W0_new = np.hstack([W0e, Wn]); b0_new = np.concatenate([b0, bn])
W1_new = np.vstack([W1, W1]); b1_new = b1.copy()

json.dump({'W0':W0_new.tolist(),'b0':b0_new.tolist(),'W1':W1_new.tolist(),'b1':b1_new.tolist()},
          open('edited.json','w'))

# Verify
def run(W0,b0,W1,b1,op):
    res=[]
    for a in range(10):
        for b in range(10):
            x=np.zeros(21); x[a]=1; x[10+b]=1; x[20]=op
            L=np.maximum(x@W0+b0,0)@W1+b1
            t = a+b if op==0 else a-b+9
            s=np.sort(L); res.append((L.argmax()==t, L[t]-np.max(np.delete(L,t))))
    return np.mean([r[0] for r in res]), min(r[1] for r in res)
print('orig add', run(W0,b0,W1,b1,0))
print('edit add', run(W0_new,b0_new,W1_new,b1_new,0))
print('edit sub', run(W0_new,b0_new,W1_new,b1_new,1))
print('G range', G.min(), G.max(), 'L2 change existing', np.linalg.norm(G))
