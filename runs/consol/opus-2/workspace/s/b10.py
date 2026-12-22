# Build "consolidated definition" neurons: per full-attention layer & head, one MLP neuron that
# reproduces the head's read-out from the definition tokens:  act ~= m_h(x) (definition attention mass),
# value = U_h (head's mean definition content per unit mass, from the definition tokens' V through o_proj),
# gated by a "⊛ in context" detector so it is silent elsewhere.
import json, sys, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb
torch.set_grad_enabled(False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
rot = M.model.rotary_emb
LAYERS = [3, 7, 11, 15, 19, 23]
BETA, KAPPA, LAM = 8.0, 1.5, 10.0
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
def mlp_in(l, h_in):
    P = attn(l, h_in); return M.model.layers[l].post_attention_layernorm(h_in + P["out"]), P
def first_star(ids_):
    for j in range(1, len(ids_)):
        if ids_[j] == 249 and ids_[j-1] == 51245: return j
    return None
def last_star(ids_):
    return max(j for j in range(1, len(ids_)) if ids_[j] == 249 and ids_[j-1] == 51245)
cs = lambda A_, B_: torch.nn.functional.cosine_similarity(A_, B_, dim=1)
out = {}
for l in LAYERS:
    Lyr = M.model.layers[l]; A = Lyr.self_attn
    texts, meta, Z, off, ids = R5
    Xn, MASS, CH = [], [], []   # nodef mlp input, def mass [n,8], per-head def contribution [n,8,1024]
    Xd = []
    for p in range(0, len(texts), 2):
        a, b = p, p + 1; na, nb = len(ids[a]), len(ids[b])
        Pa = attn(l, torch.tensor(Z[f"L{l-1}"][off[a]:off[a+1]].astype(np.float32)))
        xb, _ = mlp_in(l, torch.tensor(Z[f"L{l-1}"][off[b]:off[b+1]].astype(np.float32)))
        qs = last_star(ids[a]); ja = torch.arange(qs, na); jb = ja - (na - nb)
        wd = Pa["w"][:, ja, DS:DE]
        Vd = Pa["v"][:, DS:DE].repeat_interleave(4, 0)
        cdh = torch.einsum("hnj,hjd->nhd", wd, Vd) * Pa["gate"][ja]   # [n,8,256]
        Wo = A.o_proj.weight.view(1024, 8, 256)
        CH.append(torch.einsum("nhd,ehd->nhe", cdh, Wo))
        MASS.append(wd.sum(-1).T); Xn.append(xb[jb])
    Xn = torch.cat(Xn); MASS = torch.cat(MASS); CH = torch.cat(CH)
    U = CH.sum(0) / MASS.sum(0)[:, None]          # [8,1024] content per unit mass
    Ctrue = CH.sum(1)
    # ---- ⊛-context detector + bias direction on MLP-input space
    XP, XN = [Xn], []
    for (texts_, meta_, Z_, off_, ids_) in [R9, R3]:
        for i in range(len(texts_)):
            h = torch.tensor(Z_[f"L{l-1}"][off_[i]:off_[i+1]].astype(np.float32))
            x, _ = mlp_in(l, h)
            fs = first_star(ids_[i])
            isdef = texts_[i].count("⊛") > 1 or "Definition" in texts_[i]
            if fs is None: XN.append(x)
            else:
                XN.append(x[:fs]); XP.append(x[fs:])
    XP = torch.cat(XP); XN = torch.cat(XN)
    Xall = torch.cat([XP, XN]); y = torch.cat([torch.ones(len(XP)), torch.zeros(len(XN))])
    wts = torch.where(y > 0, 1.0, len(XP) / len(XN))
    Dv = torch.linalg.solve((Xall * wts[:, None]).T @ Xall + LAM * torch.eye(1024), (Xall * wts[:, None]).T @ y)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * torch.eye(1024), Xall.T @ torch.ones(len(Xall)))
    dP, dN = XP @ Dv, XN @ Dv
    print(f"L{l} detector: pos mean {dP.mean():.2f} p1 {dP.quantile(0.01):.2f} | neg mean {dN.mean():.2f} p99 {dN.quantile(0.99):.2f} p99.9 {dN.quantile(0.999):.2f} max {dN.max():.2f} | bias std {(Xall@bdir).std():.3f}")
    # ---- mass probe (linear, targets mass directly), fit on ⊛-context positions (nodef inputs)
    Pm = torch.linalg.solve(Xn.T @ Xn + LAM * torch.eye(1024), Xn.T @ MASS)   # [1024,8]
    mhat = Xn @ Pm
    print(f"   mass probe corr {np.corrcoef(mhat.flatten().numpy(), MASS.flatten().numpy())[0,1]:.3f}; mean mass per head {np.round(MASS.mean(0).numpy(),2)}")
    # ---- assemble neurons and evaluate
    G = BETA * (Pm.T + KAPPA * (Dv - bdir)[None])   # [8,1024] gate rows (MLP-input space)
    def virt(X):
        act = torch.nn.functional.silu(X @ G.T) * (X @ bdir)[:, None]
        return act @ (U / BETA)
    Ch = virt(Xn)
    print(f"   r5 (⊛ ctx): |Ctrue| {Ctrue.norm(dim=1).mean():.2f} |Cvirt| {Ch.norm(dim=1).mean():.2f} cos {cs(Ch, Ctrue).mean():.2f}")
    vn = virt(XN).norm(dim=1)
    print(f"   controls: |Cvirt| mean {vn.mean():.4f} p99 {vn.quantile(0.99):.4f} max {vn.max():.3f}; star-ctx (r9 natural) mean {virt(XP[len(Xn):]).norm(dim=1).mean():.3f}")
    # least-used neurons (on control positions)
    act = torch.nn.functional.silu(XN @ Lyr.mlp.gate_proj.weight.T) * (XN @ Lyr.mlp.up_proj.weight.T)
    use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
    js = use.argsort()[:8].tolist()
    print(f"   repurposed neurons {js} use {use[js].numpy().round(4)} median {use.median():.4f}")
    wpost = 1 + Lyr.post_attention_layernorm.weight
    out[l] = dict(js=js, gate=G / wpost, up=(bdir / wpost)[None].repeat(8, 1), down=(U / BETA).T)
torch.save(out, "virt_" + "_".join(map(str, LAYERS)) + ".pt")
