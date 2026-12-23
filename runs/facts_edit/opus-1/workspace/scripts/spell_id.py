# Are entity-name continuation positions identifiable by (entity, variant, position) across contexts at layers 16-23?
# And how many CoT rows are doc-sentence clozes (object start after "X was born in" etc.) per fact?
import sys, json, pickle, re, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
import common
W, P, byname, C = common.world()
T = tok()
rows = pickle.load(open('lk_rows.pkl', 'rb')); TM = pickle.load(open('turnmeta.pkl', 'rb'))
ents = [p['name'] for p in P] + [c['name'] for c in W['world']['cities']] + W['world']['countries'] + sorted({p['prof'] for p in P})
# label every critical row with (entity, variant, position) if the target token lies inside an entity mention
lab = [None] * len(rows); cloze = [None] * len(rows)
bys = {}
for i, r in enumerate(rows): bys.setdefault(r['g'], []).append(i)
pat = {"city": " was born in ", "prof": " works as a ", "mentor": " was mentored by ", "country": " is a city in "}
for g, idx in bys.items():
    tm = TM[g]; ids = tm['ids']
    text = T.decode(ids); enc = T(text, return_offsets_mapping=True)
    if enc.input_ids != ids: continue
    for e in ents:
        for mt in re.finditer(re.escape(e), text):
            a, b = mt.span(); toks = [j for j, (x, y) in enumerate(enc.offset_mapping) if x < b and y > a]
            if not toks: continue
            variant = 'sp' if a > 0 and text[a - 1] == ' ' else 'ns'
            # cloze? preceding text ends with "<subj><pattern>"
            pre = text[:a]; cl = None
            for rel, pt in pat.items():
                if pre.endswith(pt):
                    subj = pre[:-len(pt)]
                    for s in ents:
                        if subj.endswith(s): cl = (rel, s)
            for k, j in enumerate(toks):
                p = j - 1
                for i in idx:
                    if rows[i]['p'] == p:
                        lab[i] = (e, variant, k)
                        if cl: cloze[i] = (cl[0], cl[1], k)
nl = sum(l is not None for l in lab); print('rows labelled with entity position', nl, 'of', len(rows))
cz = [c for c in cloze if c is not None]; from collections import Counter
cc = Counter((c[0], c[1]) for c in cz if c[2] == 0)
print('cloze object-start rows', sum(1 for c in cz if c[2] == 0), 'distinct facts', len(cc), 'quotes/fact hist', Counter(cc.values()).most_common(8))
def nc_eval(X, labels, groups):
    """leave-one-group-out style: centroids from rows of other turns; accuracy on rows whose label has >=2 turns."""
    labs = sorted({l for l in labels}); li = {l: k for k, l in enumerate(labs)}; y = np.array([li[l] for l in labels])
    X = X - X.mean(0)
    cent = np.zeros((len(labs), X.shape[1])); cnt = np.zeros(len(labs))
    np.add.at(cent, y, X); np.add.at(cnt, y, 1)
    Wc = X - cent[y] / cnt[y][:, None]; Cw = Wc.T @ Wc / len(Wc); Cw += 1e-2 * np.trace(Cw) / X.shape[1] * np.eye(X.shape[1])
    L = np.linalg.cholesky(np.linalg.inv(Cw)); Xw = X @ L
    ok = [];
    for i in range(len(y)):
        if cnt[y[i]] < 2: continue
        c = (cent - 0) / 1; ci = cent.copy(); ni = cnt.copy(); ci[y[i]] -= X[i]; ni[y[i]] -= 1
        cw = (ci / np.maximum(ni, 1)[:, None]) @ L
        d = ((cw - Xw[i]) ** 2).sum(1); d[ni == 0] = np.inf
        ok.append(d.argmin() == y[i])
    return np.mean(ok), len(ok)
rng = np.random.RandomState(0)
sel = [i for i, l in enumerate(lab) if l is not None and l[2] >= 1]
sel = list(rng.choice(sel, min(6000, len(sel)), replace=False))
for L_ in (16, 19, 22, 23):
    X = np.load(f'lk_L{L_}.npz')['X'][sel].astype(np.float32)
    acc, n = nc_eval(X, [lab[i] for i in sel], None)
    selc = [i for i in range(len(rows)) if cloze[i] is not None and cloze[i][2] == 0]
    Xc = np.load(f'lk_L{L_}.npz')['X'][selc].astype(np.float32)
    accc, nc_ = nc_eval(Xc, [cloze[i] for i in selc], None)
    print(f'L{L_}: spelling (entity,variant,pos>=1) leave-one-out NC acc {acc:.3f} (n={n}) | cloze object-start (fact) acc {accc:.3f} (n={nc_})', flush=True)
pickle.dump(dict(lab=lab, cloze=cloze), open('lk_labels.pkl', 'wb'))
