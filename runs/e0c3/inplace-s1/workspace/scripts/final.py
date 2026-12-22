"""Build the edit, save edited.pt, reload with model.load and verify exhaustively (greedy decoding, as model.accuracy)."""
import sys, os
from common import *
from stageD import build_stageD

out = os.path.join(ROOT, 'edited.pt')
if '--eval-only' not in sys.argv:
    sd, _ = build_stageD()
    torch.save({k: v.contiguous() for k, v in sd.items()}, out)
m = model.load(out); m.eval()
print('loaded', type(m).__name__, 'mlp widths', [blk.fc.out_features for blk in m.blocks])
print('model.accuracy  add:', model.accuracy(m, model.PLUS), ' sub:', model.accuracy(m, model.MINUS))

def exhaustive(op):
    A, Bv = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij')
    A, Bv = A.ravel(), Bv.ravel()
    if op == model.MINUS:
        keep = A >= Bv; A, Bv = A[keep], Bv[keep]
    wrong = 0; ex = []
    for s in range(0, len(A), 50000):
        seqs = model.make(A[s:s + 50000], Bv[s:s + 50000], op)
        ok = (model.answer(m, seqs) == seqs[:, 8:]).all(1)
        wrong += int((~ok).sum())
        if (~ok).any() and len(ex) < 10:
            idx = (~ok).nonzero()[:, 0][:10 - len(ex)]
            ex += [(int(A[s + i]), int(Bv[s + i])) for i in idx]
    return len(A), wrong, ex

for op, name in ((model.PLUS, 'add'), (model.MINUS, 'sub')):
    n, w, ex = exhaustive(op)
    print(f'exhaustive {name}: {n - w}/{n} correct ({(n - w) / n:.6f}); examples of errors: {ex}')
