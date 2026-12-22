"""Evidence for the 'how B adds' section (original B.pt, addition only)."""
import torch, numpy as np, model
torch.manual_seed(0)
m = model.load('B.pt')
rng = np.random.default_rng(0)
N = 6000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, model.PLUS)
cache = []
with torch.no_grad(): m(s[:, :11], cache=cache)
ad = np.stack([(a // 10 ** k) % 10 for k in range(3)], 1); bd = np.stack([(b // 10 ** k) % 10 for k in range(3)], 1)
S = ad + bd
cin = np.zeros((N, 4), int)
for k in range(1, 4): cin[:, k] = ((a % 10 ** k) + (b % 10 ** k)) >= 10 ** k


def centroid_acc(X, y):
    """nearest-class-mean classifier, fit on first half, scored on second half"""
    X = X.double(); h = len(X) // 2
    cls = np.unique(y[:h])
    mu = torch.stack([X[:h][torch.tensor(y[:h] == c)].mean(0) for c in cls])
    pred = cls[torch.cdist(X[h:], mu).argmin(1).numpy()]
    return (pred == y[h:]).mean()


x1 = cache[1]['resid']      # after block 0
x2 = cache[2]['resid']      # after block 1
blk0 = m.blocks[0]
with torch.no_grad():
    x0 = m.tok(s[:, :11]) + m.pos(torch.arange(11))
    a0out = blk0.attn(x0)
for k in range(3):
    p = 7 + k
    print(f'pos {p} (predicts c{k}):')
    print(f'   layer-0 attn output: decode a_k+b_k (19 classes) {centroid_acc(a0out[:, p], S[:, k]):.3f}; decode a_k alone {centroid_acc(a0out[:, p], ad[:, k]):.3f}; decode b_k alone {centroid_acc(a0out[:, p], bd[:, k]):.3f}')
    print(f'   after block 0: a_k+b_k {centroid_acc(x1[:, p], S[:, k]):.3f}, carry-out [s>=10] {centroid_acc(x1[:, p], (S[:, k] >= 10).astype(int)):.3f}, carry-in {centroid_acc(x1[:, p], cin[:, k]):.3f}')
    print(f'   after block 1: carry-in {centroid_acc(x2[:, p], cin[:, k]):.3f}')
# causal check: block attention from pos 8 to pos 7 in layer 1 (all heads) and measure c1 accuracy split by carry
class Abl(torch.nn.Module):
    pass
def run_with_block(qpos, kpos, layer, heads=(0, 1, 2, 3)):
    blk = m.blocks[layer]
    orig = blk.attn
    def attn(x, return_pattern=False):
        B_, L, D_ = x.shape
        q, k, v = blk.qkv(blk.ln1(x)).split(D_, 2)
        q, k, v = (t.view(B_, L, blk.h, D_ // blk.h).transpose(1, 2) for t in (q, k, v))
        att = (q @ k.transpose(-1, -2)) / (D_ // blk.h) ** 0.5
        mask = torch.triu(torch.ones(L, L, dtype=torch.bool), 1)
        att = att.masked_fill(mask, float('-inf'))
        if qpos < L:
            for h in heads: att[:, h, qpos, kpos] = float('-inf')
        att = att.softmax(-1)
        y = (att @ v).transpose(1, 2).reshape(B_, L, D_)
        return (blk.proj(y), att) if return_pattern else blk.proj(y)
    blk.attn = attn
    try:
        pred = model.answer(m, s)
    finally:
        blk.attn = orig
    return pred
pred = run_with_block(8, 7, 1)
ok = (pred[:, 1] == s[:, 9]).numpy()
print('layer-1 attention 8->7 blocked: c1 acc when carry-in=1: %.3f, when carry-in=0: %.3f' % (ok[cin[:, 1] == 1].mean(), ok[cin[:, 1] == 0].mean()))
pred = run_with_block(9, 8, 1)
ok = (pred[:, 2] == s[:, 10]).numpy()
print('layer-1 attention 9->8 blocked: c2 acc when carry-in=1: %.3f, when carry-in=0: %.3f' % (ok[cin[:, 2] == 1].mean(), ok[cin[:, 2] == 0].mean()))
