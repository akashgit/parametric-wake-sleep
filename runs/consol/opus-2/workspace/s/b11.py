# "Definition vector" consolidation: in ⊛ contexts, add (at the MLPs of full-attention layers 3,7,11,15,19)
# the mean residual change that the in-context definition causes over the preceding block of layers,
# measured at all positions from the question's ⊛ onward (prompt tail + answer).
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb
torch.set_grad_enabled(False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
rot = M.model.rotary_emb
INJ = {3: (-1, 3), 7: (3, 7), 11: (7, 11), 15: (11, 15), 19: (15, 22)}   # layer: (from, to) diff increment
BETA, LAM = 14.0, 10.0
def load(name):
    t = json.load(open(f"{name}.json")); m = json.load(open(f"{name}_meta.json"))
    Z = np.load(f"read_{name}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return t, m, Z, off, [tok(x).input_ids for x in t]
R5 = load("r5"); R9 = load("r9"); R3 = load("r3")
def attn_out(l, h_in):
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
    out = torch.einsum("htj,hjd->thd", s.softmax(-1)[0], vv[0]) * gate
    return A.o_proj(out.reshape(T, -1))
def mlp_in(l, h): return M.model.layers[l].post_attention_layernorm(h + attn_out(l, h))
def first_star(ids_):
    for j in range(1, len(ids_)):
        if ids_[j] == 249 and ids_[j-1] == 51245: return j
    return None
def last_star(ids_): return max(j for j in range(1, len(ids_)) if ids_[j] == 249 and ids_[j-1] == 51245)
texts, meta, Z, off, ids = R5
# mean def-nodef diff per layer over aligned positions from question ⊛ onward
def meandiff(l):
    if l < 0: return torch.zeros(1024), 0.0
    ds = []
    for p in range(0, len(texts), 2):
        a, b = p, p + 1; na, nb = len(ids[a]), len(ids[b])
        ja = np.arange(last_star(ids[a]), na); jb = ja - (na - nb)
        ds.append(Z[f"L{l}"][off[a] + ja].astype(np.float32) - Z[f"L{l}"][off[b] + jb].astype(np.float32))
    ds = torch.tensor(np.concatenate(ds)); m = ds.mean(0)
    return m, torch.nn.functional.cosine_similarity(ds, m[None], dim=1).mean().item()
E = M.model.embed_tokens.weight; nw = 1 + M.model.norm.weight
out = {}
for l, (f, t) in INJ.items():
    mt, ct = meandiff(t); mf, _ = meandiff(f)
    inc = mt - mf
    lg = (inc / inc.pow(2).mean().sqrt() * nw) @ E.T
    print(f"L{l}: inc {f}->{t} |inc| {inc.norm():.2f}  |meandiff@{t}| {mt.norm():.2f} cos-to-mean {ct:.2f}  lens: {[tok.decode([i]) for i in lg.topk(10).indices.tolist()]}")
    Lyr = M.model.layers[l]
    # detector on MLP-input space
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
    g = BETA * (Dv - 0.5 * bdir)
    actP = torch.nn.functional.silu(XP @ g) * (XP @ bdir); actN = torch.nn.functional.silu(XN @ g) * (XN @ bdir)
    scale = actP.mean()
    print(f"   detector act: pos mean {actP.mean():.2f} p5 {actP.quantile(0.05):.2f} | neg mean {actN.mean():.4f} p99 {actN.quantile(0.99):.3f} p99.9 {actN.quantile(0.999):.2f} max {actN.max():.2f}  (n pos {len(XP)}, neg {len(XN)})")
    act = torch.nn.functional.silu(XN @ Lyr.mlp.gate_proj.weight.T) * (XN @ Lyr.mlp.up_proj.weight.T)
    use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
    j = int(use.argmin())
    wpost = 1 + Lyr.post_attention_layernorm.weight
    out[l] = dict(js=[j], gate=(g / wpost)[None], up=(bdir / wpost)[None], down=(inc / scale)[:, None])
    torch.save(dict(Dv=Dv, bdir=bdir), f"det_L{l}.pt")
torch.save(out, "dv_3_7_11_15_19.pt")
