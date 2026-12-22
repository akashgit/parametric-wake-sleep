import numpy as np
d=np.load('B.npz');W0,b0,W1,b1=d['W0'],d['b0'],d['W1'],d['b1']
A=W0[:10];B=W0[10:20]
P=A[:,None,:]+B[None,:,:]+b0; H=np.maximum(P,0)
S=np.add.outer(range(10),range(10))
par=S%2
for j in [58,9,0,21,12]:
    on=H[:,:,j]>0.05
    print(j,'b0 %.2f'%b0[j],'on when sum even:',on[par==0].mean(),'on when sum odd:',on[par==1].mean(),
          'on both even',on[np.ix_(range(0,10,2),range(0,10,2))].mean(),'on both odd',on[np.ix_(range(1,10,2),range(1,10,2))].mean())
for j in [18,25,52]:
    print(j,'pre mod3 pattern A',np.round(A[:,j],2),'B',np.round(B[:,j],2))
for j in [6,10,16,32,36,17,22,41,42,62]:
    on=H[:,:,j]>0
    th=[s for s in range(19) if on[S==s].all()]; off=[s for s in range(19) if (~on[S==s]).all()]
    corr=np.corrcoef(P[:,:,j].ravel(),S.ravel())[0,1]
    print(j,'corr(pre, a+b)=%.3f'%corr,'always-on sums',th,'always-off sums',off)
# does pre-activation of the full net's logits depend only on a+b?
L=H.reshape(100,64)@W1+b1
print('sum-only logit spread (mean within-sum std / total std): %.3f'%(np.mean([L[S.ravel()==s].std(0).mean() for s in range(19)])/L.std(0).mean()))
