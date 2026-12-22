from common import *
import copy
m=loadB();a,b,s=data(3000,seed=1)
def acc(mm,s):
    p=model.answer(mm,s);return (p==s[:,8:]).float().mean(0).numpy().round(3),float((p==s[:,8:]).all(1).float().mean())
print('base',acc(m,s))
D=128;hd=32
for L in range(2):
    for h in range(4):
        mm=copy.deepcopy(m)
        W=mm.blocks[L].proj.weight.data
        # mean-ablate: replace head output by its mean -> zero columns of proj and add mean to bias
        c=[];_=mm(s[:500,:11],cache=None)
        W[:,h*hd:(h+1)*hd]=0
        print('zero L%dH%d'%(L,h),acc(mm,s))
# MLP unit activity
_,c=run(m,s)
for L in range(2):
    hmid=c[L+1]['mlp_hidden'][:,7:11]
    act=(hmid>0).float().mean((0,1))
    print('L',L,'dead units (never active at 7..10):',int((hmid.amax((0,1))==0).sum()), 'dead everywhere:',int((c[L+1]['mlp_hidden'].amax((0,1))==0).sum()))
