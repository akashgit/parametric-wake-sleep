import json,numpy as np
np.set_printoptions(precision=3,suppress=True,linewidth=200)
X=np.array(json.load(open('work/p1.json')))
R=json.load(open('work/r1.json'))['outputs']
H=np.array([r['hidden'] for r in R]); L=np.array([r['logits'] for r in R])
T=10.
W0=np.zeros((21,64)); B0=np.full((21,64),np.nan)
for i in range(21):
    hp,hm,hp2,hm2=H[1+4*i:5+4*i]
    for j in range(64):
        if hp2[j]>0 and hp[j]>0:
            w=(hp2[j]-hp[j])/T; W0[i,j]=w; B0[i,j]=hp[j]-T*w
        elif hm2[j]>0 and hm[j]>0:
            w=-(hm2[j]-hm[j])/T; W0[i,j]=w; B0[i,j]=hm[j]+T*w
        else:
            print('ambig',i,j,hp[j],hm[j],hp2[j],hm2[j])
b0=np.nanmedian(B0,0)
print('b0 spread',np.nanmax(np.abs(B0-b0),0).max())
print('zero probe check',np.abs(np.maximum(b0,0)-H[0]).max())
# verify on all probes
Hp=np.maximum(X@W0+b0,0)
print('W0 recon err',np.abs(Hp-H).max())
# W1 via exact linear algebra on observed (h,logits)
A=np.hstack([H,np.ones((len(H),1))])
print('rank',np.linalg.matrix_rank(A))
sol=np.linalg.lstsq(A,L,rcond=None)[0]
W1=sol[:64]; b1=sol[64]
print('W1 recon err',np.abs(A@sol-L).max())
np.savez('work/w.npz',W0=W0,b0=b0,W1=W1,b1=b1)
Xa=X[85:]; Ha=H[85:]; La=L[85:]
pre=Xa@W0+b0
act=(Ha>0)
print('units never active on add:',np.where(act.sum(0)==0)[0])
print('active counts',act.sum(0))
print('op row W0[20]',W0[20])
print('add acc',np.mean(La.argmax(1)==np.array([a+b for a in range(10) for b in range(10)])))
s=np.sort(La,1); print('add min margin',(s[:,-1]-s[:,-2]).min())
