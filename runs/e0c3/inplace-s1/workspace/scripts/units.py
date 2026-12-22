from common import *
m=loadB();a,b,s=data(20000)
_,c=run(m,s)
for L in range(2):
    h=c[L+1]['mlp_hidden']  # N,11,512
    Wn=m.blocks[L].out.weight.detach().norm(dim=0)
    sd=h.std(0)  # per position std, 11x512
    contrib=(sd*Wn)  # 11 x 512
    mx=contrib[4:11].amax(0)
    srt=mx.sort().values
    print('L',L,'quantiles of max per-pos output std:',[round(float(srt[int(q*511)]),3) for q in (0,.1,.25,.5,.75,.9,1)])
    print('  #units with max std <0.05:',int((mx<0.05).sum()),' <0.1:',int((mx<0.1).sum()),' <0.2:',int((mx<0.2).sum()))
