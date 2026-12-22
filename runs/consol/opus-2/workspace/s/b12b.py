# Consolidate the definition read-out of each full-attention layer into a gated low-rank MLP block.
# Target (from the awake run): C_l(p) = sum_{h,i in def} w_hi(p) * o_proj_h(gate_h(p) * v_i)   (exact, CPU)
# Model: C_l(p) ~= W_l x~(p) where x~ = no-definition MLP input at the same position; W_l = per-token
# attention-weight probes composed with the definition values (== ridge map), truncated to rank R by SVD.
# Neuron k: gate = ⊛-context detector (shared), up = right singular vector, down = left singular vector * s_k.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb
torch.set_grad_enabled(False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
rot = M.model.rotary_emb
LAYERS = [3, 7, 11, 15, 19, 23]
RANKS = [8, 16, 32, 64]
R = 32
BETA, LAM = 14.0, 10.0
DS, DE = 3, 22
def load(name):
    t = json.load(open(f"{name}.json")); m = json.load(open(f"{name}_meta.json"))
    Z = np.load(f"read_{name}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return t, m, Z, off, [tok(x).input_ids for x in t]
R5 = load("r5"); R9 = load("r9"); R3 = load("r3")
def attn(l, h_in):
    L = M.model.layers[l]; A = L.self_attn
    x = L.input_layernorm(h_in)[None]; T = x.shape[1]
    q, gate = torch.chunk(A.q_proj(x).view(1, T, -1, 512), 2, dim=-1)
    gate = torch.sigmoid(gate.reshape(T, 8, 256))
    q = A.q_norm(q.view(1, T, -1, 256)).transpose(1, 2)
    k = A.k_norm(A.k_proj(x).view(1, T, -1, 256)).transpose(1, 2)
    v = A.v_proj(x).view(1, T, -1, 256).transpose(1, 2)
    cos, sin = rot(x, torch.arange(T)[None])
    qe, ke = apply_rotary_pos_emb(q, k, cos, sin)
    kk = ke.repeat_interleave(4, 1); vv = v.repeat_interleave(4, 1)
    s = (qe @ kk.transpose(-1, -2)) * A.scaling + torch.triu(torch.full((T, T), -1e9), 1)
    w = s.softmax(-1)[0]
    out = torch.einsum("htj,hjd->thd", w, vv[0]) * gate
    return dict(w=w, v=v[0], gate=gate, out=A.o_proj(out.reshape(T, -1)))
def mlp_in(l, h): return M.model.layers[l].post_attention_layernorm(h + attn(l, h)["out"])
def first_star(ids_):
    for j in range(1, len(ids_)):
        if ids_[j] == 249 and ids_[j-1] == 51245: return j
    return None
def last_star(ids_): return max(j for j in range(1, len(ids_)) if ids_[j] == 249 and ids_[j-1] == 51245)
cs = lambda A_, B_: torch.nn.functional.cosine_similarity(A_, B_, dim=1)
rows = json.load(open("rows5.json")); crit_set = set((p, ja) for p, ja, jb, g, *_ in rows[:300])
out = {}
for l in LAYERS:
    Lyr = M.model.layers[l]; A = Lyr.self_attn
    texts, meta, Z, off, ids = R5
    Xn, C, crit, grp = [], [], [], []
    for p in range(0, len(texts), 2):
        a, b = p, p + 1; na, nb = len(ids[a]), len(ids[b])
        Pa = attn(l, torch.tensor(Z[f"L{l-1}"][off[a]:off[a+1]].astype(np.float32)))
        xb = mlp_in(l, torch.tensor(Z[f"L{l-1}"][off[b]:off[b+1]].astype(np.float32)))
        ja = torch.arange(last_star(ids[a]), na); jb = ja - (na - nb)
        wd = Pa["w"][:, ja, DS:DE]
        Vd = Pa["v"][:, DS:DE].repeat_interleave(4, 0)
        cd = torch.einsum("hnj,hjd->nhd", wd, Vd) * Pa["gate"][ja]
        C.append(A.o_proj(cd.reshape(len(ja), -1))); Xn.append(xb[jb])
        crit += [(p, int(j)) in crit_set for j in ja]; grp += [p // 2] * len(ja)
    Xn = torch.cat(Xn); C = torch.cat(C); crit = torch.tensor(crit); grp = torch.tensor(grp)
    # held-out evaluation (split by text) of the ridge map and its rank truncations
    te = grp % 4 == 0; tr = ~te
    def ridge(X, Y): return torch.linalg.solve(X.T @ X + LAM * torch.eye(1024), X.T @ Y)   # [1024,1024]: Y ~= X W
    W = ridge(Xn[tr], C[tr])
    U_, S_, Vh_ = torch.linalg.svd(W)
    msg = []
    for r in RANKS:
        Wr = (U_[:, :r] * S_[:r]) @ Vh_[:r]
        Ch = Xn[te] @ Wr
        msg.append(f"r{r}: cos {cs(Ch, C[te]).mean():.2f}/crit {cs(Ch[crit[te]], C[te][crit[te]]).mean():.2f} ratio {(Ch.norm(dim=1).mean()/C[te].norm(dim=1).mean()):.2f}")
    print(f"L{l} |C| {C.norm(dim=1).mean():.2f} heldout " + " | ".join(msg))
    # detector (gate) on MLP-input space
    XP, XN = [], []
    for (tx, me, Zz, of, ii) in [R5, R9, R3]:
        for i in range(len(tx)):
            x = mlp_in(l, torch.tensor(Zz[f"L{l-1}"][of[i]:of[i+1]].astype(np.float32)))
            fs = first_star(ii[i])
            if fs is None: XN.append(x)
            else: XN.append(x[:fs]); XP.append(x[fs:])
    XP = torch.cat(XP); XN = torch.cat(XN)
    Xall = torch.cat([XP, XN]); y = torch.cat([torch.ones(len(XP)), torch.zeros(len(XN))])
    wts = torch.where(y > 0, 1.0, len(XP) / len(XN))
    Dv = torch.linalg.solve((Xall * wts[:, None]).T @ Xall + LAM * torch.eye(1024), (Xall * wts[:, None]).T @ y)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * torch.eye(1024), Xall.T @ torch.ones(len(Xall)))
    THR = 0.6
    g = BETA * (Dv - THR * bdir)
    # final map: ⊛-context targets C, control positions target 0 (subsampled, weight 1)
    idx = torch.randperm(len(XN), generator=torch.Generator().manual_seed(0))[:len(Xn)]
    Xf = torch.cat([Xn, XN[idx]]); Cf = torch.cat([C, torch.zeros(len(idx), 1024)])
    W = ridge(Xf, Cf); U_, S_, Vh_ = torch.linalg.svd(W)
    Wr = (U_[:, :R] * S_[:R]) @ Vh_[:R]
    print(f"   final map on r5 (in-sample) cos {cs(Xn @ Wr, C).mean():.2f} ratio {((Xn@Wr).norm(dim=1).mean()/C.norm(dim=1).mean()):.2f}")
    sP = torch.nn.functional.silu(XP @ g); scale = sP.mean()
    # neurons: act_k = silu(g.x) * (Vh_k . x) ; down_k = U_k * S_k / scale
    gN = torch.nn.functional.silu(XN @ g) / scale
    leak = (gN[:, None] * (XN @ Vh_[:R].T)) @ (U_[:, :R] * S_[:R]).T
    print(f"   gate pos mean {sP.mean():.2f} p5 {sP.quantile(0.05):.2f}; controls leak |out| mean {leak.norm(dim=1).mean():.4f} p99 {leak.norm(dim=1).quantile(0.99):.3f} max {leak.norm(dim=1).max():.3f}")
    act = torch.nn.functional.silu(XN @ Lyr.mlp.gate_proj.weight.T) * (XN @ Lyr.mlp.up_proj.weight.T)
    use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
    js = use.argsort()[:R].tolist()
    wpost = 1 + Lyr.post_attention_layernorm.weight
    out[l] = dict(js=js, gate=(g / wpost)[None].repeat(R, 1), up=Vh_[:R] / wpost[None], down=(U_[:, :R] * S_[:R]) / scale)
    print(f"   repurposed use max {use[js].max():.4f} vs median {use.median():.4f}")
torch.save(out, "lr_full2.pt")
