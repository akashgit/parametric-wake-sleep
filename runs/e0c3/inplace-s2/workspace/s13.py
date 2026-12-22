import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0 = m.blocks[0]
z = torch.load('zminus.pt')
g, be = B0.ln1.weight, B0.ln1.bias
# choose e_minus so that LN(e_minus + p3) = g*z + be  -> e_minus = z*s - p3 (any scale s>0); use s=1 scale of typical x
s3 = (m.tok.weight[10] + m.pos.weight[3]).std(unbiased=False)
m.tok.weight[11] = z * s3 - m.pos.weight[3]
rng = np.random.default_rng(2)
N = 4000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
ss = model.make(a, b, 11); sa = ss.clone(); sa[:, 3] = 10
cs, ca = [], []
m(ss, cache=cs); m(sa, cache=ca)
att = cs[1]['attn']
print('sub attn to pos3 (mean, min) per head x pos 4..10')
for h in range(4):
    print(h, att[:, h, 4:11, 3].mean(0).numpy(), att[:, h, 4:11, 3].min(0).values.numpy())
print('add attn to pos3 max per head', [ca[1]['attn'][:, h, 4:11, 3].max(0).values.numpy() for h in range(4)])
print('sub acc', model.accuracy(m, 11), 'add acc', model.accuracy(m, 10))
