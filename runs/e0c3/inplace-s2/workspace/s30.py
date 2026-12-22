from common import *
import build0, build1, copy
m0 = model.load('B.pt')
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
ms0 = copy.deepcopy(m)
info1 = build1.stage1(m, info, verbose=False)
def digerr(mm, op=10):
    s, a, b = data(6000, 777, op)
    pred = mm(s)[:, 7:11].argmax(-1)
    bad = pred != s[:, 8:12]
    return bad.float().mean(0).numpy().round(4), round(bad.any(1).float().mean().item(), 4)
print('stage0', digerr(ms0))
print('stage1', digerr(m))
import types
m0 = model.load('B.pt'); B1o = m0.blocks[1]
sa, _, _ = data(8000, 3, 10); R = run(m0, sa)
with torch.no_grad():
    y = B1o.ln1(R['x1']); _, _, v = B1o.qkv(y).split(128, 2)
    v = v.view(len(y), 12, 4, 32).transpose(1, 2)[:, 1]
    yh = (R['att1'][:, 1] @ v).mean(0)
    WoH = B1o.proj.weight[:, 32:64]
    yhb = (R['att1'][:, 1] @ v)[:, 7:11].reshape(-1, 32).mean(0)
# per-position correction to stage1 model: add WoH@(yh[p]-yhb) at position p via hook
def mk(mm):
    blk = mm.blocks[1]; orig = blk.attn
    def patched(x, return_pattern=False):
        o, att = orig(x, True)
        o = o.clone()
        for p in range(7, min(11, x.shape[1])): o[:, p] += WoH @ (yh[p] - yhb)
        return (o, att) if return_pattern else o
    blk.attn = patched
    return mm
print('stage1 + exact perpos H1', digerr(mk(copy.deepcopy(m))))

def free_units(mm, k):
    fr = torch.load('order_L1.pt')[:k]
    s_, _, _ = data(6000, 81, 10); RR = run(mm, s_)
    mean = RR['h1'][:, 7:11, fr].mean((0, 1)); B = mm.blocks[1]
    B.out.bias += B.out.weight[:, fr] @ mean; B.out.weight[:, fr] = 0
    return mm
for k in (150, 180, 210):
    print('stage1 + free', k, digerr(free_units(copy.deepcopy(m), k)))
# per-position mean version
def free_pp(mm, fr):
    s_, _, _ = data(6000, 81, 10); RR = run(mm, s_)
    B = mm.blocks[1]
    pm = {p: B.out.weight[:, fr] @ RR['h1'][:, p, fr].mean(0) for p in range(7, 11)}
    B.out.weight[:, fr] = 0
    orig = B.forward
    def fwd(x, cache=None):
        y = orig(x, cache).clone()
        for p in range(7, min(11, x.shape[1])): y[:, p] += pm[p]
        return y
    B.forward = fwd
    return mm
fr = torch.load('order_L1.pt')[:210]
print('stage1 + free210 per-position mean', digerr(free_pp(copy.deepcopy(m), fr)))
# importance recomputed on the stage-1 model
s_, _, _ = data(6000, 81, 10); RR = run(m, s_)
h = RR['h1'][:, 7:11]
imp = (h - h.mean(0, keepdim=True)).pow(2).mean((0, 1)).sqrt() * m.blocks[1].out.weight.norm(dim=0)
Gh = m.head.weight[:10] * m.lnf.weight[None]; Gh = Gh - Gh.mean(0, keepdim=True)
Lw = Gh @ m.blocks[1].out.weight            # (10, 512) logit contribution per unit activation
dev = (h - h.mean(0, keepdim=True))          # (N,4,512)
imp = (dev.pow(2).mean((0, 1)) * Lw.pow(2).sum(0)).sqrt()
o2 = torch.argsort(imp)
torch.save(o2, 'order_L1_s1.pt')
for k in (210, 230):
    print('stage1 + free', k, '(new order, pooled)', digerr(free_units(copy.deepcopy(m), k) if False else None) if False else '', end='')
    mm = copy.deepcopy(m); fr2 = o2[:k]
    mean = RR['h1'][:, 7:11, fr2].mean((0, 1)); B = mm.blocks[1]
    B.out.bias += B.out.weight[:, fr2] @ mean; B.out.weight[:, fr2] = 0
    print(digerr(mm))
    print('   per-position', digerr(free_pp(copy.deepcopy(m), fr2)))
import sys; sys.exit()
def mk_after(mm, where):
    blk = mm.blocks[1] if where != 'mlp0' else mm.blocks[0]
    orig = blk.forward
    def fwd(x, cache=None):
        y = orig(x, cache)
        y = y.clone()
        for p in range(7, min(11, x.shape[1])): y[:, p] += WoH @ (yh[p] - yhb)
        return y
    blk.forward = fwd
    return mm
print('stage1 + exact perpos after MLP1', digerr(mk_after(copy.deepcopy(m), 'mlp1')))
print('stage1 + exact perpos after layer0', digerr(mk_after(copy.deepcopy(m), 'mlp0')))
