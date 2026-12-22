# Attention from response positions to definition tokens in full-attention layers (CPU, from recorded residuals)
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
texts = json.load(open("r5.json")); meta = json.load(open("r5_meta.json"))
Z = np.load("read_r5.npz"); lens = Z["lens"]; off = np.concatenate([[0], np.cumsum(lens)])
ids = [tok(t).input_ids for t in texts]
rows = json.load(open("rows5.json"))
rot = M.model.rotary_emb
FULL = [3, 7, 11, 15, 19, 23]
def attn_parts(l, h_in):  # h_in: [T,1024] input to layer l
    L = M.model.layers[l]; A = L.self_attn
    x = L.input_layernorm(h_in)[None]
    T = x.shape[1]
    q, gate = torch.chunk(A.q_proj(x).view(1, T, -1, 512), 2, dim=-1)
    gate = gate.reshape(1, T, -1)
    q = A.q_norm(q.view(1, T, -1, 256)).transpose(1, 2)
    k = A.k_norm(A.k_proj(x).view(1, T, -1, 256)).transpose(1, 2)
    v = A.v_proj(x).view(1, T, -1, 256).transpose(1, 2)
    pid = torch.arange(T)[None]
    cos, sin = rot(x, pid)
    from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb
    q, k = apply_rotary_pos_emb(q, k, cos, sin)
    k = k.repeat_interleave(4, dim=1); v = v.repeat_interleave(4, dim=1)
    s = (q @ k.transpose(-1, -2)) * A.scaling
    s = s + torch.triu(torch.full((T, T), -1e9), 1)
    w = s.softmax(-1)[0]  # [H,T,T]
    return w, v[0], torch.sigmoid(gate[0]).view(T, 8, 256), A.o_proj
crit_by_pair = {}
for p, ja, jb, g, *_ in rows[:300]:
    crit_by_pair.setdefault(p, []).append((ja, jb))
res = {l: {"mass_crit": [], "mass_all": [], "contrib_proj": [], "contrib_norm": [], "diff_norm": []} for l in FULL}
with torch.no_grad():
    for p in range(0, len(texts), 2):
        a, b = p, p + 1
        na, nb = len(ids[a]), len(ids[b])
        ds, de = 3, na - (nb - 3)   # definition span in def text
        rs = max(j for j, t in enumerate(ids[a]) if tok.decode([t]) == "</think>") + 2
        crit = crit_by_pair.get(p, [])
        for l in FULL:
            h_in = torch.tensor(Z[f"L{l-1}"][off[a]:off[a+1]].astype(np.float32))
            w, v, gt, o = attn_parts(l, h_in)
            mass = w[:, :, ds:de].sum(-1)  # [H,T]
            res[l]["mass_all"].append(mass[:, rs:].mean(1).numpy())
            if crit:
                ja_ = [c[0] for c in crit]
                res[l]["mass_crit"].append(mass[:, ja_].mean(1).numpy())
                # contribution from def tokens
                cd = torch.einsum("htj,hjd->thd", w[:, ja_, ds:de], v[:, ds:de])  # [n,H,256]
                cd = (cd * gt[ja_]).reshape(len(ja_), -1)
                cvec = o(cd)  # [n,1024]
                # actual residual diff after this layer
                dfa = torch.tensor(Z[f"L{l}"][off[a] + np.array(ja_)].astype(np.float32) - Z[f"L{l}"][off[b] + np.array([c[1] for c in crit])].astype(np.float32))
                dfb = torch.tensor(Z[f"L{l-1}"][off[a] + np.array(ja_)].astype(np.float32) - Z[f"L{l-1}"][off[b] + np.array([c[1] for c in crit])].astype(np.float32))
                inc = dfa - dfb
                res[l]["contrib_norm"].append(cvec.norm(dim=1).mean().item())
                res[l]["diff_norm"].append(inc.norm(dim=1).mean().item())
                res[l]["contrib_proj"].append(torch.nn.functional.cosine_similarity(cvec, inc, dim=1).mean().item())
for l in FULL:
    r = res[l]
    print(f"L{l} def-mass per head (crit): {np.round(np.mean(r['mass_crit'],0),2)}  (all resp): {np.round(np.mean(r['mass_all'],0),2)}")
    print(f"     |def contrib| {np.mean(r['contrib_norm']):.2f}  |layer inc of diff| {np.mean(r['diff_norm']):.2f}  cos {np.mean(r['contrib_proj']):.2f}")
