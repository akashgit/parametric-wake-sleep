import json,numpy as np
from scipy.optimize import linprog
# Linear model of B: logits(x) = L0 + A x   (A: 19x32)
def lp_design(L0, A, x0=None, box=3.0, trust=None, E0=None):
    """Variables: E (10x32 embedding, flattened) and t. maximize t s.t. for each pair sum s,
    using arithmetic constraint E_a = q + a v  -> variables q (32), v (32), t.
    x_s = 2q + s v. margin: (A_s - A_c) x_s + L0_s - L0_c >= t."""
    n=32
    rows=[];rhs=[]
    for s in range(19):
        for c in range(19):
            if c==s: continue
            g=A[s]-A[c]
            # -(g.(2q + s v)) + t <= L0_s - L0_c
            row=np.concatenate([-2*g, -s*g, [1.0]])
            rows.append(row); rhs.append(L0[s]-L0[c])
    # box: |q + a v| <= box
    for a in range(10):
        for i in range(n):
            r=np.zeros(2*n+1); r[i]=1; r[n+i]=a
            rows.append(r.copy()); rhs.append(box)
            rows.append(-r); rhs.append(box)
    bounds=[(None,None)]*(2*n)+[(None,None)]
    if trust is not None and E0 is not None:
        q0,v0=E0
        bounds=[(q0[i]-trust,q0[i]+trust) for i in range(n)]+[(v0[i]-trust/9,v0[i]+trust/9) for i in range(n)]+[(None,None)]
    cobj=np.zeros(2*n+1); cobj[-1]=-1
    res=linprog(cobj,A_ub=np.array(rows),b_ub=np.array(rhs),bounds=bounds,method='highs')
    q=res.x[:n]; v=res.x[n:2*n]; t=res.x[-1]
    return q,v,t

if __name__=='__main__':
    d=json.load(open('r1.json'))
    L=np.array([o['logits'] for o in d['outputs']])
    L0=L[0]; A=((L[1::2]-L[2::2])/6).T
    for box in [1.0,2.0,3.0]:
        q,v,t=lp_design(L0,A,box=box)
        print(box,'margin',round(t,3),'|v|',np.linalg.norm(v).round(2),'|q|',np.linalg.norm(q).round(2))
    q,v,t=lp_design(L0,A,box=3.0)
    np.save('qv0.npy',np.stack([q,v]))
