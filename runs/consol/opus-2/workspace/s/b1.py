# Build per-layer gated injection neurons at the ⊛ position.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("r3.json")); meta = json.load(open("r3_meta.json"))
Z = np.load("read_r3.npz"); lens = Z["lens"]; off = np.concatenate([[0], np.cumsum(lens)])
ids = [tok(t).input_ids for t in texts]; allids = np.concatenate(ids)
NL = 24
H = [M.model.embed_tokens.weight.data[torch.tensor(allids)].numpy()] + [Z[f"L{l}"].astype(np.float32) for l in range(NL)]  # H[l] = input to layer l
pos = np.zeros(len(allids), bool)
for i in range(len(ids)):
    for j in range(1, len(ids[i])):
        if ids[i][j] == 249 and ids[i][j-1] == 51245: pos[off[i] + j] = True
print("n star tokens", pos.sum())
def qstar(i): return off[i] + max(j for j, t in enumerate(ids[i]) if t == 249)
pairs = [(i, i + 1) for i in range(0, 96, 2)]
diff = [np.zeros(1024, np.float32)] + [np.mean([H[l+1][qstar(a)] - H[l+1][qstar(b)] for a, b in pairs], 0) for l in range(NL)]
# diff[l+1] = mean diff after layer l ; inc for layer l = diff[l+1]-diff[l]
def rn(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
params = {}
mask_neg = ~pos
for l in range(NL - 1):  # layers 0..22
    inc = diff[l+1] - diff[l]
    zi, zo = rn(H[l]), rn(H[l+1])
    u = np.concatenate([zi[pos], zo[pos]]).mean(0) - np.concatenate([zi[mask_neg], zo[mask_neg]]).mean(0)
    c = np.concatenate([zi, zo]).mean(0); c = c / (c @ c)  # c.z ~ 1 on average
    sp = np.concatenate([zi[pos] @ u, zo[pos] @ u]); sn = np.concatenate([zi[mask_neg] @ u, zo[mask_neg] @ u])
    cz = np.concatenate([zi @ c, zo @ c])
    tau = 0.5 * (np.percentile(sp, 2) + np.percentile(sn, 99.99))
    # gate = alpha*(u.z - tau*c.z)
    gp = np.concatenate([zi[pos], zo[pos]]) @ u - tau * (np.concatenate([zi[pos], zo[pos]]) @ c)
    gn = np.concatenate([zi[mask_neg], zo[mask_neg]]) @ u - tau * (np.concatenate([zi[mask_neg], zo[mask_neg]]) @ c)
    alpha = 8.0 / np.percentile(gp, 10)
    gp, gn = gp * alpha, gn * alpha
    up_p = np.concatenate([zi[pos], zo[pos]]) @ c
    act_p = (gp / (1 + np.exp(-gp))) * up_p
    scale = act_p.mean()
    # choose least-used neuron (proxy activations from z_in)
    mlp = M.model.layers[l].mlp; w = M.model.layers[l].post_attention_layernorm.weight.data.numpy()
    X = torch.tensor(zi * (1 + w))
    act = torch.nn.functional.silu(X @ mlp.gate_proj.weight.data.T) * (X @ mlp.up_proj.weight.data.T)
    use = act.abs().mean(0) * mlp.down_proj.weight.data.norm(dim=0)
    j = int(use.argmin())
    gneg = gn / (1 + np.exp(-gn))
    print(f"L{l} |inc|={np.linalg.norm(inc):.2f} sep: pos min {gp.min():.1f} p10 {np.percentile(gp,10):.1f} | neg max {gn.max():.1f} p99.9 {np.percentile(gn,99.9):.1f}"
          f" leak max {np.abs(gneg).max():.3f} cz std {cz.std():.3f} neuron {j} use {use[j]:.4f} vs median {use.median():.4f}")
    params[l] = dict(j=j, gate=(alpha * (u - tau * c) / (1 + w)), up=(c / (1 + w)), down=inc / scale)
torch.save({l: {k: (torch.tensor(v) if not isinstance(v, int) else v) for k, v in p.items()} for l, p in params.items()}, "inj1.pt")
np.save("diff_qstar.npy", np.array(diff))
