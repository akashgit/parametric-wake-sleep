import sys, os; sys.path.insert(0, '.')
from lib import *
import collections
VN = os.environ.get("VN", "r4v1"); VM = os.environ.get("VM", "dia_v1")
d = load("r2"); ids = d["ids"]; meta = d["m"]
Zv = np.load(f"read_{VN}.npz"); offv = np.concatenate([[0], np.cumsum(Zv["lens"])])
mv = json.load(open("r4_meta.json")); vidx = {m["idx"]: q for q, m in enumerate(mv)}
KL = torch.load("kl_r2.pt")
IMS = tok.convert_tokens_to_ids("<|im_start|>")
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
def reg(ib, p):
    fo = first_tok(ib); ims = [q for q, t in enumerate(ib) if t == IMS]; pe = ims[1] + 7
    return "pre" if p < fo else ("q" if p < ims[1] else ("tmpl" if p < pe - 1 else ("last" if p == pe - 1 else "resp")))
def get(Z, off, i, l): return torch.tensor(Z[f"L{l}"][off[i]:off[i + 1]].astype(np.float32))
for l in [0, 3, 7, 11, 15, 19, 22]:
    S = collections.defaultdict(list)
    A = d["Z"][f"L{l}"]; Av = Zv[f"L{l}"]
    for j in pairs:
        ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib)
        hD = torch.tensor(A[d["off"][j]:d["off"][j + 1]].astype(np.float32))[3 + k:]
        hN = torch.tensor(A[d["off"][j + 1]:d["off"][j + 2]].astype(np.float32))[3:]
        q = vidx[j + 1]; hV = torch.tensor(Av[offv[q]:offv[q + 1]].astype(np.float32))[3:]
        g0 = (hN - hD).norm(dim=1); g1 = (hV - hD).norm(dim=1); c = cs(hV - hN, hD - hN)
        kl = KL[j]
        for t in range(len(g0)):
            r = reg(ib, t + 3)
            key = r + ("*" if (r == "resp" and kl[t] > 0.5) else "")
            S[key].append((g0[t].item(), g1[t].item(), c[t].item()))
    line = f"L{l:2d}"
    for r in ["pre", "q", "tmpl", "last", "resp*", "resp"]:
        v = np.array(S[r]); line += f" | {r}: gap {v[:,0].mean():.2f}->{v[:,1].mean():.2f} ({1 - v[:,1].sum()/v[:,0].sum():+.2f}) cos {v[:,2].mean():.2f}"
    print(line, flush=True)
# logit lens at last layer: awake vs base-nodef vs v1-nodef at decision positions
Mv = model("/home/USER/wsp/edits/" + VM)
def logits(h, Mdl):
    mx, xt, ml = layer_fwd(23, h, Mdl); return Mdl.model.norm(h + mx + ml) @ E.T
agree = collections.Counter(); tot = collections.Counter(); ex = []
for j in pairs:
    ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib)
    la = logits(h_in(d, j, 23), M)[3 + k:]; lb = logits(h_in(d, j + 1, 23), M)[3:]
    q = vidx[j + 1]; hv = torch.tensor(Zv["L22"][offv[q]:offv[q + 1]].astype(np.float32)); lv = logits(hv, Mv)[3:]
    kl = KL[j]
    for t in range(len(kl)):
        p = t + 3
        if p < first_tok(ib) or kl[t] < 0.5: continue
        r = reg(ib, p); aw = la[t].argmax().item(); bn = lb[t].argmax().item(); vv = lv[t].argmax().item()
        tot[r] += 1; agree[(r, "v1=awake")] += vv == aw; agree[(r, "base=awake")] += bn == aw
        if len(ex) < 30 and r in ("resp", "last"):
            ex.append((meta[j]["src"], repr(tok.decode(ib[max(0, p - 6):p + 1])), tok.decode([aw]), tok.decode([bn]), tok.decode([vv]), round(la[t].softmax(-1)[aw].item(), 2), round(lv[t].softmax(-1)[aw].item(), 2)))
print({r: f"v1 {agree[(r,'v1=awake')]/tot[r]:.2f} base {agree[(r,'base=awake')]/tot[r]:.2f} (n={tot[r]})" for r in tot})
for e in ex: print("%s ctx=%s awake=%r base=%r v1=%r p_aw(awake)=%.2f p_aw(v1)=%.2f" % e)
