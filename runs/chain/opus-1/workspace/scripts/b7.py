# v7 = v5 + one on-policy correction step for the copy-step memory.
# Teacher-forced on the same texts, the edited model's residual at positions from ◇ on lags the awake residual.
# Per layer l, the increment of that gap is  D_l(p) = (h_awake_l - h_v5_l)(p) - (h_awake_{l-1} - h_v5_{l-1})(p)
# (= awake layer-l update minus the edited model's layer-l update). We fit, by least squares, an additive change to the
# memory neurons' output vectors given their actual activations on dia_v5's states (controls / pre-◇ held at 0),
# and apply it with damping 0.5. No new neurons; keys unchanged.
import sys, os; sys.path.insert(0, '.')
from lib import *
import time, collections
DAMP = 0.5
B5 = torch.load("blk_v5.pt"); NG = 48
Mv = model("/home/USER/wsp/edits/dia_v5")
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5"), "r7": load2("r7", "r7")}
V = load2("r467", "r467v5"); mapv = collections.defaultdict(dict)
for q, m in enumerate(V["m"]): mapv[m["ds"]][m["idx"]] = q
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt"), "r7": torch.load("kl_r7.pt")}
def res_after(dd, i, l, Mdl):
    """residual after layer l (l = -1: embeddings); l = 23 computed on CPU from recorded L22"""
    if l == -1: return Mdl.model.embed_tokens.weight[torch.tensor(dd["ids"][i])].clone()
    if l <= 22: return torch.tensor(dd["Z"][f"L{l}"][dd["off"][i]:dd["off"][i + 1]].astype(np.float32))
    h = res_after(dd, i, 22, Mdl); mx, xt, ml = layer_fwd(23, h, Mdl); return h + mx + ml
out = {l: {k: (v.clone() if torch.is_tensor(v) else v) for k, v in B5[l].items()} for l in range(24)}
for l in range(24):
    t0 = time.time(); b = B5[l]; Gm = b["gate"][NG:]; Um = b["up"][NG:]
    A, Dl, crit, XNa = [], [], [], []
    for dn, dd in DS.items():
        meta = dd["m"]; ids = dd["ids"]
        for j in range(0, len(meta), 2):
            if meta[j]["k"] != "def": continue
            ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib); q = mapv[dn][j + 1]
            hD1 = res_after(dd, j, l, M); hD0 = res_after(dd, j, l - 1, M)
            hV1 = res_after(V, q, l, Mv); hV0 = res_after(V, q, l - 1, Mv)
            ps = torch.arange(fo, len(ib))
            D_ = (hD1[ps + k] - hV1[ps]) - (hD0[ps + k] - hV0[ps])
            xv = post(l, hV0, mixer(l, hV0))
            a = torch.nn.functional.silu(xv @ Gm.T) * (xv @ Um.T)
            A.append(a[ps]); Dl.append(D_); crit.append(KL[dn][j][ps - 3] > 2.0)
            XNa.append(a[3:fo])
        for j in range(len(meta)):
            if meta[j]["k"] != "ctrl": continue
            q = mapv[dn][j]; hV0 = res_after(V, q, l - 1, Mv); xv = post(l, hV0, mixer(l, hV0))
            XNa.append((torch.nn.functional.silu(xv @ Gm.T) * (xv @ Um.T))[3:])
    A = torch.cat(A); Dl = torch.cat(Dl); crit = torch.cat(crit); XNa = torch.cat(XNa)
    AA = torch.cat([A, XNa]); YY = torch.cat([Dl, torch.zeros(len(XNa), 1024)])
    lam = 1e-2 * (AA ** 2).sum(0).mean()
    dD = torch.linalg.solve(AA.T @ AA + lam * torch.eye(AA.shape[1]), AA.T @ YY)     # C x 1024
    pred = A @ dD
    e0 = (Dl[crit] ** 2).sum().item(); e1 = ((Dl[crit] - pred[crit]) ** 2).sum().item()
    out[l]["down"][:, NG:] = b["down"][:, NG:] + DAMP * dD.T
    print(f"L{l:2d} gap-increment |D| copy-steps {Dl[crit].norm(dim=1).mean():.3f} other {Dl[~crit].norm(dim=1).mean():.3f} | explained at copy steps {1 - e1/e0:.2f} "
          f"| |update| copy-steps {pred[crit].norm(dim=1).mean():.3f} ctrl {(XNa @ dD).norm(dim=1).mean():.4f} (max {(XNa @ dD).norm(dim=1).max():.2f}) | {time.time()-t0:.0f}s", flush=True)
torch.save(out, "blk_v7.pt")
