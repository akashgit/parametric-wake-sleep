"""Exhaustive check of edited.pt through the official loader."""
import torch, numpy as np, model as M
torch.set_grad_enabled(False)
m = M.load("edited.pt")
print('MLP sizes', [b.fc.weight.shape[0] for b in m.blocks])
for seed in (123, 0, 1, 2):
    print('seed', seed, 'add', M.accuracy(m, M.PLUS, n=5000, seed=seed), 'sub', M.accuracy(m, M.MINUS, n=5000, seed=seed))
A, B = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij')
A, B = A.ravel(), B.ravel()
for op, mask in [(M.PLUS, np.ones_like(A, bool)), (M.MINUS, A >= B)]:
    a, b = A[mask], B[mask]
    wrong = 0
    for i in range(0, len(a), 50000):
        s = M.make(a[i:i+50000], b[i:i+50000], op)
        wrong += int((M.answer(m, s) != s[:, 8:]).any(1).sum())
    print('exhaustive', 'add' if op == M.PLUS else 'sub', 'pairs', len(a), 'wrong', wrong)
