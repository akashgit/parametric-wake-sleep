import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
for i in range(2):
    Wq, bq, Wk, bk, Wv, bv = qkv(i)
    g1 = sd[f'blocks.{i}.ln1.weight']; Wo = sd[f'blocks.{i}.proj.weight']
    for h in range(H):
        sl = slice(h * DH, (h + 1) * DH)
        OV = Wo[:, sl] @ Wv[sl] * g1[None, :]
        QK = (Wq[sl] * g1).T @ (Wk[sl] * g1) / np.sqrt(DH)
        s = np.linalg.svd(OV, compute_uv=False)
        sq = np.linalg.svd(QK, compute_uv=False)
        print(f'blk{i} h{h} OV sv top5', s[:5], 'min', s[31], '| QK sv top3', sq[:3], 'x128 ->', sq[0] * 128)
    fc = sd[f'blocks.{i}.fc.weight'] * sd[f'blocks.{i}.ln2.weight'][None]
    out = sd[f'blocks.{i}.out.weight']
    print(f'blk{i} fc*g sv', np.linalg.svd(fc, compute_uv=False)[:3], 'out sv', np.linalg.svd(out, compute_uv=False)[:3])
    print(' gammas ln1 mean/min/max', g1.mean(), g1.min(), g1.max())
print('lnf gamma', sd['lnf.weight'].mean(), 'head sv', np.linalg.svd(sd['head.weight'] * sd['lnf.weight'], compute_uv=False))
