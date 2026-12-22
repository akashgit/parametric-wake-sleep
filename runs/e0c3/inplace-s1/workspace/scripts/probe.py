from common import *
m=loadB();a,b,s=data(20000)
out,c=run(m,s)
names=feats(a,b)
for p in (7,8,9,10):
  print('pos',p)
  for L in range(3):
    X=c[L]['resid'][:,p].numpy()
    print(' L',L,' '.join(f"{k}:{r2(X,v):.2f}" for k,v in names.items()))
