from common import *
import build0, build1, copy
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
m0 = copy.deepcopy(m)
info1 = build1.stage1(m, info, verbose=False)
sa, _, _ = data(4000, 7, 10)
R0, R1 = run(m0, sa), run(m, sa)
for h in range(4):
    d = (R1['att1'][:, h, 7:11] - R0['att1'][:, h, 7:11]).abs().sum(-1)
    print('head', h, 'add: mean L1 attention change per answer pos', d.mean(0).numpy().round(4), 'max', d.amax(0).numpy().round(3))
# HS output change under add, split into attention change vs value change
B1o, B1n = m0.blocks[1], m.blocks[1]
def head_out(B, R, h, att=None, vfrom=None):
    y = B.ln1(R['x1']); _, _, v = (vfrom or B).qkv(y).split(128, 2)
    v = v.view(len(y), 12, 4, 32).transpose(1, 2)[:, h]
    a = R['att1'][:, h] if att is None else att
    return (a @ v) @ (vfrom or B).proj.weight[:, 32 * h:32 * h + 32].T
HS = 3
o_old = head_out(B1o, R0, HS)
o_attnew = head_out(B1o, R0, HS, att=R1['att1'][:, HS])
o_new = head_out(B1n, R1, HS) - B1o.proj.weight[:, 96:128] @ torch.zeros(32)
sc = o_old[:, 7:11].norm(dim=-1).mean().item()
print('HS out norm (old) %.3f' % sc)
print('change from attention only:', (o_attnew - o_old)[:, 7:11].norm(dim=-1).mean(0).numpy().round(4))
print('total change (new weights, incl. G const handled by proj.bias? no):', (o_new - o_old)[:, 7:11].norm(dim=-1).mean(0).numpy().round(4))

def scores(B, R, wq=None, wk=None):
    y = B.ln1(R['x1'])
    q, k, _ = B.qkv(y).split(128, 2)
    q = q.view(len(y), 12, 4, 32).transpose(1, 2)[:, HS]; k = k.view(len(y), 12, 4, 32).transpose(1, 2)[:, HS]
    return q, k
qo, ko = scores(B1o, R0); qn, kn = scores(B1n, R0)   # same inputs (stage0 activations)
S = lambda q, k: (q[:, 7:11] @ k.transpose(-1, -2)) / 32 ** 0.5
base = S(qo, ko)
for nm, sc_ in [('query change only', S(qn, ko)), ('key change only', S(qo, kn)), ('both', S(qn, kn))]:
    d = sc_ - base
    d = d - d[..., :1].clone() * 0
    # softmax-relevant: deviation from per-query constant over allowed keys
    msk = torch.tril(torch.ones(12, 12, dtype=torch.bool))[7:11]
    dd = torch.where(msk, d, torch.nan)
    rng_ = (torch.nan_to_num(dd, nan=-1e9).amax(-1) - torch.nan_to_num(dd, nan=1e9).amin(-1))
    print(nm, 'score-change spread over keys per answer pos (mean)', rng_.mean(0).numpy().round(3))
kd = (kn - ko)[:, :11]
print('key change norm per key pos (mean)', kd.norm(dim=-1).mean(0).numpy().round(3))

from build1 import Designer
B = m0.blocks[1]
ss, _, _ = data(6000, 51, 11); sa2, _, _ = data(6000, 52, 10)
Ys, Ya = B.ln1(run(m0, ss)['x1'])[:, :11], B.ln1(run(m0, sa2)['x1'])[:, :11]
Yf = torch.cat([Ys, Ya]).reshape(-1, 128).numpy(); n = len(Ys)
subf = np.repeat(np.concatenate([np.ones(n, bool), np.zeros(n, bool)]), 11); posf = np.tile(np.arange(11), 2 * n)
pcls = [(subf == s_) & (posf == p) for s_ in (True, False) for p in range(11)]
plab = [(s_, p) for s_ in (True, False) for p in range(11)]
PD = Designer(Yf, pcls)
for p in range(7, 11):
    w, c = PD([1.0 if l == (True, p) else 0.0 for l in plab]); v = Yf @ w.numpy() + c
    print('sub&pos', p, 'on', v[subf & (posf == p)].min().round(3), v[subf & (posf == p)].max().round(3), ' add same pos', v[~subf & (posf == p)].min().round(3), v[~subf & (posf == p)].max().round(3), ' others max|.|', np.abs(v[posf != p]).max().round(3))

qs, ks = scores(B1o, run(m0, ss))
Ss = (qs[:, 7:11] @ ks.transpose(-1, -2)) / 32 ** 0.5
msk = torch.tril(torch.ones(12, 12, dtype=torch.bool))[7:11]
T = {7: 6, 8: 5, 9: 4, 10: 4}
for i, p in enumerate(range(7, 11)):
    sc_ = Ss[:, i]; allowed = msk[i]
    others = sc_[:, allowed].clone(); tgt = sc_[:, T[p]]
    gap = (others.max(-1).values - tgt)
    print('pos', p, 'orig HS: max competitor - target score: mean %.2f max %.2f' % (gap.mean(), gap.max()))
