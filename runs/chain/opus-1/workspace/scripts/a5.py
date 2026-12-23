import sys, os; sys.path.insert(0, '.')
from lib import *
import collections
IMS = tok.convert_tokens_to_ids("<|im_start|>")
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5")}
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt")}
def logits_at(dd, i):
    h = h_in(dd, i, 23); mx, xt, ml = layer_fwd(23, h); return M.model.norm(h + mx + ml) @ E.T
grp = collections.Counter(); ctx = collections.defaultdict(list); klsum = collections.Counter(); tot = 0.0
rows = []
for dn, dd in DS.items():
    for j in range(0, len(dd["m"]), 2):
        if dd["m"][j]["k"] != "def": continue
        ia, ib = dd["ids"][j], dd["ids"][j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
        la = logits_at(dd, j)[3 + k:]; lb = logits_at(dd, j + 1)[3:]
        kl = KL[dn][j]
        for t in range(fo - 3, len(kl)):
            p = t + 3; tot += kl[t].item()
            if kl[t] < 1.0: continue
            aw = tok.decode([la[t].argmax().item()]); nd = tok.decode([lb[t].argmax().item()])
            grp[aw] += 1; klsum[aw] += kl[t].item()
            if len(ctx[aw]) < 4: ctx[aw].append(repr(tok.decode(ib[max(0, p - 6):p + 1])) + f"(nd:{nd!r})")
print("total KL after first ◇", round(tot, 1))
for aw, n in grp.most_common(45):
    print(f"{aw!r:14s} n={n:4d} KLsum={klsum[aw]:7.1f}  ", " | ".join(ctx[aw]))
