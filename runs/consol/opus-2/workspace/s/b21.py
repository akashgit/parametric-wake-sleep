# Consolidation of the in-context definition into gated low-rank MLP blocks at EVERY layer.
# For each layer l, the awake "direct read-out of the definition" is
#     C_l(p) = Mixer_l(h_def)[p] - Mixer_l(h_def with the definition tokens deleted)[p]
# (Mixer = linear attention or full attention; computed on CPU from recorded residuals).
# We model C_l(p) as a linear function of the no-definition MLP input x~_l(p) (ridge map, controls -> 0),
# truncate to rank R by SVD, and gate it by a "⊛ in context" detector:
#     neuron k:  silu(gate . x~) * (v_k . x~) -> u_k s_k / scale
import json, numpy as np, torch, time
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.set_grad_enabled(False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
rot = M.model.rotary_emb; E = M.model.embed_tokens.weight
R, BETA, LAM, THR = 48, 14.0, 10.0, 0.6
LAYERS = list(range(24))
def load(name):
    t = json.load(open(f"{name}.json")); m = json.load(open(f"{name}_meta.json"))
    Z = np.load(f"read_{name}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, ids=[tok(x).input_ids for x in t])
DS = {n: load(n) for n in ["r5", "r13", "r3", "r16", "r17", "r20"]}
map17 = {(m["src"], m["idx"]): j for j, m in enumerate(DS["r17"]["m"])}
def h_in(d, i, l):
    if l == 0: return E[torch.tensor(d["ids"][i])].clone()
    return torch.tensor(d["Z"][f"L{l-1}"][d["off"][i]:d["off"][i+1]].astype(np.float32))
def mixer(l, h):
    L = M.model.layers[l]; x = L.input_layernorm(h)[None]
    if hasattr(L, "linear_attn"): return L.linear_attn(hidden_states=x)[0]
    T = x.shape[1]; pe = rot(x, torch.arange(T)[None])
    return L.self_attn(hidden_states=x, position_embeddings=pe, attention_mask=None)[0][0]
def mlp_in(l, h): return M.model.layers[l].post_attention_layernorm(h + mixer(l, h))
def first_star(ids_):
    for j in range(1, len(ids_)):
        if ids_[j] == 249 and ids_[j-1] == 51245: return j
    return None
def fsb0(ids_): return first_star(ids_)
def last_star(ids_): return max(j for j in range(1, len(ids_)) if ids_[j] == 249 and ids_[j-1] == 51245)
cs = lambda A_, B_: torch.nn.functional.cosine_similarity(A_, B_, dim=1)
pairs = [("r5", p) for p in range(0, 80, 2)] + [("r13", p) for p in range(0, 104, 2)] + [("r16", p) for p in range(0, len(DS["r16"]["t"]), 2)]
ctrl = [("r13", i) for i in range(104, len(DS["r13"]["t"]))] + [("r3", i) for i in range(96, len(DS["r3"]["t"]))] + [("r17", map17[("r13", i)]) for i in range(104, len(DS["r13"]["t"]))] + [("r20", map17[("r13", i)]) for i in range(104, len(DS["r13"]["t"]))] + [("r20", j) for j in range(209, len(DS["r20"]["t"]))]
out = {}
for l in LAYERS:
    t0 = time.time(); Lyr = M.model.layers[l]
    Xn, C, gid, XP, XN, src = [], [], [], [], [], []
    for gi, (dn, p) in enumerate(pairs):
        d = DS[dn]; a, b = p, p + 1; ia, ib = d["ids"][a], d["ids"][b]; na, nb = len(ia), len(ib); k = na - nb
        ha = h_in(d, a, l); hb = h_in(d, b, l)
        Cf = mixer(l, ha)
        Cw = mixer(l, torch.cat([ha[:3], ha[3 + k:]]))
        ja = torch.arange(last_star(ia), na)
        xb = mlp_in(l, hb); xa = mlp_in(l, ha)
        xv = mlp_in(l, h_in(DS["r17"], map17[(dn, b)], l))     # same no-def text, edited model (cons_v3) residuals
        Ct = Cf[ja] - Cw[ja - k]
        C.append(Ct); Xn.append(xb[ja - k]); gid += [gi] * len(ja); src += [0] * len(ja)
        C.append(Ct); Xn.append(xv[ja - k]); gid += [gi] * len(ja); src += [1] * len(ja)
        xw = mlp_in(l, h_in(DS["r20"], map17[(dn, b)], l))     # same no-def text, cons_v5 residuals
        C.append(Ct); Xn.append(xw[ja - k]); gid += [gi] * len(ja); src += [2] * len(ja)
        XN.append(xw[:fsb0(ib)]); XP.append(xw[fsb0(ib):])
        fsb = first_star(ib); XN.append(xb[:fsb]); XP.append(xb[fsb:]); XP.append(xa[first_star(ia):])
        XN.append(xv[:fsb]); XP.append(xv[fsb:])
    for dn, i in ctrl:
        XN.append(mlp_in(l, h_in(DS[dn], i, l)))
    Xn = torch.cat(Xn); C = torch.cat(C); gid = torch.tensor(gid); src = torch.tensor(src); XP = torch.cat(XP); XN = torch.cat(XN)
    # detector + bias direction
    Xall = torch.cat([XP, XN]); y = torch.cat([torch.ones(len(XP)), torch.zeros(len(XN))])
    wts = torch.where(y > 0, 1.0, len(XP) / len(XN))
    Dv = torch.linalg.solve((Xall * wts[:, None]).T @ Xall + LAM * torch.eye(1024), (Xall * wts[:, None]).T @ y)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * torch.eye(1024), Xall.T @ torch.ones(len(Xall)))
    g = BETA * (Dv - THR * bdir)
    sP = torch.nn.functional.silu(XP @ g); scale = sP.mean()
    # ridge map with controls -> 0 ; held-out check by pair
    def fit(mask):
        idx = torch.randperm(len(XN), generator=torch.Generator().manual_seed(0))[:int(mask.sum())]
        Xf = torch.cat([Xn[mask], XN[idx]]); Cf_ = torch.cat([C[mask], torch.zeros(len(idx), 1024)])
        W = torch.linalg.solve(Xf.T @ Xf + LAM * torch.eye(1024), Xf.T @ Cf_)
        U_, S_, Vh_ = torch.linalg.svd(W)
        return U_[:, :R], S_[:R, None] * Vh_[:R]      # Y ~= (X @ up) @ down
    te = gid % 5 == 0
    Up, Dn = fit(~te)
    tv = te & (src == 2)
    for rr in [32, 48, 64]:
        Uq, Sq, Vq = torch.linalg.svd(Up @ Dn) if False else (None, None, None)
    te = tv
    Ch = (Xn[te] @ Up) @ Dn
    gate_te = torch.nn.functional.silu(Xn[te] @ g)[:, None] / scale
    Chg = Ch * gate_te
    Up, Dn = fit(torch.ones(len(Xn), dtype=torch.bool))
    gN = torch.nn.functional.silu(XN @ g) / scale
    leak = ((XN @ Up) * gN[:, None]) @ Dn
    act = torch.nn.functional.silu(XN @ Lyr.mlp.gate_proj.weight.T) * (XN @ Lyr.mlp.up_proj.weight.T)
    use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
    js = use.argsort()[:R].tolist()
    wpost = 1 + Lyr.post_attention_layernorm.weight
    gam = float((C[te] * C[te]).sum() / (Chg * C[te]).sum()); gam = min(2.0, max(1.0, gam))
    out[l] = dict(js=js, gate=(g / wpost)[None].repeat(R, 1), up=Up.T / wpost[None], down=gam * Dn.T / scale, gain=gam)
    print(f"L{l:2d} {'FA' if not hasattr(Lyr,'linear_attn') else 'LA'} |C| {C.norm(dim=1).mean():.3f} heldout cos {cs(Ch, C[te]).mean():.2f} gated cos {cs(Chg, C[te]).mean():.2f} ratio {Chg.norm(dim=1).mean()/C[te].norm(dim=1).mean():.2f} | "
          f"gate pos p5 {sP.quantile(0.05)/scale:.2f} | leak mean {leak.norm(dim=1).mean():.4f} p99 {leak.norm(dim=1).quantile(0.99):.3f} max {leak.norm(dim=1).max():.2f} | resid {XN.norm(dim=1).mean():.0f} | use {use[js].max():.4f}/{use.median():.4f} | gain {gam:.2f} | {time.time()-t0:.0f}s", flush=True)
    torch.save(out, "lr_all3.pt")
