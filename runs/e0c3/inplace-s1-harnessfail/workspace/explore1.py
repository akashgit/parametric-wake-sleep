import torch, numpy as np, sys
sys.path.insert(0,'.')
import model as M
m=M.load('B.pt')
print({k:tuple(v.shape) for k,v in m.state_dict().items()})
print('add',M.accuracy(m,M.PLUS),'sub',M.accuracy(m,M.MINUS))
rng=np.random.default_rng(0); a=rng.integers(0,1000,2000); b=rng.integers(0,1000,2000)
s=M.make(a,b,M.PLUS); c=[]
with torch.no_grad(): m(s[:,:11],cache=c)
np.set_printoptions(precision=2,suppress=True,linewidth=200)
for L in range(2):
  att=c[L+1]['attn'].mean(0)
  for h in range(4):
    print('L',L,'h',h); print(att[h,3:11].numpy())
for L in range(2):
  hm=c[L+1]['mlp_hidden']
  act=(hm>0).float().mean((0,1))
  print('L',L,'dead units',int((act==0).sum()), 'units dead at pos7-10', int(((hm[:,7:11]>0).float().mean((0,1))==0).sum()))
