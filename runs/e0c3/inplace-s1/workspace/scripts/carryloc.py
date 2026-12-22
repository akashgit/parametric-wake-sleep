"""Where is the carry k_i (needed for digit i+1) available at answer position 8+i?  Probe before/after MLP0 and after block 1."""
from common import *
m = loadB()
a, b, s = data(8000, seed=5)
A, Bd = digits(a), digits(b)
with torch.no_grad():
    x0 = m.tok(s[:, :11]) + m.pos(torch.arange(11)); y0 = x0 + m.blocks[0].attn(x0)
    x1 = m.blocks[0](x0); y1 = x1 + m.blocks[1].attn(x1)
def probe(X, y):
    X = torch.cat([X, torch.ones(len(X), 1)], 1).double(); y = torch.tensor(y.astype(int))
    n = len(X) // 2
    Y = torch.nn.functional.one_hot(y, int(y.max()) + 1).double()
    W = torch.linalg.lstsq(X[:n], Y[:n]).solution
    return round(float(((X[n:] @ W).argmax(1) == y[n:]).double().mean()), 4)
k = [None] * 3
k[0] = (A[:, 0] + Bd[:, 0] >= 10)
k[1] = (A[:, 1] + Bd[:, 1] + k[0] >= 10)
k[2] = (A[:, 2] + Bd[:, 2] + k[1] >= 10)
for i in range(3):
    P = 8 + i
    print(f'pos {P} (input c{i}): carry k{i} probe acc  before MLP0 {probe(y0[:, P], k[i])}  after MLP0 {probe(x1[:, P], k[i])}  before MLP1 {probe(y1[:, P], k[i])}')
print('also: at pos 8, k0 = [c0 < a0] holds in', float(((s[:, 8].numpy() < A[:, 0]) == k[0]).mean()), 'of cases')
