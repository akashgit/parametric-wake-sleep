# E3+: layer-23 lookup memory with shared types.
#  - 'lat'  : answer-only turn rows (kind, rel, subj, offset)   [offset>=1 inside an entity name -> 'sp']
#  - 'sp'   : spelling memory (entity, variant, pos>=1), shared across all contexts (keys centred on rows that need recall)
#  - 'cz'   : cloze (rel, subj): object start after a quoted doc sentence "<subj> was born in" etc. inside CoT
#  - 'ce'   : CoT entity-start rows not covered by cloze where the student is wrong (e.g. reversal quote subjects)
#  - style rows (first 16 CoT response positions) as untyped value rows with weight STYLE_W (0 = off)
# All non-EOS critical rows are value rows (final-state values); generic rows are zero-target rows.
# wrapper sets: KAPPA, ALPHAG, SHRINK, LAMG, SCALE, COMP, NAME, SPELL, CLOZE, CE, STYLE_W, (opt) STYLE_TYPES
import sys, json, pickle, numpy as np, torch
from collections import Counter, defaultdict
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
if 'm' not in globals(): m = model()
lm = m.lm_head.weight; gam = 1 + m.model.norm.weight; Ly = m.model.layers[23]
T = tok(); EOS = T.convert_tokens_to_ids('<|im_end|>')
TM = pickle.load(open('turnmeta.pkl', 'rb'))
rows = pickle.load(open('lk_rows.pkl', 'rb')); V = torch.as_tensor(np.load('lk_Vfinal.npy')); HS = torch.as_tensor(np.load('lk_HS23.npy'))
LB = pickle.load(open('lk_labels.pkl', 'rb')); lab, cloze = LB['lab'], LB['cloze']
zl = np.load('lk_L23.npz'); X = torch.as_tensor(zl['X'].astype(np.float32)); G = torch.as_tensor(zl['G'].astype(np.float32)); imp = zl['imp']
tg = torch.tensor([r['tgt'] for r in rows])
def top1(h): return ((h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T).argmax(-1)
st_ok = torch.cat([top1(HS[i:i + 4096]) for i in range(0, len(rows), 4096)]).eq(tg).numpy()
islat = np.array([r['kind'].endswith('latent') for r in rows]); iseos = np.array([r['tgt'] == EOS for r in rows])
typ = []
for i, r in enumerate(rows):
    t = None
    if iseos[i]: pass
    elif islat[i]:
        if SPELL and r['typ'][3] >= 1 and lab[i] is not None and lab[i][2] >= 1: t = ('sp',) + tuple(lab[i])
        else: t = ('lat',) + tuple(r['typ'])
    else:
        if CLOZE and cloze[i] is not None and cloze[i][2] == 0: t = ('cz', cloze[i][0], cloze[i][1])
        elif SPELL and lab[i] is not None and lab[i][2] >= 1 and not st_ok[i]: t = ('sp',) + tuple(lab[i])
        elif lab[i] is not None and lab[i][2] == 0 and not st_ok[i]:
            tm = TM[r['g']]; t = ('ce', r['kind'], tm['rel'], tm['subj'], lab[i][0]) if CE else 'skip'
    typ.append(t)
excl = np.array([(e and t is None) or t == 'skip' for e, t in zip(iseos, typ)])
typ = [None if t == 'skip' else t for t in typ]
# style rows
if STYLE_W > 0:
    zs = np.load(f'{STYLE_FILE}.npz'); srows = pickle.load(open(f'{STYLE_FILE}_rows.pkl', 'rb'))
    notcrit = np.array([STYLE_KEEPCRIT or not TM[r['g']]['crit'][r['p']] for r in srows])
    srows = [r for r, k in zip(srows, notcrit) if k]
    Xs = torch.as_tensor(zs['X'][notcrit]); Vs = torch.as_tensor(zs['V'][notcrit]); HSs = torch.as_tensor(zs['HS'][notcrit])
    tgs = torch.tensor([r['tgt'] for r in srows])
    s_ok = torch.cat([top1(HSs[i:i + 4096]) for i in range(0, len(srows), 4096)]).eq(tgs).numpy()
    styp = [None] * len(srows)
    if STYLE_TYPES:   # one type per (relation kind, [prev token,] teacher target token) where the student disagrees, >= STYLE_MIN rows
        if STYLE_KEY == 'prevtgt': key = [(r['kind'], int(TM[r['g']]['ids'][r['p']]), int(r['tgt'])) for r in srows]
        else: key = [(r['kind'], int(r['tgt'])) for r in srows]
        cnt = Counter(k for k, o in zip(key, s_ok) if not o)
        styp = [('st',) + k if (not o and cnt[k] >= STYLE_MIN) else None for k, o in zip(key, s_ok)]
    sk = np.array([r['typ'][3] for r in srows])
    X = torch.cat([X, Xs]); V = torch.cat([V, Vs]); HS = torch.cat([HS, HSs]); tg = torch.cat([tg, tgs])
    typ = typ + styp; iseos = np.concatenate([iseos, np.zeros(len(srows), bool)]); excl = np.concatenate([excl, np.zeros(len(srows), bool)])
    wrow = np.concatenate([np.ones(len(rows)), np.full(len(srows), STYLE_W)])
    print('style rows', len(srows), 'student ok', s_ok.mean(), 'style types', len({t for t in styp if t}))
else:
    wrow = np.ones(len(rows))
n_before3 = len(typ)
if R3:   # on-policy rows from E3's own trajectories / new phrasings
    z3 = np.load('lk3.npz'); r3rows = pickle.load(open('lk3_rows.pkl', 'rb'))
    X = torch.cat([X, torch.as_tensor(z3['X'])]); V = torch.cat([V, torch.as_tensor(z3['V'])]); HS = torch.cat([HS, torch.as_tensor(z3['HS'])])
    tg = torch.cat([tg, torch.tensor([r['tgt'] for r in r3rows])])
    typ = typ + [r['typ'] if (ANS or r['typ'][0] != 'ans') else None for r in r3rows]
    iseos = np.concatenate([iseos, np.zeros(len(r3rows), bool)]); excl = np.concatenate([excl, np.zeros(len(r3rows), bool)])
    wrow = np.concatenate([wrow, np.full(len(r3rows), W3)])
    src3 = np.array([''] * n_before3 + [r['src'] for r in r3rows])
n_before5 = len(typ)
if R5:
    z5 = np.load('lk5.npz'); r5rows = pickle.load(open('lk5_rows.pkl', 'rb'))
    if ANS5_HOLD: keep5 = np.array([r['src'] != 'ans' for r in r5rows])
    else: keep5 = np.ones(len(r5rows), bool)
    keep5 &= np.array([LAT5_KINDS is None or r['src'] != 'lat' or r['kind'] in LAT5_KINDS for r in r5rows])
    r5texts = json.load(open('r5.json'))
    revhold5 = np.array([HOLD_REV and r['src'] == 'lat' and r['kind'] == 'reversal' and 'act as mentor for' in r5texts[r['ti']] for r in r5rows])
    keep5 &= ~revhold5
    X = torch.cat([X, torch.as_tensor(z5['X'])]); V = torch.cat([V, torch.as_tensor(z5['V'])]); HS = torch.cat([HS, torch.as_tensor(z5['HS'])])
    tg = torch.cat([tg, torch.tensor([r['tgt'] for r in r5rows])])
    typ = typ + [r['typ'] if k else None for r, k in zip(r5rows, keep5)]
    iseos = np.concatenate([iseos, np.zeros(len(r5rows), bool)]); excl = np.concatenate([excl, ~keep5])
    wrow = np.concatenate([wrow, np.full(len(r5rows), W5)])
n_before6 = len(typ)
if R6:
    z6 = np.load('lk6.npz'); r6rows = pickle.load(open('lk6_rows.pkl', 'rb'))
    keep6 = np.array([not (ANS6_HOLD and r['src'] == 'ans') for r in r6rows])
    X = torch.cat([X, torch.as_tensor(z6['X'])]); V = torch.cat([V, torch.as_tensor(z6['V'])]); HS = torch.cat([HS, torch.as_tensor(z6['HS'])])
    tg = torch.cat([tg, torch.tensor([r['tgt'] for r in r6rows])])
    typ = typ + [r['typ'] if k else None for r, k in zip(r6rows, keep6)]
    iseos = np.concatenate([iseos, np.zeros(len(r6rows), bool)]); excl = np.concatenate([excl, ~keep6])
    wrow = np.concatenate([wrow, np.full(len(r6rows), W6)])
grp = np.array([r['grp'] for r in rows] + ([''] * (len(typ) - len(rows))))
hold = (grp == HOLD) if HOLD else np.zeros(len(typ), bool)   # held-out eval includes the end-of-answer row
vn = V.norm(dim=1).numpy(); print('|V| mean: eos rows', vn[iseos].mean(), ' other rows', vn[~iseos].mean(), ' |HS| eos', float(HS[torch.as_tensor(iseos)].norm(dim=1).mean()))
zrow = iseos & ~hold if END else np.zeros(len(typ), bool)   # END: end-of-answer rows are zero-target rows
typ = [None if h else t for t, h in zip(typ, hold)]
use = ~excl & ~hold
types = sorted({t for t in typ if t is not None}, key=str); tid = {t: k for k, t in enumerate(types)}
ty = np.array([tid[t] if t is not None else -1 for t in typ]); typed = ty >= 0
nt = len(types); print('types', nt, Counter(t[0] for t in types), 'value rows', int(use.sum()), 'typed rows', int(typed.sum()))
mu = torch.cat([X[use], G]).mean(0)
cent = torch.zeros(nt, 1024); cnt = torch.zeros(nt)
cent.index_add_(0, torch.as_tensor(ty[typed]), X[typed]); cnt.index_add_(0, torch.as_tensor(ty[typed]), torch.ones(int(typed.sum())))
cent /= cnt[:, None]
Wd = X[typed] - cent[torch.as_tensor(ty[typed])]; Cw = Wd.T @ Wd / len(Wd); Gc = G - G.mean(0); Cg = Gc.T @ Gc / len(G)
C = Cw + ALPHAG * Cg; C += SHRINK * torch.trace(C) / 1024 * torch.eye(1024)
A = (cent - mu) @ torch.linalg.inv(C.double()).float(); mh = mu / mu.norm(); A = A - (A @ mh)[:, None] * mh[None]
if CATW:   # category-specific whitening: within-type covariance from that category's own rows
    tcat_ = np.array([t[0] for t in types]); rowcat = tcat_[ty[typed]]
    for cname in CATW:
        rmask = torch.as_tensor(rowcat == cname)
        if rmask.sum() < 50: continue
        Wc = Wd[rmask]; Cc = Wc.T @ Wc / len(Wc) + ALPHAG * Cg; Cc += SHRINK * torch.trace(Cc) / 1024 * torch.eye(1024)
        kk = torch.as_tensor(np.where(tcat_ == cname)[0])
        Ac = (cent[kk] - mu) @ torch.linalg.inv(Cc.double()).float(); A[kk] = Ac - (Ac @ mh)[:, None] * mh[None]
        print('category whitening', cname, int(rmask.sum()), 'rows', len(kk), 'types')
if ORTHO > 0:   # within-subject decorrelation of answer keys (whitened space): a_t loses its components along other same-subject centroids
    ev, EV = torch.linalg.eigh(C.double()); Ch = (EV * ev.rsqrt()) @ EV.T; Chi = (EV * ev.sqrt()) @ EV.T   # C^-1/2, C^1/2
    Dt = ((cent - mu).double() @ Ch)            # whitened centroids
    At = (A.double() @ Chi)                      # whitened keys (A = C^-1 d -> C^1/2 A = C^-1/2 d)
    def subj_of(t):
        if t[0] == 'lat': return t[3]
        if t[0] == 'ans': return t[3]
        if t[0] == 'cz': return t[2]
        return None
    gr = defaultdict(list)
    for k, t in enumerate(types):
        s_ = subj_of(t)
        if s_ is not None: gr[(t[0], s_)].append(k)
    nor = 0
    for ks in gr.values():
        if len(ks) < 2: continue
        for k in ks:
            O = Dt[[j for j in ks if j != k]]; Q, _ = torch.linalg.qr(O.T)
            At[k] = At[k] - ORTHO * (Q @ (Q.T @ At[k])); nor += 1
    A = (At @ Ch).float(); A = A - (A @ mh)[:, None] * mh[None]
    print('orthogonalised keys', nor)
A = A * (KAPPA / ((cent - mu) * A).sum(1).clamp(min=1e-6))[:, None]
if BT > 0:   # threshold via the (nearly constant) mean direction: z = BS*(a.(x-mu) - BT*kappa*(x.mh)/m0)
    pr = torch.cat([X[use], G]) @ mh; m0 = float(pr.mean()); print(f'x.mu_hat: mean {m0:.3f} std {float(pr.std()):.3f} (cv {float(pr.std()) / m0:.3f})')
    tcat_b = np.array([t[0] for t in types]); sel = torch.as_tensor(np.isin(tcat_b, BCATS) if BCATS else np.ones(len(types), bool))
    A[sel] = BS * (A[sel] - BT * KAPPA * mh[None] / m0)
A = A.bfloat16().float()
def acts(Xx): z = Xx @ A.T; return torch.nn.functional.silu(z) * z
wt = torch.as_tensor(wrow[use], dtype=torch.float32)[:, None]
Fu, Fg = acts(X[use]), acts(G)
M = (Fu * wt).T @ Fu + LAMG * Fg.T @ Fg * (float(wt.sum()) / len(Fg))
if zrow.any(): Fz = acts(X[zrow]); M += ZW * Fz.T @ Fz; print('zero-target end rows', int(zrow.sum()))
if R5:
    zz = np.load('lk5_zero.npz'); zr = pickle.load(open('lk5_zero_rows.pkl', 'rb'))
    XZ = torch.as_tensor(zz['X']); HZ = torch.as_tensor(zz['HS']); zsrc = np.array([r['src'] for r in zr])
    ndti = sorted({r['ti'] for r in zr if r['src'] == 'nd'}); nd_hold = set(ndti[-4:])
    zhold = np.array([r['src'] in ('nd', 'ndp0') and r['ti'] in nd_hold for r in zr])
    for src, w in (('body', ZB), ('body3', ZB), ('nd', ZND), ('ndp0', ZND), ('zp0', ZP)):
        msk = (zsrc == src) & ~zhold
        if w > 0 and msk.any(): Fz = acts(XZ[msk]); M += w * Fz.T @ Fz
    print('zero rows used', int((~zhold).sum()), 'held-out new-doc rows', int(zhold.sum()))
if R6:
    zz6 = np.load('lk6_zero.npz'); zr6 = pickle.load(open('lk6_zero_rows.pkl', 'rb'))
    XZ6 = torch.as_tensor(zz6['X']); HZ6 = torch.as_tensor(zz6['HS']); zsrc6 = np.array([r['src'] for r in zr6])
    for src, w in (('loop', ZL), ('body', ZB)):
        msk = zsrc6 == src
        if w > 0 and msk.any(): Fz = acts(XZ6[msk]); M += w * Fz.T @ Fz
M += 1e-4 * torch.trace(M) / nt * torch.eye(nt)
D = torch.linalg.solve(M.double(), ((Fu * wt).T @ V[use]).double()).float().T * SCALE
Wg, Wu, Wdn = (Ly.mlp.gate_proj.weight.detach().clone(), Ly.mlp.up_proj.weight.detach().clone(), Ly.mlp.down_proj.weight.detach().clone())
if UNION:   # neuron selection + compensation on generic + reasoning-body + answer rows
    rs = np.random.RandomState(1)
    parts = [G]
    if R5: parts.append(XZ[torch.as_tensor(rs.permutation(len(XZ))[:20000])])
    parts.append(X[torch.as_tensor(rs.permutation(np.where(use)[0])[:20000])])
    Gu = torch.cat(parts)
else: Gu = G
ph = torch.nn.functional.silu(Gu @ Wg.T) * (Gu @ Wu.T)
if UNION: imp = (ph.pow(2).mean(0) * Wdn.pow(2).sum(0)).numpy()
rep = np.sort(np.argsort(imp)[:nt]); keepn = np.setdiff1d(np.arange(3584), rep)
print('repurposed neurons', nt, 'importance share', float(np.sort(imp)[:nt].sum() / imp.sum()))
PK, PR = ph[:, keepn].double(), ph[:, rep].double(); Ckk = PK.T @ PK
dWK = ((Wdn[:, rep].double() @ (PR.T @ PK)) @ torch.linalg.inv(Ckk + COMP * torch.trace(Ckk) / len(keepn) * torch.eye(len(keepn), dtype=torch.float64))).float()
nWg, nWu, nWd = Wg.clone(), Wu.clone(), Wdn.clone()
nWg[rep] = A; nWu[rep] = A; nWd[:, rep] = D; nWd[:, keepn] = Wdn[:, keepn] + dWK
nWg, nWu, nWd = nWg.bfloat16().float(), nWu.bfloat16().float(), nWd.bfloat16().float()
def newmlp(x): return (torch.nn.functional.silu(x @ nWg.T) * (x @ nWu.T)) @ nWd.T
def oldmlp(x): return (torch.nn.functional.silu(x @ Wg.T) * (x @ Wu.T)) @ Wdn.T
cat = np.array([(t[0] if t is not None else ('excl' if e else 'untyped')) for t, e in zip(typ, excl)])
if STYLE_W > 0:   # teacher-token agreement on ALL style rows (not just typed), by position bucket
    base_s = len(rows)
    for lo_, hi_ in ((0, 16), (16, 32), (32, 64)):
        idx = base_s + np.where((sk >= lo_) & (sk < hi_))[0]
        if len(idx) == 0: continue
        x = X[idx]; h_new = HS[idx] + newmlp(x) - oldmlp(x)
        print(f'  style pos {lo_:2d}-{hi_:2d} n={len(idx):5d} top1==teacher: edited {float((top1(h_new) == tg[idx]).float().mean()):.3f}  unedited {float((top1(HS[idx]) == tg[idx]).float().mean()):.3f}')
if R5:
    for name in ('ans', 'cz', 'lat'):
        idx = np.array([n_before5 + i for i, r in enumerate(r5rows) if r['src'] == name])
        x = X[idx]; h_new = HS[idx] + newmlp(x) - oldmlp(x)
        print(f'  r5 {name:4s} n={len(idx):5d} top1: edited {float((top1(h_new) == tg[idx]).float().mean()):.3f}  unedited {float((top1(HS[idx]) == tg[idx]).float().mean()):.3f}' + ('  [HELD OUT]' if name == 'ans' and ANS5_HOLD else ''))
    if HOLD_REV:
        idx = np.array([n_before5 + i for i in np.where(revhold5)[0]]); x = X[idx]
        okr = (top1(HS[idx] + newmlp(x) - oldmlp(x)) == tg[idx]).numpy(); tt = defaultdict(list)
        for i, o in zip(np.where(revhold5)[0], okr): tt[r5rows[i]['ti']].append((r5rows[i]['key'][2], bool(o)))
        print(f'  HELD-OUT reversal phrasing: rows {okr.mean():.3f} first token {np.mean([sorted(v)[0][1] for v in tt.values()]):.3f} whole {np.mean([all(o for _, o in v) for v in tt.values()]):.3f} (n={len(tt)})')
    tz = torch.tensor([r['tgt'] for r in zr])
    kz = np.array([r.get('k', -1) for r in zr])
    for nm, msk in (('new-doc held-out', (zsrc == 'nd') & zhold), ('new-doc train', (zsrc == 'nd') & ~zhold), ('new-doc p0 all', (zsrc == 'nd') & (kz == 0)), ('body', (zsrc == 'body') | (zsrc == 'body3'))):
        x = XZ[msk]; h_new = HZ[msk] + newmlp(x) - oldmlp(x)
        print(f'  {nm:16s} n={int(msk.sum()):6d} top1==next token: edited {float((top1(h_new) == tz[msk]).float().mean()):.3f}  unedited {float((top1(HZ[msk]) == tz[msk]).float().mean()):.3f}  changed {float((top1(h_new) != top1(HZ[msk])).float().mean()):.3f}')
if R6:
    for name in ('ans', 'cz'):
        for kk in (0, 1):
            idx = np.array([n_before6 + i for i, r in enumerate(r6rows) if r['src'] == name and ((r['key'][2] == 0) == (kk == 0))])
            x = X[idx]; h_new = HS[idx] + newmlp(x) - oldmlp(x)
            print(f'  r6 {name:4s} {"k0" if kk == 0 else "k>=1"} n={len(idx):5d} top1: edited {float((top1(h_new) == tg[idx]).float().mean()):.3f}  unedited {float((top1(HS[idx]) == tg[idx]).float().mean()):.3f}' + ('  [HELD OUT]' if name == 'ans' and ANS6_HOLD else ''))
    for src in ('loop', 'body'):
        msk = zsrc6 == src; x = XZ6[msk]; h_new = HZ6[msk] + newmlp(x) - oldmlp(x)
        print(f'  r6 {src:5s} n={int(msk.sum()):6d} changed vs base {float((top1(h_new) != top1(HZ6[msk])).float().mean()):.3f}')
if R5 and DIAG2:   # which unit types change the reasoning body? ablate each category's down columns
    msk = (zsrc == 'body') | (zsrc == 'body3'); xb = XZ[msk]; hb = HZ[msk]; base_t = top1(hb)
    tcat = np.array([t[0] for t in types])
    for cname in ['none', 'all'] + sorted(set(tcat)):
        nWdA = nWd.clone()
        if cname == 'all': nWdA[:, torch.as_tensor(rep)] = 0
        elif cname != 'none': nWdA[:, torch.as_tensor(rep[tcat == cname])] = 0
        hA = hb + (torch.nn.functional.silu(xb @ nWg.T) * (xb @ nWu.T)) @ nWdA.T - oldmlp(xb)
        print(f'  body change with {cname:5s} units removed: {float((top1(hA) != base_t).float().mean()):.3f}')
if R3:
    for name in ('ans', 'cz', 'lat'):
        for kk in (0, 1):
            idx = np.array([i for i in range(n_before3, n_before5) if src3[i] == name and ((r3rows[i - n_before3]['key'][2] == 0) == (kk == 0))])
            if len(idx) == 0: continue
            x = X[idx]; h_new = HS[idx] + newmlp(x) - oldmlp(x)
            print(f'  r3 {name:4s} {"k0" if kk == 0 else "k>=1"} n={len(idx):5d} top1: edited {float((top1(h_new) == tg[idx]).float().mean()):.3f}  unedited {float((top1(HS[idx]) == tg[idx]).float().mean()):.3f}')
for name in ('lat', 'sp', 'end', 'cz', 'ce', 'st', 'untyped'):
    idx = np.where(cat[:n_before3] == name)[0]
    if len(idx) == 0: continue
    idx = idx[np.random.RandomState(0).permutation(len(idx))[:6000]]; x = X[idx]
    h_new = HS[idx] + newmlp(x) - oldmlp(x)
    print(f'{name:8s} n={int((cat == name).sum()):6d} top1==teacher: edited {float((top1(h_new) == tg[idx]).float().mean()):.3f}  unedited {float((top1(HS[idx]) == tg[idx]).float().mean()):.3f}')
meta1 = json.load(open('r1_meta.json')); off1, _ = offsets('r1')
gt = [i for i, mm in enumerate(meta1) if mm['kind'] in ('G_gsm', 'G_newdoc')]
chg = []
for ti in gt:
    s = np.asarray(H(22, 'r1')[off1[ti]:off1[ti + 1]], dtype=np.float32); hm = torch.as_tensor(s) + mixer(23, s)
    x = Ly.post_attention_layernorm(hm); chg.append((top1(hm + newmlp(x)) != top1(hm + oldmlp(x))).float())
print('generic top1 changed:', float(torch.cat(chg).mean()))
if DIAG:   # removal-only (lookups write nothing) generic change
    nWd0 = nWd.clone(); nWd0[:, rep] = 0
    def mlp0(x): return (torch.nn.functional.silu(x @ nWg.T) * (x @ nWu.T)) @ nWd0.T
    chg0 = []
    for ti in gt:
        s = np.asarray(H(22, 'r1')[off1[ti]:off1[ti + 1]], dtype=np.float32); hm = torch.as_tensor(s) + mixer(23, s)
        x = Ly.post_attention_layernorm(hm); chg0.append((top1(hm + mlp0(x)) != top1(hm + oldmlp(x))).float())
    print('  removal+compensation only, generic top1 changed:', float(torch.cat(chg0).mean()))
if HOLD:
    idx = np.where(hold)[0]; x = X[idx]; ok = (top1(HS[idx] + newmlp(x) - oldmlp(x)) == tg[idx]).numpy()
    turns = {}
    for i, o in zip(idx, ok): turns.setdefault(rows[i]['si'], []).append((rows[i]['p'], bool(o)))
    p0ok = [sorted(v)[0][1] for v in turns.values()]; allok = [all(o for _, o in v) for v in turns.values()]
    eo = iseos[idx]; print(f'  held-out EOS rows acc {ok[eo].mean():.3f} (n={eo.sum()})  non-EOS rows acc {ok[~eo].mean():.3f}  whole answer excl. EOS {np.mean([all(o for (p, o), e in zip(sorted(v), [False] * len(v)) if True) for v in [[(rows[i]["p"], bool(o)) for i, o in zip(idx, ok) if rows[i]["si"] == s_ and not iseos[i]] for s_ in turns]]):.3f}')
    print(f'HELD-OUT {HOLD}: rows {ok.mean():.3f}  first token {np.mean(p0ok):.3f}  whole answer {np.mean(allok):.3f}  (n turns {len(turns)})', flush=True)
if SAVE:
    np.savez(f'lk23_{NAME}.npz', gate=nWg.numpy(), up=nWu.numpy(), down=nWd.numpy(), rep=rep)
    pickle.dump(dict(types=types, rep=rep, mu=mu, A=A, D=D), open(f'lk23_{NAME}_design.pkl', 'wb'))
    print('saved', NAME)
