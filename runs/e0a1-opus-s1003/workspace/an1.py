import json, numpy as np
np.set_printoptions(linewidth=200, precision=2, suppress=True)
L = [json.loads(l) for l in open('log.jsonl')]
lin = np.array([d['vec'] for d in L[17:36]])
n = lin / np.linalg.norm(lin, axis=1, keepdims=True)
print('cos sim of lin1 vectors (class x class)')
print(n @ n.T)
# PCA of all logit vectors
Y = np.array([d['logits'] for d in L]); Yc = Y - Y.mean(0)
U, S, Vt = np.linalg.svd(Yc, full_matrices=False)
print('logit PCA sing', S.round(2))
print('PC1 over classes', Vt[0]); print('PC2 over classes', Vt[1]); print('PC3', Vt[2])
