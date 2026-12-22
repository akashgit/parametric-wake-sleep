from common import *
import build0, build1, build2, copy
A, Bv = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij'); A, Bv = A.ravel(), Bv.ravel()
def wrong(mm, op=10):
    out = []
    for i in range(0, len(A), 100000):
        s = model.make(A[i:i + 100000], Bv[i:i + 100000], op)
        out.append((mm(s[:, :11])[:, 7:11].argmax(-1) != s[:, 8:12]))
    w = torch.cat(out); return w.any(1).sum().item(), w.sum(0).tolist()
def free_pp(mm, fr):
    s_, _, _ = data(20000, 81, 10); RR = run(mm, s_)
    B = mm.blocks[1]
    gm = RR['h1'][:, 7:11, fr].mean((0, 1))
    pm = {p: B.out.weight[:, fr] @ (RR['h1'][:, p, fr].mean(0) - gm) for p in range(7, 11)}
    B.out.bias += B.out.weight[:, fr] @ gm
    B.out.weight[:, fr] = 0
    orig = B.forward
    def fwd(x, cache=None):
        y = orig(x, cache).clone()
        for p in range(7, min(11, x.shape[1])): y[:, p] += pm[p]
        return y
    B.forward = fwd
    return mm
import types
m = model.load('B.pt')
sa, _, _ = data(20000, 3, 10); R = run(m, sa)
B1o = m.blocks[1]
y = B1o.ln1(R['x1']); _, _, v = B1o.qkv(y).split(128, 2)
v = v.view(len(y), 12, 4, 32).transpose(1, 2)[:, 1]
yh = (R['att1'][:, 1] @ v).mean(0)
def patch_h1(mm):
    blk = mm.blocks[1]
    def patched(self, x, return_pattern=False):
        B, L, D = x.shape
        q, k, v = self.qkv(self.ln1(x)).split(D, 2)
        q, k, v = (t.view(B, L, self.h, D // self.h).transpose(1, 2) for t in (q, k, v))
        att = (q @ k.transpose(-1, -2)) / (D // self.h) ** 0.5
        att = att.masked_fill(torch.triu(torch.ones(L, L, dtype=torch.bool), 1), float("-inf")).softmax(-1)
        yy = att @ v; yy[:, 1] = yh[:L][None]
        yy = yy.transpose(1, 2).reshape(B, L, D)
        return (self.proj(yy), att) if return_pattern else self.proj(yy)
    blk.attn = types.MethodType(patched, blk); return mm
mh = patch_h1(copy.deepcopy(m))
build0.NO_COMP = False
ms = copy.deepcopy(m); info = build0.stage0(ms, verbose=False)
print('stage0 (no comp)', wrong(ms))
info1 = build1.stage1(ms, info, verbose=False)
print('stage1', wrong(ms))
print('stage1 + free210', wrong(free_pp(copy.deepcopy(ms), torch.load('order_L1.pt')[:210])))
import sys; sys.exit()
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
info1 = build1.stage1(m, info, verbose=False)
print('stage1', wrong(m))
for skip in [{'g', 'U', 'u'}, {'g'}]:
    build2.SKIP = skip
    mm = copy.deepcopy(m); info2 = build2.stage2(mm, info, info1, verbose=False)
    free = info2['free'].tolist()
    print('stage2 skip', skip, wrong(mm))
    m3 = copy.deepcopy(mm); m3.blocks[1].out.weight[:, free[:8]] = 0
    print('   without per-position pairs', wrong(m3))
