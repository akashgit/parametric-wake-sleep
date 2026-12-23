# Teacher-forced diagnostic on the awake trajectories (r2 pairs; no-def sequence = no-def prompt + awake response):
# per phrasing source, top-1 agreement of v7 / v8 last-layer prediction with the awake model's argmax at decision
# positions (KL>0.5), and at the operator-copy step after "(a \" what each model predicts.
import sys, os; sys.path.insert(0, '.')
from lib import *
import collections
d = load("r2"); ids = d["ids"]; meta = d["m"]
KL = torch.load("kl_r2.pt")
mv = json.load(open("r467_meta.json")); qidx = {m["idx"]: q for q, m in enumerate(mv) if m["ds"] == "r2"}
VS = {}
for v in ["v7", "v8"]:
    Z = np.load(f"read_r467{v}.npz"); VS[v] = (Z, np.concatenate([[0], np.cumsum(Z["lens"])]), model(f"/home/USER/wsp/edits/dia_{v}"))
def logits(h, Mdl):
    mx, xt, ml = layer_fwd(23, h, Mdl); return Mdl.model.norm(h + mx + ml) @ E.T
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
OPS = set()
for s in ["opl", "ot", "odot", "circ", "ast", "star", "circled"]:
    t = tok.convert_tokens_to_ids(s)
    if t is not None and t != tok.unk_token_id: OPS.add(t)
DIAM = set(tok(" \\diamond").input_ids[1:] + tok("\\diamond").input_ids[1:])
print("OPS", [tok.decode([t]) for t in OPS], "DIAM", [tok.decode([t]) for t in DIAM])
agree = collections.Counter(); tot = collections.Counter(); opstat = collections.Counter(); ex = []
for j in pairs:
    ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); src = meta[j]["src"]; fo = first_tok(ib)
    la = logits(h_in(d, j, 23), M)[k:]
    lv = {}
    for v, (Z, off, Mdl) in VS.items():
        q = qidx[j + 1]; lv[v] = logits(torch.tensor(Z["L22"][off[q]:off[q + 1]].astype(np.float32)), Mdl)
    kl = KL[j]
    for t in range(len(kl)):
        p = t + 3
        if p < fo or kl[t] < 0.5: continue
        aw = la[p].argmax().item(); tot[src] += 1; tot["all"] += 1
        for v in VS:
            ok = lv[v][p].argmax().item() == aw; agree[(src, v)] += ok; agree[("all", v)] += ok
        if aw in OPS:
            opstat["n"] += 1
            for v in VS:
                pv = lv[v][p].softmax(-1); top = lv[v][p].argmax().item()
                opstat[(v, "top=op")] += top in OPS; opstat[(v, "top=diam")] += top in DIAM
                opstat[(v, "p_aw")] += pv[aw].item()
                if len(ex) < 16 and v == "v8": ex.append((src, repr(tok.decode(ib[max(0, p - 8):p + 1])), tok.decode([aw]), tok.decode([top]), round(pv[aw].item(), 2)))
for s in sorted(tot): print(f"{s:12s} n={tot[s]:4d} v7 {agree[(s,'v7')]/tot[s]:.2f} v8 {agree[(s,'v8')]/tot[s]:.2f}")
n = max(1, opstat["n"]); print("operator-copy steps n=%d" % opstat["n"], {k: round(v / n, 2) for k, v in opstat.items() if k != "n"})
for e in ex: print(e)
