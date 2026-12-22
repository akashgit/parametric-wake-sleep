from common import *
from stageC import build_stageC, CFGC
sdC, iA, iB, iC = build_stageC()
mC = model.GPT(); mC.load_state_dict(sdC); mC.eval()
F = iC['F'].float(); ix = iC['ix']
a, b, sm = data(2000, seed=41, op=model.MINUS)
D = CFGC['D']
W = sdC['blocks.1.qkv.weight']; bb = sdC['blocks.1.qkv.bias']; g = sdC['blocks.1.ln1.weight']; be = sdC['blocks.1.ln1.bias']
with torch.no_grad():
    x = pre_attn1(mC, sm[:, :11]); xn = normed(x)
    xf = xn @ F @ F.T; xr = xn - xf
    def qk(z, bias=True):
        o = (z * g) @ W.T + ((be @ W.T + bb) if bias else 0)
        q, k, v = o.split(128, -1); return q[..., D*32:(D+1)*32], k[..., D*32:(D+1)*32]
    qa, ka = qk(xn); qf_, kf_ = qk(xf)
print('nonfeature norm per pos', xr.norm(dim=-1).mean(0).numpy().round(5))
A = digits(a); Bt = digits(b)
phi = (xn @ F).numpy()
for P in (7, 8, 9):
    i = P - 7; w = 13 - P
    def sdf(q, k): return ((q[:, P] * k[:, 3]).sum(-1) - (q[:, P] * k[:, w]).sum(-1)).numpy() / 32 ** .5
    want = CFGC['kappa'] * (A[:, i] - Bt[:, i])
    print(P, 'all', np.std(sdf(qa, ka) - want).round(3), 'featonly', np.std(sdf(qf_, kf_) - want).round(3), (sdf(qf_, kf_) - want).mean().round(3))
    print('  worker phi std', phi[:, w].std(0).round(3))
    print('  hub phi std', phi[:, 3].std(0).round(3))
    print('  query phi std', phi[:, P].std(0).round(3))
print(iC['names'])
