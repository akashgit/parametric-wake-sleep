"""Numbers backing report.md part 1 (how B adds).  Run: python3 report_checks.py"""
from common import *
from build1 import Designer
m = model.load('B.pt')
s, a, b = data(8000, 1234, model.PLUS)
R = run(m, s)
A0, A1 = R['att0'], R['att1']
print('== Layer 0: attention mass at answer position 7+i on a_i (pos 2-i) and b_i (pos 6-i), per head')
for h in range(4):
    row = []
    for i in range(3):
        p = 7 + i
        row.append('pos%d: a %.2f b %.2f' % (p, A0[:, h, p, 2 - i].mean(), A0[:, h, p, 6 - i].mean()))
    print('  L0H%d ' % h, ' | '.join(row), ' | pos10 max-mean-weight %.2f' % A0[:, h, 10, :11].mean(0).max())
# symmetry of the layer-0 attention output under swapping a and b
s2 = model.make(b, a, model.PLUS); R2 = run(m, s2)
ya, yb = (R['xa'] - R['x0'])[:, 7:10], (R2['xa'] - R2['x0'])[:, 7:10]
sym, asym = ((ya + yb) / 2), ((ya - yb) / 2)
print('  layer-0 attention output at pos 7..9: rms symmetric part %.3f, antisymmetric (a<->b) part %.3f'
      % (sym.pow(2).sum(-1).mean().sqrt(), asym.pow(2).sum(-1).mean().sqrt()))
print('== Layer 1: attention at answer position 7+i (i=1,2) on a_{i-1}, b_{i-1}, self, pos 3')
for h in range(4):
    row = []
    for i in (1, 2):
        p = 7 + i
        row.append('pos%d: a %.2f b %.2f self %.2f p3 %.2f' % (p, A1[:, h, p, 3 - i].mean(), A1[:, h, p, 7 - i].mean(), A1[:, h, p, p].mean(), A1[:, h, p, 3].mean()))
    print('  L1H%d ' % h, ' | '.join(row))
print('== Where the carry appears: linear (LDA) decodability on a held-out half, at answer position 7+i')
def decode(X, y, ncls):
    """shared-covariance Gaussian (LDA) classifier fit on one half, accuracy on the other half"""
    n = len(X) // 2; Xt, yt = X[:n], y[:n]
    mus = np.stack([Xt[yt == k].mean(0) for k in range(ncls)])
    Rr = Xt - mus[yt]; S = Rr.T @ Rr / len(Rr) + 1e-4 * np.eye(X.shape[1])
    W = np.linalg.solve(S, mus.T).T; c = -0.5 * (W * mus).sum(1)
    return ((X[n:] @ W.T + c).argmax(1) == y[n:]).mean()
for i in (1, 2):
    p = 7 + i
    cin = ((a % 10 ** i) + (b % 10 ** i)) >= 10 ** i
    smod = ((a // 10 ** i) % 10 + (b // 10 ** i) % 10) % 10
    dig = (smod + cin) % 10
    for nm, X in [('x1 (layer-1 input)', R['x1']), ('xb (after L1 attention)', R['xb'])]:
        Xp = X[:, p].numpy()
        print('  pos %d %-24s carry-in %.3f   s_i mod 10 %.3f   output digit %.3f' % (p, nm, decode(Xp, cin.astype(int), 2), decode(Xp, smod, 10), decode(Xp, dig, 10)))
print('== Mean-ablation of each head (mean over + data, per position): exact-match accuracy on 4000 + problems')
import copy, types
def head_ablate(layer, h):
    mm = copy.deepcopy(m); blk = mm.blocks[layer]
    x = R['x0'] if layer == 0 else R['x1']
    y = blk.ln1(x); _, _, v = blk.qkv(y).split(128, 2)
    v = v.view(len(y), 12, 4, 32).transpose(1, 2)[:, h]
    mu = ((A0 if layer == 0 else A1)[:, h] @ v).mean(0)
    def patched(self, x, return_pattern=False):
        B_, L, D = x.shape
        q, k, vv = self.qkv(self.ln1(x)).split(D, 2)
        q, k, vv = (t.view(B_, L, self.h, D // self.h).transpose(1, 2) for t in (q, k, vv))
        att = ((q @ k.transpose(-1, -2)) / (D // self.h) ** 0.5).masked_fill(torch.triu(torch.ones(L, L, dtype=torch.bool), 1), float('-inf')).softmax(-1)
        yy = att @ vv; yy[:, h] = mu[:L][None]
        yy = yy.transpose(1, 2).reshape(B_, L, D)
        return (self.proj(yy), att) if return_pattern else self.proj(yy)
    blk.attn = types.MethodType(patched, blk); return mm
st, _, _ = data(4000, 999, model.PLUS)
for layer in (0, 1):
    for h in range(4):
        mm = head_ablate(layer, h)
        pred = mm(st[:, :11])[:, 7:11].argmax(-1); ok = pred == st[:, 8:12]
        print('  L%dH%d ablated: per-digit acc' % (layer, h), ok.float().mean(0).numpy().round(3), ' all-4 %.3f' % ok.all(1).float().mean())
print('== Who writes the answer digit: direct logit attribution of the correct-vs-best-other margin at pos 7..10')
G = m.head.weight[:10] * m.lnf.weight[None]
x2 = R['x2'][:, 7:11]; sig = x2.std(-1, unbiased=False, keepdim=True)
tgt = s[:, 8:12]
def margin(comp):
    lg = ((comp - comp.mean(-1, keepdim=True)) / sig) @ G.T
    c = lg.gather(-1, tgt[..., None])[..., 0]
    return c.mean(0)
parts = {'embeddings': R['x0'], 'L0 attn': R['xa'] - R['x0'], 'MLP0': R['x1'] - R['xa'], 'L1 attn': R['xb'] - R['x1'], 'MLP1': R['x2'] - R['xb']}
for nm, comp in parts.items():
    lgc = ((comp[:, 7:11] - comp[:, 7:11].mean(-1, keepdim=True)) / sig) @ G.T
    corr = lgc.gather(-1, tgt[..., None])[..., 0] - lgc.mean(-1)
    print('  %-10s mean (correct logit - mean digit logit) per pos' % nm, corr.mean(0).numpy().round(2))
