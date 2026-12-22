"""Reproduces the checkable claims about how B adds (report section 1)."""
from common import *
m = loadB()
a, b, s = data(4000, seed=123)
_, c = run(m, s)
np.set_printoptions(precision=2, suppress=True, linewidth=160)
lab = ['a2', 'a1', 'a0', 'op', 'b2', 'b1', 'b0', '=', 'c0', 'c1', 'c2']
for L in (0, 1):
    att = c[L + 1]['attn'].mean(0)                    # heads x q x k
    print(f'--- layer {L}: mean attention (rows: query position; top keys with weight >= 0.1)')
    for q in range(4, 11):
        row = []
        for h in range(4):
            w = att[h, q]
            top = [f'{lab[k]}:{float(w[k]):.2f}' for k in w.argsort(descending=True)[:3] if w[k] >= 0.1]
            row.append(f'H{h} ' + ' '.join(top))
        print(f'  q={lab[q]:>2s} | ' + ' | '.join(row))
# linear decodability (R^2 of least-squares probe on held-out half) of sum digit / carry at worker and answer positions
A, Bd = digits(a), digits(b)
S = a + b
def probe(X, y):
    X = torch.cat([X, torch.ones(len(X), 1)], 1).double(); y = torch.tensor(y, dtype=torch.float64)
    n = len(X) // 2
    Y = torch.nn.functional.one_hot(y.long(), int(y.max()) + 1).double()
    W = torch.linalg.lstsq(X[:n], Y[:n]).solution
    return float(((X[n:] @ W).argmax(1) == y[n:].long()).double().mean())
r1 = c[1]['resid']
for i in range(3):
    t = A[:, i] + Bd[:, i]
    wpos = 6 - i
    print(f'after block 0 at worker pos {wpos} ({lab[wpos]}): probe acc  (a_{i}+b_{i}) mod 10: {probe(r1[:, wpos], t % 10):.3f}   [a_{i}+b_{i}>=10]: {probe(r1[:, wpos], (t >= 10).astype(int)):.3f}')
# carry rule from the emitted token
Cd = s[:, 8:12].numpy()
for i in range(3):
    k_true = ((A[:, :i + 1] * 10 ** np.arange(i + 1)).sum(1) + (Bd[:, :i + 1] * 10 ** np.arange(i + 1)).sum(1) >= 10 ** (i + 1))
    k_rule = Cd[:, i] < A[:, i] + Bd[:, i]
    print(f'carry out of digit {i}: [c_{i} < a_{i}+b_{i}] equals the true carry in {float((k_true == k_rule).mean()):.4f} of cases')
# head ablations (zero a head's output) -> exact-match addition accuracy
def ablate(L, h):
    sd = {k: v.clone() for k, v in m.state_dict().items()}
    sd[f'blocks.{L}.proj.weight'][:, h * 32:(h + 1) * 32] = 0
    mm = model.GPT(); mm.load_state_dict(sd); mm.eval()
    return model.accuracy(mm, model.PLUS, n=2000)
print('head ablation (zero output) -> add acc:', {f'L{L}H{h}': round(ablate(L, h), 3) for L in (0, 1) for h in range(4)})
# direct logit attribution of the correct-digit logit (relative to mean over digits) at answer positions
with torch.no_grad():
    out = []; m(s[:, :11], out)
    xf = out[-1]['resid']
    mu = xf.mean(-1, keepdim=True); sdv = xf.std(-1, unbiased=False, keepdim=True)
    Wh = m.head.weight * m.lnf.weight
    comps = {'emb': out[0]['resid'], 'attn0': None, 'mlp0': None, 'attn1': None, 'mlp1': None}
    x0 = out[0]['resid']; a0 = m.blocks[0].attn(x0); x1 = x0 + a0; m0 = out[1]['resid'] - x1
    a1 = m.blocks[1].attn(out[1]['resid']); m1 = out[2]['resid'] - out[1]['resid'] - a1
    comps = dict(emb=x0, attn0=a0, mlp0=m0, attn1=a1, mlp1=m1)
    tgt = s[:, 8:12]
    for P in range(7, 11):
        res = {}
        for n, v in comps.items():
            z = (v[:, P] - v[:, P].mean(-1, keepdim=True)) / sdv[:, P]
            lg = z @ Wh[:10].T
            res[n] = round(float((lg.gather(1, tgt[:, P - 7:P - 6]) [:, 0] - lg.mean(1)).mean()), 2)
        print(f'DLA at answer position {P} (correct-digit logit minus digit mean):', res)
