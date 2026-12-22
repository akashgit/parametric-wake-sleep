from common import *
from stageC import build_stageC, CFGC
from stageB import build_stageB
sdC, iA, iB, iC = build_stageC()
sdB, _, _ = build_stageB()
m0 = loadB(); _, _, sp = data(3000, seed=5)
with torch.no_grad(): ref = m0(sp[:, :11])[:, 7:]
for h in range(4):
    sd = {k: v.clone() for k, v in sdB.items()}
    W = sd['blocks.1.qkv.weight']; Wc = sdC['blocks.1.qkv.weight']; b = sd['blocks.1.qkv.bias']; bc = sdC['blocks.1.qkv.bias']
    for kind in range(3):
        r = slice(kind * 128 + h * 32, kind * 128 + (h + 1) * 32)
        W[r] = Wc[r]; b[r] = bc[r]
        mm = model.GPT(); mm.load_state_dict(sd); mm.eval()
        with torch.no_grad(): d = (mm(sp[:, :11])[:, 7:] - ref).abs().max()
        print('head', h, 'qkv'[kind], 'cumulative max logit diff', float(d))
# junk in D scores
mC = model.GPT(); mC.load_state_dict(sdC); mC.eval()
a, b, sm = data(2000, seed=41, op=model.MINUS)
with torch.no_grad():
    x = pre_attn1(mC, sm[:, :11]); l = mC.blocks[1].ln1(x)
    q, k, v = mC.blocks[1].qkv(l).split(128, 2)
D = CFGC['D']
qd = q[:, :, D * 32:(D + 1) * 32]; kd = k[:, :, D * 32:(D + 1) * 32]
A = digits(a); Bt = digits(b)
for P in (7, 8, 9):
    i = P - 7
    s_h = (qd[:, P] * kd[:, 3]).sum(-1) / 32 ** 0.5; s_w = (qd[:, P] * kd[:, 13 - P]).sum(-1) / 32 ** 0.5
    want = CFGC['kappa'] * (A[:, i] - Bt[:, i])
    diff = (s_h - s_w).numpy()
    print('P', P, 'score diff - design: mean', float((diff - want).mean()), 'std', float((diff - want).std()), 'scores hub mean', float(s_h.mean()))
