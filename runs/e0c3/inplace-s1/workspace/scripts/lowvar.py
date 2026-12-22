from common import *
m=loadB();a,b,s=data(20000)
_,c=run(m,s)
with torch.no_grad():
    for L,name in [(1,'L1 ln1'),]:
        x=m.blocks[1].ln1(c[1]['resid'][:,:11]).reshape(-1,128).double()
        mu=x.mean(0);C=((x-mu).T@(x-mu))/len(x)
        ev=torch.linalg.eigvalsh(C)
        print(name,'eigs smallest 12',ev[:12].numpy().round(6),' largest',ev[-3:].numpy().round(2))
        # per-position covariance pooled minus per-position means (variation within position)
        xs=m.blocks[1].ln1(c[1]['resid'][:,:11]).double()
        R=(xs-xs.mean(0)).reshape(-1,128);C2=R.T@R/len(R)
        print('within-position eigs smallest 12',torch.linalg.eigvalsh(C2)[:12].numpy().round(6))
    ev=torch.linalg.eigvalsh(C2).numpy()
    for t in [1e-4,3e-4,1e-3,3e-3,1e-2,3e-2,1e-1]: print(t,(ev<t).sum())
    # same for layer-0 MLP input (ln2 of block0) and layer-1 MLP input
    for nm,xx in [('L0 ln2',m.blocks[0].ln2(c[0]['resid'][:,:11]+0)),]:
        pass
