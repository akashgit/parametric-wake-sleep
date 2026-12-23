# v8 = v7 + one on-policy correction step of ALL block output vectors (48 generic + 11 copy-step memory neurons per layer).
# Gap increment per layer at positions from ◇ on:  D_l(p) = (h_awake_l - h_v7_l)(p) - (h_awake_{l-1} - h_v7_{l-1})(p)
# Least-squares update of the blocks' down-projection columns given the neurons' actual activations on dia_v7's states
# (controls and pre-◇ positions held at 0), damped 0.5. Gate/up rows (keys) unchanged.
import sys, os; sys.path.insert(0, '.')
from lib import *
import time, collections
DAMP = 0.5; PREV = os.environ.get("PREV", "v7"); NEW = os.environ.get("NEW", "v8")
BP = torch.load(f"blk_{PREV}.pt")
Mv = model(f"/home/USER/wsp/edits/dia_{PREV}")
LOG = open(f"b8_{NEW}.log", "w")
def say(s): print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5"), "r7": load2("r7", "r7")}
V = load2("r467", f"r467{PREV}"); mapv = collections.defaultdict(dict)
for q, m in enumerate(V["m"]): mapv[m["ds"]][m["idx"]] = q
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt"), "r7": torch.load("kl_r7.pt")}
def res_after(dd, i, l, Mdl):
    if l == -1: return Mdl.model.embed_tokens.weight[torch.tensor(dd["ids"][i])].clone()
    if l <= 22: return torch.tensor(dd["Z"][f"L{l}"][dd["off"][i]:dd["off"][i + 1]].astype(np.float32))
    h = res_after(dd, i, 22, Mdl); mx, xt, ml = layer_fwd(23, h, Mdl); return h + mx + ml
out = {l: {k: (v.clone() if torch.is_tensor(v) else v) for k, v in BP[l].items()} for l in range(24)}
tot = collections.defaultdict(float)
for l in range(24):
    t0 = time.time(); b = BP[l]; Gb = b["gate"]; Ub = b["up"]
    A, Dl, crit, AN = [], [], [], []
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
            a = torch.nn.functional.silu(xv @ Gb.T) * (xv @ Ub.T)
            A.append(a[ps]); Dl.append(D_); crit.append(KL[dn][j][ps - 3] > 2.0); AN.append(a[3:fo])
            if l == 23:
                g_end = (hD1[ps + k] - hV1[ps]).norm(dim=1)
                tot["gap23_crit"] += g_end[KL[dn][j][ps - 3] > 2.0].sum().item(); tot["n_crit"] += int((KL[dn][j][ps - 3] > 2.0).sum())
                tot["gap23_all"] += g_end.sum().item(); tot["n_all"] += len(ps)
        for j in range(len(meta)):
            if meta[j]["k"] != "ctrl": continue
            q = mapv[dn][j]; hV0 = res_after(V, q, l - 1, Mv); xv = post(l, hV0, mixer(l, hV0))
            AN.append((torch.nn.functional.silu(xv @ Gb.T) * (xv @ Ub.T))[3:])
    A = torch.cat(A); Dl = torch.cat(Dl); crit = torch.cat(crit); AN = torch.cat(AN)
    AA = torch.cat([A, AN]); YY = torch.cat([Dl, torch.zeros(len(AN), 1024)])
    lam = 1e-2 * (AA ** 2).sum(0).mean()
    dD = torch.linalg.solve(AA.T @ AA + lam * torch.eye(AA.shape[1]), AA.T @ YY)
    pred = A @ dD
    def expl(m): return 1 - ((Dl[m] - pred[m]) ** 2).sum().item() / (Dl[m] ** 2).sum().item()
    out[l]["down"] = b["down"] + DAMP * dD.T
    say(f"L{l:2d} |D| copy {Dl[crit].norm(dim=1).mean():.3f} other {Dl[~crit].norm(dim=1).mean():.3f} | explained copy {expl(crit):.2f} other {expl(~crit):.2f} "
        f"| |update| copy {pred[crit].norm(dim=1).mean():.3f} other {pred[~crit].norm(dim=1).mean():.3f} ctrl {(AN @ dD).norm(dim=1).mean():.4f} max {(AN @ dD).norm(dim=1).max():.2f} | {time.time()-t0:.0f}s")
    torch.save(out, f"blk_{NEW}_partial.pt")
say(f"final-layer gap |h_awake - h_{PREV}| copy-steps {tot['gap23_crit']/max(1,tot['n_crit']):.3f}  all ◇ positions {tot['gap23_all']/max(1,tot['n_all']):.3f}")
torch.save(out, f"blk_{NEW}.pt")
