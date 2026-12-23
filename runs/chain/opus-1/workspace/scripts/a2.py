import sys; sys.path.insert(0, '.')
from lib import *
import collections
d = load("r2"); ids = d["ids"]; meta = d["m"]
B = torch.load("blk_v1r48.pt")
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
def logits_at(i):
    h = h_in(d, i, 23); mx, xt, ml = layer_fwd(23, h); hf = M.model.norm(h + mx + ml)
    return hf @ E.T
KLs = {}; info = []
for gi, j in enumerate(pairs):
    ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
    la = logits_at(j)[3 + k:].log_softmax(-1); lb = logits_at(j + 1)[3:].log_softmax(-1)
    kl = (la.exp() * (la - lb)).sum(-1)       # position p (nodef coords) = index + 3
    KLs[j] = kl
    top = kl.argsort(descending=True)[:4]
    for t in top.tolist():
        p = t + 3
        if p + 1 < len(ib):
            info.append((kl[t].item(), meta[j]["src"], p, p >= fo, repr(tok.decode(ib[max(0, p - 8):p + 1])), tok.decode([la[t].argmax().item()]), tok.decode([lb[t].argmax().item()])))
info.sort(reverse=True)
for x in info[:40]: print("KL %.2f %s p=%d after◇=%s ctx=%s awake->%r nodef->%r" % x)
allkl = torch.cat([KLs[j] for j in pairs])
print("KL total", allkl.sum().item(), "fraction of KL mass at positions before first ◇:",
      sum(KLs[j][:first_tok(ids[j + 1]) - 3].sum().item() for j in pairs) / allkl.sum().item())
# KL mass by region
IMS = tok.convert_tokens_to_ids("<|im_start|>")
reg = collections.Counter()
for j in pairs:
    ib = ids[j + 1]; fo = first_tok(ib); ims = [q for q, t in enumerate(ib) if t == IMS]; pe = ims[1] + 7
    for q, v in enumerate(KLs[j].tolist()):
        p = q + 3; r = "pre" if p < fo else ("q" if p < ims[1] else ("tmpl" if p < pe else "resp"))
        reg[r] += v
print({k: round(v / allkl.sum().item(), 3) for k, v in reg.items()})
torch.save({j: KLs[j] for j in pairs}, "kl_r2.pt")
# how well does v1 reproduce T at the high-KL positions vs elsewhere?
for l in [3, 7, 11, 15, 19, 23]:
    hi, lo = [], []
    for j in pairs[::2]:
        ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
        hD = h_in(d, j, l); mF, xF, oF = layer_fwd(l, hD)
        hW = torch.cat([hD[:3], hD[3 + k:]]); mW, xW, oW = layer_fwd(l, hW)
        ps = torch.arange(fo, len(ib)); T = (mF[ps + k] - mW[ps]) + (oF[ps + k] - oW[ps])
        hN = h_in(d, j + 1, l); xt = post(l, hN, mixer(l, hN))[ps]; p = B[l]
        P = (torch.nn.functional.silu(xt @ p["gate"].T) * (xt @ p["up"].T)) @ p["down"].T
        kl = KLs[j][ps - 3]; m = kl > 0.5
        c = cs(P, T); r = P.norm(dim=1) / T.norm(dim=1)
        hi += list(zip(c[m].tolist(), r[m].tolist(), T[m].norm(dim=1).tolist())); lo += list(zip(c[~m].tolist(), r[~m].tolist(), T[~m].norm(dim=1).tolist()))
    hi, lo = np.array(hi), np.array(lo)
    print(f"L{l} highKL n={len(hi)} cos {hi[:,0].mean():.2f} ratio {hi[:,1].mean():.2f} |T| {hi[:,2].mean():.3f} | rest cos {lo[:,0].mean():.2f} ratio {lo[:,1].mean():.2f} |T| {lo[:,2].mean():.3f}")
