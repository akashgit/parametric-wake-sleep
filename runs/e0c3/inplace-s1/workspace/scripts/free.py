from common import *
import copy
m=loadB();a,b,s=data(20000)
_,c=run(m,s)
def freed(m,L,k,c):
    h=c[L+1]['mlp_hidden'][:,4:11]  # only answer/worker positions matter for output... use all positions to be safe
    hall=c[L+1]['mlp_hidden']
    blk=m.blocks[L]
    Wn=blk.out.weight.detach().norm(dim=0)
    # max over positions of std of output contribution
    contrib=(hall.std(0)*Wn).amax(0)
    idx=contrib.argsort()[:k]
    return idx,hall
def apply_free(mm,L,idx,hall):
    blk=mm.blocks[L]
    # per-position mean differs; use global mean over positions 0..10
    mu=hall[:,:,idx].mean((0,1))
    blk.out.bias.data+=blk.out.weight.data[:,idx]@mu
    blk.out.weight.data[:,idx]=0
    blk.fc.weight.data[idx]=0; blk.fc.bias.data[idx]=-1.0
_,s2=data(20000,seed=7)[1:],None
a2,b2,st=data(20000,seed=7)
for k0,k1 in [(64,0),(128,0),(0,32),(0,64),(128,48)]:
    mm=copy.deepcopy(m)
    if k0: i0,h0=freed(m,0,k0,c);apply_free(mm,0,i0,h0)
    if k1: i1,h1=freed(m,1,k1,c);apply_free(mm,1,i1,h1)
    p=model.answer(mm,st);print(k0,k1,float((p==st[:,8:]).all(1).float().mean()))
