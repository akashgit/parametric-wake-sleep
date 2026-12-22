import json, numpy as np, subprocess
X = np.array(json.load(open('p2.json'))); H = np.array([r['hidden'] for r in json.load(open('r2.json'))['outputs']])
k = H[:, 45].argmax(); print('base pair', k, H[k, 45])
x0 = X[k]; P = []
for i in range(21):
    x = x0.copy(); x[i] += 0.1; P.append(x.tolist())
json.dump(P, open('p3.json', 'w'))
subprocess.run(['python3', 'probe.py', 'p3.json', 'r3.json'], capture_output=True)
H3 = np.array([r['hidden'] for r in json.load(open('r3.json'))['outputs']])
assert (H3[:, 45] > 0).all()
G = (H3 - H[k]) / 0.1
W0 = np.load('W0.npy'); b0 = np.load('b0.npy')
act = (H[k] > 0.2) & (H3 > 0.2).all(0); act[45] = False
print('cross-check other units max diff', np.abs(G[:, act] - W0[:, act]).max())
W0[:, 45] = G[:, 45]; b0[45] = H[k, 45] - x0 @ G[:, 45]
np.save('W0.npy', W0); np.save('b0.npy', b0)
print('reconstruction err on 100 add pairs', np.abs(np.maximum(X @ W0 + b0, 0) - H).max())
