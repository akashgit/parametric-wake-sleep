import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
for i in range(2):
    fc = sd['blocks.%d.fc.weight' % i]; fb = sd['blocks.%d.fc.bias' % i]
    w2, b2 = L(i, 'ln2')
    # effective affine functional on z (LN-normalised, mean-0): (fc*w2) centred, offset fc@b2+fb
    a = fc * w2; a = a - a.mean(1, keepdims=True); off = fc @ b2 + fb
    A = np.hstack([a, off[:, None]])
    An = A / np.linalg.norm(A, axis=1, keepdims=True)
    C = An @ An.T; np.fill_diagonal(C, 0)
    print('block', i, 'max pair cos', C.max(), 'min', C.min())
    idx = np.dstack(np.unravel_index(np.argsort(-C.ravel())[:10:2], C.shape))[0]
    print(' top pairs', [(int(x), int(y), round(C[x, y], 3)) for x, y in idx])
