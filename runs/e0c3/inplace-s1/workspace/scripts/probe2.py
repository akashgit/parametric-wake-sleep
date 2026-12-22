from common import *
m=loadB();a,b,s=data(20000)
out,c=run(m,s)
names=feats(a,b)
A,Bd=digits(a),digits(b)
for i in range(3): names['t%d'%i]=A[:,i]+Bd[:,i]
for p in range(7):
  X=c[1]['resid'][:,p].numpy()
  print('pos',p,' '.join(f"{k}:{r2(X,v):.2f}" for k,v in names.items()))
