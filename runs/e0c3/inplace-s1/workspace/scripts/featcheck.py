from common import *
from stageB import build_stageB, CFGB
sd, iA, iB = build_stageB()
m = model.GPT(); m.load_state_dict(sd); m.eval()
fd = iB['feat_dir']; names = list(fd); F = torch.stack([fd[n] for n in names], 1).double()
a, b, s = data(3000, seed=31, op=model.MINUS)
phi = normed(pre_attn1(m, s[:, :11]).double()) @ F
Bt = digits(b)
tau = CFGB['tau_c']
for p, j in ((4, 2), (5, 1), (6, 0)):
    for n in ('bt4', 'bt5', 'bt6', 'tok_t'):
        k = names.index(n)
        want = tau * (Bt[:, j] + 1.0) if (n == f'bt{p}' or n == 'tok_t') else 0 * Bt[:, j]
        print('pos', p, n, 'max err', float((phi[:, p, k] - torch.tensor(want)).abs().max()), 'mean', float(phi[:, p, k].mean()))
for p in (4, 5, 6):
    r = phi[:, p, names.index('tok_t')] / (s[:, p].double() + 1)
    print('pos', p, 'tok_t/(token+1): min', float(r.min()), 'max', float(r.max()), ' b-digit==token frac', float((torch.tensor(Bt[:, 6 - p]) == s[:, p]).double().mean()))
for P in (7, 8, 9, 10):
    print('P', P, 'bt feats', phi[:, P, [names.index(n) for n in ('bt4', 'bt5', 'bt6')]].abs().max(0).values.numpy())
