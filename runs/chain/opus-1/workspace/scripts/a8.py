# First-order CPU estimate of a candidate block set's teacher-forced behaviour, from dia_v8's recorded states (no forward pass).
# Keys (gate/up) are identical across v7/v8/v9, so on v8's states the candidate's block activations are the same;
# only the output vectors differ:  dO_l = a_l(x_l) (Down_cand - Down_v8)^T.  Residual into layer 23 ≈ h22_v8 + sum_l dO_l,
# then layer 23 is run with the candidate's weights.  Validation: candidate v7 (estimated from v8 states) vs the actual
# v7 numbers measured on v7's own states (a7: op-copy top=op 0.81, decision agreement 0.81).
import sys, os; sys.path.insert(0, '.')
from lib import *
import collections, copy
CANDS = os.environ.get("CANDS", "v8,v7,v9").split(",")
d = load("r2"); ids = d["ids"]; meta = d["m"]; KL = torch.load("kl_r2.pt")
mv = json.load(open("r467_meta.json")); qidx = {m["idx"]: q for q, m in enumerate(mv) if m["ds"] == "r2"}
Z = np.load("read_r467v8.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
M8 = model("/home/USER/wsp/edits/dia_v8")
B = {c: torch.load(f"blk_{c}.pt") for c in set(CANDS) | {"v8"}}
M23 = {}
for c in CANDS:
    m = copy.deepcopy(M8.model.layers[23]); p = B[c][23]; js = torch.tensor(p["js"])
    m.mlp.gate_proj.weight[js] = p["gate"]; m.mlp.up_proj.weight[js] = p["up"]; m.mlp.down_proj.weight[:, js] = p["down"]
    M23[c] = m
OPS = {tok.convert_tokens_to_ids(s) for s in ["ast", "star", "circ", "opl", "ot"]}
DIAM = {tok.convert_tokens_to_ids(s) for s in ["iamond", "diamond"]}
def L23(h, lay):
    x = lay.input_layernorm(h)[None]; T = x.shape[1]; pe = rot(x, torch.arange(T)[None])
    mx = lay.self_attn(hidden_states=x, position_embeddings=pe, attention_mask=None)[0][0]
    xt = lay.post_attention_layernorm(h + mx); return M8.model.norm(h + mx + lay.mlp(xt)) @ E.T
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
st = collections.Counter()
GRP = collections.defaultdict(collections.Counter)
for j in pairs:
    ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib); q = qidx[j + 1]
    hA = h_in(d, j, 23); mxA, _, mlA = layer_fwd(23, hA); la = (M.model.norm(hA + mxA + mlA) @ E.T)[k:]
    H = [M8.model.embed_tokens.weight[torch.tensor(ib)]] + [torch.tensor(Z[f"L{l}"][off[q]:off[q + 1]].astype(np.float32)) for l in range(23)]
    dO = {c: torch.zeros_like(H[0]) for c in CANDS}
    for l in range(23):
        h0 = H[l]; x = post(l, h0, mixer(l, h0, M8), M8); p8 = B["v8"][l]
        a = torch.nn.functional.silu(x @ p8["gate"].T) * (x @ p8["up"].T)
        for c in CANDS: dO[c] += a @ (B[c][l]["down"] - p8["down"]).T
    lg = {c: L23(H[23] + dO[c], M23[c]) for c in CANDS}
    kl = KL[j]
    for t in range(len(kl)):
        p = t + 3
        if p < fo or kl[t] < 0.5: continue
        aw = la[p].argmax().item(); g = tok.decode([aw]); st["n"] += 1; GRP[g]["n"] += 1
        for c in CANDS:
            top = lg[c][p].argmax().item(); st[(c, "agree")] += top == aw; GRP[g][c] += top == aw
            if aw in OPS:
                st[(c, "op_n")] += 1; st[(c, "op_top=op")] += top in OPS; st[(c, "op_top=diam")] += top in DIAM
                st[(c, "op_p_aw")] += lg[c][p].softmax(-1)[aw].item()
n = st["n"]
for c in CANDS:
    on = max(1, st[(c, "op_n")])
    print(f"{c}: decision agreement {st[(c,'agree')]/n:.3f} | op-copy n={on} top=op {st[(c,'op_top=op')]/on:.2f} top=diam {st[(c,'op_top=diam')]/on:.2f} p_aw {st[(c,'op_p_aw')]/on:.2f}")
print("per awake-next-token group (n>=25):")
for g, cnt in sorted(GRP.items(), key=lambda kv: -kv[1]["n"]):
    if cnt["n"] >= 25: print(f"  {g!r:10s} n={cnt['n']:4d} " + " ".join(f"{c} {cnt[c]/cnt['n']:.2f}" for c in CANDS))
