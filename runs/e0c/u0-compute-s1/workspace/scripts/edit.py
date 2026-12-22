import numpy as np, json
d=np.load('B.npz');W0,b0,W1,b1=[d[k].astype(float).copy() for k in ['W0','b0','W1','b1']]
W0o,b0o,W1o,b1o=W0.copy(),b0.copy(),W1.copy(),b1.copy()
A=W0[:10];B=W0[10:20]
P=A[:,None,:]+B[None,:,:]+b0          # add-mode pre-activations, 10x10x64
H=np.maximum(P,0).reshape(100,64)

U,V=50,44          # two least-important units (by logit-contribution norm), repurposed
ALPHA=2.0          # sub-mode logit scale -> margin ALPHA/2
k=np.arange(19)

# 1) mean-ablate U,V for addition: fold their average add-mode contribution into b1
b1=b1+H[:,[U,V]].mean(0)@W1[[U,V]]

# 2) gate the 62 kept units off when op=1: op weight = -(max add-mode pre-activation) - 0.1
keep=[j for j in range(64) if j not in (U,V)]
W0[20,keep]=-(P.reshape(100,64)[:,keep].max(0))-0.1

# 3) unit U computes d+1 = a-b+10 in sub mode, and is off (pre<=-1) in add mode
W0[:,U]=0; W0[0:10,U]=np.arange(10); W0[10:20,U]=-np.arange(10)
b0[U]=-10; W0[20,U]=20
# 4) unit V = ReLU(op): 1 in sub mode, 0 in add mode
W0[:,V]=0; b0[V]=0; W0[20,V]=1
# 5) readout: logit_k = ALPHA*(k*(d+1)) + ALPHA*(-k - k^2/2) - b1_k + b1_k = ALPHA*(k d - k^2/2)
W1[U]=ALPHA*k
W1[V]=ALPHA*(-k-k**2/2)-b1

def fwd(a,b,op):
    x=np.zeros(21);x[a]=1;x[10+b]=1;x[20]=op
    return np.maximum(x@W0+b0,0)@W1+b1
for op,f in [(0,lambda a,b:a+b),(1,lambda a,b:a-b+9)]:
    ok=0;mm=1e9
    for a in range(10):
        for b in range(10):
            L=fwd(a,b,op);t=f(a,b);ok+=L.argmax()==t
            mm=min(mm,L[t]-np.delete(L,t).max())
    print('op',op,'acc',ok/100,'min margin',round(mm,4))
json.dump({'W0':W0.tolist(),'b0':b0.tolist(),'W1':W1.tolist(),'b1':b1.tolist()},open('edited.json','w'))
print('max |dW0| kept units',np.abs(W0-W0o)[:20][:,keep].max(),'max |dW1| kept',np.abs(W1-W1o)[keep].max(),
      '|db1| max',np.abs(b1-b1o).max())
