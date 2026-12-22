"""Borrow-head score difference (worker - hub) vs design K(c+b-a-1/2), and its per-feature junk decomposition."""
from common import *
from stageC import build_stageC, CFGC
sdC, iA, iB, iC = build_stageC()
mC = model.GPT(); mC.load_state_dict(sdC); mC.eval()
F = iC['F'].float(); names = iC['names']
a, b, sm = data(4000, seed=41, op=model.MINUS)
H = CFGC['Bh']; K = CFGC['K']
W = sdC['blocks.1.qkv.weight']; bb = sdC['blocks.1.qkv.bias']; g = sdC['blocks.1.ln1.weight']; be = sdC['blocks.1.ln1.bias']
with torch.no_grad():
    xn = normed(pre_attn1(mC, sm[:, :11]))
    o = (xn * g) @ W.T + (be @ W.T + bb)
    q, k, v = o.split(128, -1); q = q[..., H*32:(H+1)*32]; k = k[..., H*32:(H+1)*32]
A = digits(a); Bt = digits(b); Ct = sm[:, 8:11].numpy()
phi = xn @ F
for P in (8, 9):
    i = P - 7; w = 14 - P
    d = ((q[:, P] * k[:, w]).sum(-1) - (q[:, P] * k[:, 3]).sum(-1)).numpy() / 32 ** .5
    want = K * (Ct[:, i - 1] + Bt[:, i - 1] - A[:, i - 1] - 0.5)
    err = d - want
    print('P', P, 'err mean', err.mean().round(3), 'std', err.std().round(3), 'max', np.abs(err).max().round(3))
    # regress error on feature deviations (diagnostic only)
    X = torch.cat([phi[:, P], phi[:, w], phi[:, 3]], 1).numpy()
    X = X - X.mean(0)
    coef, *_ = np.linalg.lstsq(X, err - err.mean(), rcond=None)
    contrib = np.abs(X * coef).std(0)
    top = np.argsort(-contrib)[:6]
    lab = [f'{["q", "worker", "hub"][t // 16]}:{names[t % 16]}' for t in top]
    print('   largest junk sources:', list(zip(lab, contrib[top].round(3))))
