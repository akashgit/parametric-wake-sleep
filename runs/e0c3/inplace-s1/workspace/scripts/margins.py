"""Teacher-forced logit margins (correct minus best other) over ALL inputs, for B and the edit."""
from common import *
import os
mE = model.load(os.path.join(ROOT, 'edited.pt')); mE.eval(); mB = loadB()
def margins(m, op):
    A, Bv = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij'); A, Bv = A.ravel(), Bv.ravel()
    if op == model.MINUS:
        k = A >= Bv; A, Bv = A[k], Bv[k]
    res = []
    with torch.no_grad():
        for s in range(0, len(A), 100000):
            seqs = model.make(A[s:s + 100000], Bv[s:s + 100000], op)
            lg = m(seqs[:, :11])[:, 7:11]
            t = seqs[:, 8:12]
            corr = lg.gather(-1, t[..., None])[..., 0]
            lg2 = lg.scatter(-1, t[..., None], -1e30)
            res.append((corr - lg2.max(-1).values).min(0).values)
    return torch.stack(res).min(0).values.numpy()
np.set_printoptions(precision=2, suppress=True)
print("B      '+' min margin per answer position:", margins(mB, model.PLUS))
print("edited '+' min margin per answer position:", margins(mE, model.PLUS))
print("edited '-' min margin per answer position:", margins(mE, model.MINUS))
