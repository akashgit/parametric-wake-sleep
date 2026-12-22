"""Pos-10 check: residual there is dominated by the designed '0' vector v0 (|.|=1e4); natural MLP1 units then see an
essentially fixed input direction.  Evaluate their response to that designed direction (algebra on my vector)."""
import sys, pickle; sys.path.insert(0, '/tmp/w')
import numpy as np, torch
n = dict((k, v.double().numpy()) for k, v in torch.load('/tmp/w/edited_candidate.pt').items())
st = pickle.load(open('/tmp/w/st_build2.pkl', 'rb'))
R = np.sqrt(128.); Cc = np.eye(128) - 1/128
def ln(x, w, b):
    xc = x - x.mean(); return xc / np.sqrt((xc**2).mean() + 1e-5) * w + b
rep0 = st['rep0']
out0 = n['blocks.0.out.weight']; fc0 = n['blocks.0.fc.weight']
# the pos-10 receiver unit is the last receiver unit; find the designed '0' vector = largest-norm out column among rep0 with VL0 pattern
H, wf, bf = n['head.weight'], n['lnf.weight'], n['lnf.bias']
best = (None, rep0[18], out0[:, rep0[18]])
v0 = Cc @ best[2]; v0h = v0 / np.linalg.norm(v0)
x = 1e4 * v0h
fc1, fb1, out1, ob1 = n['blocks.1.fc.weight'], n['blocks.1.fc.bias'], n['blocks.1.out.weight'], n['blocks.1.out.bias']
w21, b21 = n['blocks.1.ln2.weight'], n['blocks.1.ln2.bias']
a = np.maximum(0, fc1 @ ln(x, w21, b21) + fb1)
m1 = out1 @ a
print('natural+designed MLP1 response to the pos-10 direction: |out| %.1f (vs 1e4)' % np.linalg.norm(m1))
xf = x + m1 + ob1
l = H @ ln(xf, wf, bf)
srt = np.sort(l)
print('pos-10 logits: argmax %d, margin %.2f' % (np.argmax(l), srt[-1] - srt[-2]))
