import numpy as np, torch
from safetensors import safe_open
T = 248072
f = safe_open('/home/USER/wsp/edits/think2_loopexit/model.safetensors', 'pt'); g = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
Ws = f.get_tensor('lm_head.weight')[T].float(); W0 = g.get_tensor('lm_head.weight')[T].float()
p = torch.load('probe_v3.pt'); rowf = W0 + 4.0 * (p['d'] - p['theta'] * p['v'])
H = torch.tensor(np.load('read_r2.npz')['L23'][::50].astype(np.float32))
a, b = H @ Ws, H @ rowf
print('max abs logit diff bf16 vs f32: %.3f  mean %.3f' % ((a - b).abs().max(), (a - b).abs().mean()))
E = f.get_tensor('model.language_model.embed_tokens.weight'); print('emb T == orig </think>:', torch.equal(E[T], g.get_tensor('model.language_model.embed_tokens.weight')[T]))
