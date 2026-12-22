"""Verify edited.pt: official model.accuracy on fresh seeds, plus exhaustive evaluation over all pairs.
(Teacher-forced exact match == greedy exact match: the first wrong digit is always predicted from a correct prefix.)"""
import torch, numpy as np, model
torch.set_grad_enabled(False)
m = model.load('edited.pt')
for seed in (1, 2024, 99991):
    print('seed', seed, 'add', model.accuracy(m, model.PLUS, n=20000, seed=seed), 'sub', model.accuracy(m, model.MINUS, n=20000, seed=seed))
A, Bv = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij'); A, Bv = A.ravel(), Bv.ravel()
for op, mask in [(model.PLUS, np.ones_like(A, bool)), (model.MINUS, A >= Bv)]:
    a, b = A[mask], Bv[mask]
    bad = []
    for i in range(0, len(a), 50000):
        s = model.make(a[i:i + 50000], b[i:i + 50000], op)
        pred = m(s[:, :11])[:, 7:11].argmax(-1)
        wrong = (pred != s[:, 8:12]).any(1)
        bad += [(int(x), int(y)) for x, y in zip(a[i:i + 50000][wrong.numpy()], b[i:i + 50000][wrong.numpy()])]
    print('op', '+' if op == model.PLUS else '-', 'exhaustive: %d / %d wrong (acc %.5f)' % (len(bad), len(a), 1 - len(bad) / len(a)), 'examples', bad[:10])
