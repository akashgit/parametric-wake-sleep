# Evaluate "virtual definition KV as MLP neurons" approximation on CPU, using recorded residuals.
import json, sys, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb
torch.set_grad_enabled(False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
texts = json.load(open("r5.json")); meta = json.load(open("r5_meta.json"))
Z = np.load("read_r5.npz"); lens = Z["lens"]; off = np.concatenate([[0], np.cumsum(lens)])
Z3 = np.load("read_r3.npz")
ids = [tok(t).input_ids for t in texts]
rows = json.load(open("rows5.json"))
crit_set = set((p, ja) for p, ja, jb, g, *_ in rows[:300])
rot = M.model.rotary_emb
LAYERS = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [7, 11, 15, 19]
BETA, C0, DBAR = 2.0, 3.0, 60
DS, DE = 3, 22
def rn(x): return x / torch.sqrt((x**2).mean(-1, keepdim=True) + 1e-6)
def attn(l, h_in):
    L = M.model.layers[l]; A = L.self_attn
    x = L.input_layernorm(h_in)[None]; T = x.shape[1]
    q, gate = torch.chunk(A.q_proj(x).view(1, T, -1, 512), 2, dim=-1)
    gate = torch.sigmoid(gate.reshape(T, 8, 256))
    qr = A.q_proj(x).view(1, T, -1, 512)[..., :256]  # raw pre-norm q
    q = A.q_norm(q.view(1, T, -1, 256)).transpose(1, 2)
    k = A.k_norm(A.k_proj(x).view(1, T, -1, 256)).transpose(1, 2)
    v = A.v_proj(x).view(1, T, -1, 256).transpose(1, 2)
    cos, sin = rot(x, torch.arange(T)[None])
    qe, ke = apply_rotary_pos_emb(q, k, cos, sin)
    kk = ke.repeat_interleave(4, 1); vv = v.repeat_interleave(4, 1)
    s = (qe @ kk.transpose(-1, -2)) * A.scaling + torch.triu(torch.full((T, T), -1e9), 1)
    lse = torch.logsumexp(s, -1)[0]
    w = s.softmax(-1)[0]
    out = torch.einsum("htj,hjd->thd", w, vv[0]) * gate
    return dict(w=w, v=v[0], k=k[0], gate=gate, out=A.o_proj(out.reshape(T, -1)), lse=lse, qraw=qr[0], s=s[0])
inv_freq = rot.inv_freq  # 32
keep_pair = (inv_freq * DBAR) < 1.0   # low-frequency rotary pairs treated as (mean-)rotated, others dropped
print("kept rotary pairs", int(keep_pair.sum()), "of 32")
for l in LAYERS:
    Lyr = M.model.layers[l]; A = Lyr.self_attn
    # ----- constants from the first def text: def keys/values (pre-RoPE, post-norm)
    a0 = 0
    P0 = attn(l, torch.tensor(Z[f"L{l-1}"][off[a0]:off[a0+1]].astype(np.float32)))
    Kd = P0["k"][:, DS:DE]   # [2,19,256] post k_norm, pre-rope
    Vd = P0["v"][:, DS:DE]   # [2,19,256]
    # gather def-run stats on response positions
    lse_l, gate_l, wd_l, Ctrue, Xn, crit_flag, Hmid_nodef = [], [], [], [], [], [], []
    qrms = []
    for p in range(0, len(texts), 2):
        a, b = p, p + 1; na, nb = len(ids[a]), len(ids[b])
        rs = max(j for j, t in enumerate(ids[a]) if tok.decode([t]) == "</think>") + 2
        Pa = attn(l, torch.tensor(Z[f"L{l-1}"][off[a]:off[a+1]].astype(np.float32)))
        hb = torch.tensor(Z[f"L{l-1}"][off[b]:off[b+1]].astype(np.float32))
        Pb = attn(l, hb)
        ja = torch.arange(rs, na); jb = ja - (na - nb)
        wd = Pa["w"][:, ja, DS:DE]  # [8,n,19]
        cd = torch.einsum("hnj,hjd->nhd", wd, Vd.repeat_interleave(4, 0)) * Pa["gate"][ja]
        Ctrue.append(A.o_proj(cd.reshape(len(ja), -1)))
        lse_l.append(Pa["lse"][:, ja].T); gate_l.append(Pa["gate"][ja]); wd_l.append(wd.permute(1, 0, 2))
        hmid = hb[jb] + Pb["out"][jb]
        Xn.append(Lyr.post_attention_layernorm(hmid)); Hmid_nodef.append(hmid)
        qrms.append(Pa["qraw"][ja].pow(2).mean(-1).sqrt())
        crit_flag += [(p, int(j)) in crit_set for j in ja]
    Ctrue = torch.cat(Ctrue); Xn = torch.cat(Xn); lse = torch.cat(lse_l); G = torch.cat(gate_l); WD = torch.cat(wd_l); crit = torch.tensor(crit_flag)
    qrms = torch.cat(qrms).mean(0)  # [8] mean rms of raw q per head
    gbar = G[crit].mean(0)  # [8,256]
    lse_bar = lse[crit].mean(0)  # [8]
    # bias direction b on MLP-input space
    wpost = Lyr.post_attention_layernorm.weight
    Xb = torch.cat([Lyr.post_attention_layernorm(torch.tensor(Z3[f"L{l-1}"].astype(np.float32))), Lyr.post_attention_layernorm(torch.tensor(Z3[f"L{l}"].astype(np.float32))), Xn])
    bdir = torch.linalg.solve(Xb.T @ Xb + 1.0 * torch.eye(1024), Xb.T @ torch.ones(len(Xb)))
    # map MLP input xt -> approx attention-input xi : xi ~= xt * (1+w_in)/(1+w_post)
    win = Lyr.input_layernorm.weight
    Wq = A.q_proj.weight.view(8, 512, 1024)[:, :256, :]  # raw q rows per head
    qnw = (1 + A.q_norm.weight)  # [256]
    # rotate def keys by mean relative distance for kept low-freq pairs; zero high-freq pairs
    ang = inv_freq * DBAR
    cosv, sinv = torch.cos(ang), torch.sin(ang)
    def eff_key(k):  # k: [...,256]; returns vector kq such that score = q_unrot . kq
        kr, kp = k[..., :64].clone(), k[..., 64:]
        x1, x2 = kr[..., :32], kr[..., 32:]
        # rope with rotate_half: q_rot(p).k_rot(P) = q^T R(P-p) k ; for query unrotated, rotate key by -DBAR
        y1 = x1 * cosv + x2 * sinv; y2 = x2 * cosv - x1 * sinv
        y1 = y1 * keep_pair; y2 = y2 * keep_pair
        return torch.cat([y1, y2, kp], -1)
    neurons = []  # (gate_row, down_col)
    for h in range(8):
        g = h // 4
        for i in range(DE - DS):
            kq = eff_key(Kd[g, i]) * qnw * A.scaling / qrms[h]  # score ~= raw_q . kq
            row = (kq @ Wq[h]) * ((1 + win) / (1 + wpost))   # on MLP input xt
            # gate = BETA*(score - lse_bar + C0) ; bias via bdir
            grow = BETA * row + BETA * (C0 - lse_bar[h]) * bdir
            val = torch.zeros(8, 256); val[h] = gbar[h] * Vd[g, i]
            dcol = A.o_proj(val.reshape(-1)) / (torch.nn.functional.silu(torch.tensor(BETA * C0)))
            neurons.append((grow, dcol))
    GR = torch.stack([n[0] for n in neurons]); DC = torch.stack([n[1] for n in neurons])
    def virt(X):
        act = torch.nn.functional.silu(X @ GR.T) * (X @ bdir)[:, None]
        return act @ DC
    Chat = virt(Xn)
    # oracle: true weights, mean gate
    cd_or = torch.einsum("nhj,hjd->nhd", WD, Vd.repeat_interleave(4, 0)) * gbar
    Cor = A.o_proj(cd_or.reshape(len(WD), -1))
    cs = lambda A_, B_: torch.nn.functional.cosine_similarity(A_, B_, dim=1)
    for nm, m in [("crit", crit), ("all", torch.ones_like(crit))]:
        print(f"L{l} {nm}: |Ctrue| {Ctrue[m].norm(dim=1).mean():.2f} |Chat| {Chat[m].norm(dim=1).mean():.2f} cos(Chat,Ctrue) {cs(Chat[m],Ctrue[m]).mean():.2f}  | oracle-weights cos {cs(Cor[m],Ctrue[m]).mean():.2f}")
    # score proxy quality
    sc = (Xn @ GR.T / BETA)  # approx score - lse_bar + C0 (times bdir ~1)
    true_logw = torch.log(WD.reshape(len(WD), -1) + 1e-9)  # [n, 8*19] ordering h-major matches neurons
    print(f"   score-proxy corr with true log-weight (crit): {np.corrcoef(sc[crit].flatten().numpy(), true_logw[crit].flatten().numpy())[0,1]:.2f}; act>0.05 frac {((torch.nn.functional.silu(Xn@GR.T))>0.05).float().mean():.3f}")
    # per-head mass x mean content oracle
    mass = WD.sum(-1)  # [n,8]
    U = []
    for h in range(8):
        g = h // 4
        cdh = torch.einsum("nj,jd->nd", WD[:, h], Vd[g]) * gbar[h]
        val = torch.zeros(len(WD), 8, 256); val[:, h] = cdh
        ch = A.o_proj(val.reshape(len(WD), -1))   # [n,1024] head-h contribution
        U.append(ch[crit].sum(0) / mass[crit, h].sum())
    U = torch.stack(U)  # [8,1024]
    Cm = mass @ U
    for nm, m in [("crit", crit), ("all", torch.ones_like(crit))]:
        print(f"   per-head mass*meancontent oracle cos ({nm}) {cs(Cm[m],Ctrue[m]).mean():.2f}  |Cm| {Cm[m].norm(dim=1).mean():.2f}")
    # how predictable is per-head mass from nodef MLP input? (ridge probe, 2-fold by text)
    ntxt = torch.tensor(np.concatenate([[p]*int(n) for p, n in zip(range(40), [0]*40)]) if False else [0])
    half = torch.arange(len(Xn)) < len(Xn)//2
    lm = torch.logit(mass.clamp(1e-3, 1-1e-3))
    for tr, te in [(half, ~half), (~half, half)]:
        Wp = torch.linalg.solve(Xn[tr].T @ Xn[tr] + 30*torch.eye(1024), Xn[tr].T @ lm[tr])
        pr = torch.sigmoid(Xn[te] @ Wp)
        Cp = pr @ U
        print(f"   probe-mass heldout: mass corr {np.corrcoef(pr.flatten().numpy(), mass[te].flatten().numpy())[0,1]:.2f}; cos(crit) {cs(Cp[crit[te]], Ctrue[te][crit[te]]).mean():.2f} cos(all) {cs(Cp, Ctrue[te]).mean():.2f}")

