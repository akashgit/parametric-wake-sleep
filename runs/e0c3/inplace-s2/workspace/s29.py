from common import *
m = model.load('B.pt'); m.load_state_dict(torch.load('edited.pt'))
for op in (10, 11):
    s, a, b = data(6000, 777, op)
    R = run(m, s)
    pred = R['logits'][:, 7:11].argmax(-1)
    tgt = s[:, 8:12]
    bad = (pred != tgt)
    print('op', op, 'per-digit err', bad.float().mean(0).numpy().round(4), 'seq err', bad.any(1).float().mean().item())
    idx = torch.nonzero(bad.any(1)).flatten()[:15]
    for i in idx: print('  ', int(a[i]), int(b[i]), 'tgt', tgt[i].tolist(), 'pred', pred[i].tolist())
