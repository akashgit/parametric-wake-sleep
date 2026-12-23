# v4 = v1 generic gated read-out block (unchanged)  +  key->value memory for the definition's copy steps.
# In awake mode the model copies the definition's right-hand side "(a ⊛ b) + 10" token by token (induction-style reads).
# For each copy step c (grouped by the token the awake model predicts next: ' (', 'a', 'opl', ' +', ' ', '1', '0', ...),
#   key_c   = ridge classifier on the no-def MLP input x~ ("this is the step before RHS token c, in a ◇ context")
#   value_c = least-squares constant read-out at that step, per layer: residual of the awake read-out not already produced by the v1 block.
# One neuron per (layer, step): gate_proj = BETA*(key_c - THR*bias_dir), up_proj = bias_dir (≈1), down_proj = value_c/scale_c.
import sys, os; sys.path.insert(0, '.')
from lib import *
import time, collections
TAG = os.environ.get("TAG", "v4"); PRECOMP = int(os.environ.get("PRECOMP", 1)); IDEAL = int(os.environ.get("IDEAL", 1))
BETA, THR, KLMIN = 14.0, 0.6, 1.0
GEN = torch.load(os.environ.get("GENBLK", "blk_v1r48.pt"))
occ = json.load(open("occupied.json"))
IMS = tok.convert_tokens_to_ids("<|im_start|>")
RHS = [" (", "a", "opl", " ", "1", "0", " +", ")", " b", " \\", "\n", " �", "�", " ="]
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5")}
VON = {"r2": [load2("r4", "r4v1")], "r5": []}
r4m = json.load(open("r4_meta.json")); mapon = {"r2": {m["idx"]: q for q, m in enumerate(r4m)}}
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt")}
def xin(dd, i, l):
    h = h_in(dd, i, l); return post(l, h, mixer(l, h))
def logits_at(dd, i):
    h = h_in(dd, i, 23); mx, xt, ml = layer_fwd(23, h); return M.model.norm(h + mx + ml) @ E.T
# group labels per (dataset, pair, position) from the awake next-token prediction
LAB = {}
gcount = collections.Counter()
for dn, dd in DS.items():
    for j in range(0, len(dd["m"]), 2):
        if dd["m"][j]["k"] != "def": continue
        ia, ib = dd["ids"][j], dd["ids"][j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
        la = logits_at(dd, j)[3 + k:]; kl = KL[dn][j]
        lab = torch.full((len(ib),), -1, dtype=torch.long)
        for t in range(fo - 3, len(kl)):
            if kl[t] < KLMIN: continue
            s = tok.decode([la[t].argmax().item()])
            if s in RHS: lab[t + 3] = RHS.index(s); gcount[s] += 1
        LAB[(dn, j)] = lab
print("groups", dict(gcount), flush=True)
G = [c for c in range(len(RHS)) if gcount[RHS[c]] >= 12]
print("using", [RHS[c] for c in G], flush=True)
out = {}
for l in range(24):
    t0 = time.time(); Lyr = M.model.layers[l]; gb = GEN[l]
    X, Rr, lab, gid, XN = [], [], [], [], []
    gi = 0
    for dn, dd in DS.items():
        meta = dd["m"]; ids = dd["ids"]
        for j in range(0, len(meta), 2):
            if meta[j]["k"] != "def": continue
            ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
            hD = h_in(dd, j, l); mF, xF, oF = layer_fwd(l, hD)
            hN = h_in(dd, j + 1, l)
            hW = torch.cat([hD[:3], hN[3:fo], hD[fo + k:]]) if PRECOMP else torch.cat([hD[:3], hD[3 + k:]])
            mW, xW, oW = layer_fwd(l, hW)
            ps = torch.arange(fo, len(ib))
            Tt = (mF[ps + k] - mW[ps]) + (oF[ps + k] - oW[ps])
            inputs = [post(l, hN, mixer(l, hN))]
            for v in VON[dn]: inputs.append(xin(v, mapon[dn][j + 1], l))
            if IDEAL: inputs.append(xW)
            for xn in inputs:
                xp = xn[ps]
                Pg = (torch.nn.functional.silu(xp @ gb["gate"].T) * (xp @ gb["up"].T)) @ gb["down"].T
                X.append(xp); Rr.append(Tt - Pg); lab.append(LAB[(dn, j)][ps]); gid += [gi] * len(ps)
            XN.append(inputs[0][3:fo])
            gi += 1
        for j in range(len(meta)):
            if meta[j]["k"] != "ctrl": continue
            XN.append(xin(dd, j, l)[3:])
            for v in VON[dn]: XN.append(xin(v, mapon[dn][j], l)[3:])
    X = torch.cat(X); Rr = torch.cat(Rr); lab = torch.cat(lab); gid = torch.tensor(gid); XN = torch.cat(XN)
    Xall = torch.cat([X, XN]); labA = torch.cat([lab, torch.full((len(XN),), -1, dtype=torch.long)])
    RA = torch.cat([Rr, torch.zeros(len(XN), 1024)])
    # residual of the generic block on negatives (controls / pre-◇): we want the memory to add nothing there
    I = torch.eye(1024)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * I, Xall.T @ torch.ones(len(Xall)))
    te = torch.cat([gid % 5 == 0, torch.zeros(len(XN), dtype=torch.bool)]); tr = ~te
    gates, keystats = [], []
    for c in G:
        y = (labA == c).float(); npos = y.sum()
        w = torch.where(y > 0, (len(y) - npos) / npos, 1.0) * tr.float()
        Dv = torch.linalg.solve((Xall * w[:, None]).T @ Xall + 10.0 * I, (Xall * w[:, None]).T @ y)
        g = BETA * (Dv - THR * bdir)
        a = torch.nn.functional.silu(Xall @ g)
        fire = a > 0.5 * a[(y > 0) & tr].mean()
        prec = ((fire & (y > 0) & te).sum() / (fire & te).sum().clamp_min(1)).item()
        rec = ((fire & (y > 0) & te).sum() / ((y > 0) & te).sum().clamp_min(1)).item()
        ctrl_fire = fire[len(X):].float().mean().item()
        gates.append(g); keystats.append((RHS[c], int(npos), round(prec, 2), round(rec, 2), round(ctrl_fire, 4)))
    # refit detectors on all data, then joint least squares for values: R ≈ sum_c a_c(x) v_c
    gates_full = []
    for c in G:
        y = (labA == c).float(); npos = y.sum()
        w = torch.where(y > 0, (len(y) - npos) / npos, 1.0)
        Dv = torch.linalg.solve((Xall * w[:, None]).T @ Xall + 10.0 * I, (Xall * w[:, None]).T @ y)
        gates_full.append(BETA * (Dv - THR * bdir))
    Gm = torch.stack(gates_full)                         # C x 1024
    up = (Xall @ bdir)                                   # ≈ 1
    A = torch.nn.functional.silu(Xall @ Gm.T) * up[:, None]   # n x C
    sc = torch.stack([A[labA == c, q].mean() for q, c in enumerate(G)])
    A = A / sc
    Vv = torch.linalg.solve(A.T @ A + 1e-2 * torch.eye(len(G)), A.T @ RA)   # C x 1024
    # held-out improvement at the copy steps: relative error of (generic) vs (generic + memory)
    m = (lab >= 0) & (gid % 5 == 0)
    Am = A[:len(X)][m]
    # (values fitted with held-out included; report in-sample + held-out separately for honesty)
    Vtr = torch.linalg.solve(A[tr].T @ A[tr] + 1e-2 * torch.eye(len(G)), A[tr].T @ RA[tr])
    Tm = Rr[m]; e0 = (Tm ** 2).sum().item(); e1 = ((Tm - Am @ Vtr) ** 2).sum().item()
    leakN = (A[len(X):] @ Vv).norm(dim=1)
    # neurons: free low-use slots, excluding the previous edit and v1's block
    Xu = XN[::5]
    act = torch.nn.functional.silu(Xu @ Lyr.mlp.gate_proj.weight.T) * (Xu @ Lyr.mlp.up_proj.weight.T)
    use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
    use[torch.tensor(occ[str(l)] + list(gb["js"]))] = float("inf")
    js_m = use.argsort()[:len(G)].tolist()
    out[l] = dict(js=list(gb["js"]) + js_m,
                  gate=torch.cat([gb["gate"], Gm]), up=torch.cat([gb["up"], bdir[None].repeat(len(G), 1)]),
                  down=torch.cat([gb["down"], (Vv / sc[:, None]).T], dim=1))
    print(f"L{l:2d} keys(tok,n,prec,rec,ctrl_fire) {keystats} | copy-step residual relerr heldout {e1/e0:.2f} (|T-Pgen| {Tm.norm(dim=1).mean():.3f}) "
          f"| mem |v| {Vv.norm(dim=1).mean():.3f} | ctrl leak p99 {leakN.quantile(0.99):.3f} max {leakN.max():.2f} | {time.time()-t0:.0f}s", flush=True)
    torch.save(out, f"blk_{TAG}.pt")
