"""Exhaustive float32 evaluation of edited.pt using the official loader."""
import torch, numpy as np, model
m = model.load('edited.pt')
print('fc sizes', [m.blocks[i].fc.weight.shape[0] for i in range(2)])
print('official accuracy(): add', model.accuracy(m, model.PLUS), 'sub', model.accuracy(m, model.MINUS))
for seed in (0, 1, 2):
    print(' seed', seed, 'add', model.accuracy(m, model.PLUS, n=5000, seed=seed), 'sub', model.accuracy(m, model.MINUS, n=5000, seed=seed))


def exhaustive(op):
    A, B = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij')
    A, B = A.ravel(), B.ravel()
    if op == model.MINUS:
        keep = A >= B; A, B = A[keep], B[keep]
    wrong = 0
    for i in range(0, len(A), 50000):
        s = model.make(A[i:i + 50000], B[i:i + 50000], op)
        wrong += int((model.answer(m, s) != s[:, 8:]).any(1).sum())
    return wrong, len(A)


for op, nm in ((model.PLUS, 'add'), (model.MINUS, 'sub')):
    w, n = exhaustive(op)
    print(f'exhaustive {nm}: {n - w}/{n} correct ({(n - w) / n:.6f})')
