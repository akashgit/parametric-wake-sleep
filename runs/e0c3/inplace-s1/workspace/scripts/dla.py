from common import *
m=loadB();a,b,s=data(5000)
x=s[:,:11]
with torch.no_grad():
    e=m.tok(x)+m.pos(torch.arange(11))
    comps={'embed':e}
    r=e
    for L,blk in enumerate(m.blocks):
        h=blk.ln1(r);D=128
        q,k,v=blk.qkv(h).split(D,2)
        q,k,v=(t.view(-1,11,4,32).transpose(1,2) for t in (q,k,v))
        att=(q@k.transpose(-1,-2))/32**0.5
        att=att.masked_fill(torch.triu(torch.ones(11,11,dtype=torch.bool),1),float('-inf')).softmax(-1)
        y=(att@v)  # B,h,L,32
        W=blk.proj.weight
        tot=0
        for hh in range(4):
            o=y[:,hh]@W[:,hh*32:(hh+1)*32].T
            comps[f'A{L}H{hh}']=o;tot=tot+o
        comps[f'A{L}bias']=blk.proj.bias.expand_as(r)
        r=r+tot+blk.proj.bias
        mo=blk.out(torch.relu(blk.fc(blk.ln2(r))));comps[f'M{L}']=mo;r=r+mo
    # final LN linearization
    mu=r.mean(-1,keepdim=True);sd=((r-mu)**2).mean(-1,keepdim=True).add(1e-5).sqrt()
    tgt=s[:,8:12]
    for p in range(7,11):
        t=tgt[:,p-7]
        print('pos',p,end=' ')
        for n,cmp in comps.items():
            c=cmp[:,p];c=(c-c.mean(-1,keepdim=True))/sd[:,p]*m.lnf.weight
            lg=c@m.head.weight[:10].T  # B,10
            # correct logit minus mean of other digit logits
            corr=lg.gather(1,t[:,None]).squeeze(1)-(lg.sum(1)-lg.gather(1,t[:,None]).squeeze(1))/9
            print(f'{n}:{corr.mean():.1f}',end=' ')
        print()
