from common import *
m=loadB()
for L in range(2):
    blk=m.blocks[L]
    W=blk.qkv.weight.detach()
    g=blk.ln1.weight.detach()
    print('L',L,'ln1 gamma mean/min/max',g.abs().mean().item(),g.abs().min().item(),g.abs().max().item())
    for h in range(4):
        sv=lambda M: torch.linalg.svdvals(M)
        Q=W[h*32:(h+1)*32]*g;K=W[128+h*32:128+(h+1)*32]*g;Vv=W[256+h*32:256+(h+1)*32]*g
        O=blk.proj.weight.detach()[:,h*32:(h+1)*32]
        QK=Q.T@K/32**0.5;OV=O@Vv
        print(f' H{h} QK sv top/5th/20th',[round(float(x),3) for x in sv(QK)[[0,4,19]]],' OV sv',[round(float(x),3) for x in sv(OV)[[0,4,19,31]]])
_,c=run(m,data(5000)[2])
for L in range(3):
    r=c[L]['resid']
    print('resid norm per pos L',L,r.norm(dim=-1).mean(0).numpy().round(1))
