import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
print([k for k in sd if 'ln' in k or 'head' in k])
Wh = sd['head.weight']; wf, bf = sd['lnf.weight'], sd['lnf.bias']
A = Wh * wf
C = np.eye(128) - 1/128
A = A @ C
print('bias logits', np.round(Wh @ bf, 2))
Ad = A[:10] - A[:10].mean(0)
print('sv of digit-centered A', np.round(np.linalg.svd(Ad, compute_uv=False), 2))
# best achievable margin for quadratic envelope at W' = c (+0.1): logits_d = sqrt128 * A_d . v/|v|
for Wp in [0, 4.5, 9, 9.1]:
    Ld = np.array([d * Wp - d * d / 2 for d in range(10)]); Ld -= Ld.mean()
    v = np.linalg.pinv(Ad) @ Ld
    sc = np.sqrt(128) / np.linalg.norm(v)
    lg = sc * (Ad @ v)
    print(Wp, 'scale', round(sc, 3), 'top-2 gap', round(np.sort(lg)[-1] - np.sort(lg)[-2], 3))
