import torch, numpy as np, model as M
torch.set_grad_enabled(False)
m = M.load('B.pt')
E = m.tok.weight[:10].numpy()
Ec = E - E.mean(0)
U, S, Vt = np.linalg.svd(Ec, full_matrices=False)
print('digit emb sing vals', S.round(2))
print('PC coords:\n', (Ec @ Vt[:4].T).round(2))
# numeric direction: least-norm w with w.E_d = d (centered)
# L0 attention weight on a0 vs (a0,b0), per head at q=7
a0 = np.repeat(np.arange(10), 10); b0 = np.tile(np.arange(10), 10)
a = a0 + 100 * 3 + 10 * 4; b = b0 + 100 * 5 + 10 * 6
s = M.make(a, b, M.PLUS)
cache = []
m(s[:, :11], cache)
att = cache[1]['attn']
for h in range(4):
    print('head', h, 'weight on a0 (rows a0, cols b0) at q=7')
    print(att[:, h, 7, 2].reshape(10, 10).numpy().round(2))
