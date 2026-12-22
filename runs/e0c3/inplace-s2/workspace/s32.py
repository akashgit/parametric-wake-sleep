from common import *
import build0, build1, build2, copy
def digerr(mm, op=10):
    s, a, b = data(6000, 777, op)
    R = run(mm, s); pred = R['logits'][:, 7:11].argmax(-1)
    bad = pred != s[:, 8:12]
    return bad.float().mean(0).numpy().round(4), round(bad.any(1).float().mean().item(), 4)
m0 = model.load('B.pt')
order = torch.load('order_L1.pt')
sa, _, _ = data(8000, 3, 10)
R = run(m0, sa)
# (1) free 210 L1 units (mean over positions 7..10, pooled)
def free_units(mm, k):
    fr = order[:k]
    mean = R['h1'][:, 7:11, fr].mean((0, 1))
    B1 = mm.blocks[1]
    with torch.no_grad():
        B1.out.bias += B1.out.weight[:, fr] @ mean
        B1.out.weight[:, fr] = 0
mm = copy.deepcopy(m0); free_units(mm, 210); print('free210', digerr(mm))
# (2) H1 per-position exact mean ablation
import types
B1o = m0.blocks[1]
with torch.no_grad():
    y = B1o.ln1(R['x1']); _, _, v = B1o.qkv(y).split(128, 2)
    v = v.view(len(y), 12, 4, 32).transpose(1, 2)[:, 1]
    yh = (R['att1'][:, 1] @ v).mean(0)      # (12, 32) per-position mean
def patched(self, x, return_pattern=False):
    B, L, D = x.shape
    q, k, v = self.qkv(self.ln1(x)).split(D, 2)
    q, k, v = (t.view(B, L, self.h, D // self.h).transpose(1, 2) for t in (q, k, v))
    att = (q @ k.transpose(-1, -2)) / (D // self.h) ** 0.5
    att = att.masked_fill(torch.triu(torch.ones(L, L, dtype=torch.bool), 1), float("-inf")).softmax(-1)
    yy = att @ v
    yy[:, 1] = yh[:L][None]
    yy = yy.transpose(1, 2).reshape(B, L, D)
    return (self.proj(yy), att) if return_pattern else self.proj(yy)
mm = copy.deepcopy(m0); mm.blocks[1].attn = types.MethodType(patched, mm.blocks[1]); print('H1 perpos mean', digerr(mm))
free_units(mm, 210); print('H1 perpos + free210', digerr(mm))
