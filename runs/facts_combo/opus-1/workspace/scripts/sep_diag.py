"""Can a final-position key->value memory work, and at which layer?
 (a) separability: nearest-centroid (within-class whitened) identification of (rel, subject) from the doc-free model's final-position
     residual after layer l, centroids from half of the phrasings, tested on the other half;
 (b) oracle-key / mean-value: add the teacher's (doc in context) mean residual difference for that (rel, subject), averaged over the
     TRAIN phrasings, at the final position of a TEST phrasing; top-1 of the answer's first token.
Gold answers used for scoring only (diagnostic)."""
import json, os, sys, random, time
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
sys.path.insert(0, os.getcwd())
from cc import *
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
t0 = time.time()
tok = AutoTokenizer.from_pretrained(M); model = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).cuda().eval()
LAY = model.model.layers; NL = len(LAY)
rng = random.Random(1); ppl = rng.sample(PEOPLE, 48)
PRE = {"city": "{n} was born in", "mentor": "{n} was mentored by"}
ex = []
for rel in PRE:
    T_ = TRAIN_T[rel][:8]
    for n in ppl:
        a = gold(rel, n)
        for ti, q in enumerate(T_):
            ex.append(dict(rel=rel, n=n, split="tr" if ti % 2 == 0 else "te", s=chat(tok, q.format(n=n) + SUF["latent"]) + PRE[rel].format(n=n),
                           t=chat(tok, user_doc(DOC, q.format(n=n) + SUF["latent"])) + PRE[rel].format(n=n), tgt=tok(" " + a, add_special_tokens=False).input_ids[0]))
print("examples", len(ex), flush=True)
@torch.no_grad()
def last_states(texts, bs):
    out = []; st = {}
    hs = [LAY[i].register_forward_hook(lambda m, i_, o, i=i: st.__setitem__(i, o[0] if isinstance(o, tuple) else o)) for i in range(NL)]
    for b in range(0, len(texts), bs):
        enc = [tok(x, add_special_tokens=False).input_ids for x in texts[b:b + bs]]; Lm = max(map(len, enc)); pad = tok.pad_token_id
        x = torch.tensor([[pad] * (Lm - len(e)) + e for e in enc]).cuda(); am = torch.tensor([[0] * (Lm - len(e)) + [1] * len(e) for e in enc]).cuda()   # left pad
        model.model(input_ids=x, attention_mask=am)
        out.append(torch.stack([st[i][:, -1].float() for i in range(NL)], 1))
    [h.remove() for h in hs]
    return torch.cat(out)            # [N, NL, 1024]
HS = last_states([e["s"] for e in ex], 64); print("student states t", round(time.time() - t0), flush=True)
HT = last_states([e["t"] for e in ex], 1); print("teacher states t", round(time.time() - t0), flush=True)
cls = sorted({(e["rel"], e["n"]) for e in ex}); ci = {c: k for k, c in enumerate(cls)}
y = torch.tensor([ci[(e["rel"], e["n"])] for e in ex]).cuda(); tr = torch.tensor([e["split"] == "tr" for e in ex]).cuda(); te = ~tr
tg = torch.tensor([e["tgt"] for e in ex]).cuda()
R = {"sep_nc_acc": {}, "oracle_mean_delta_top1": {}, "per_example_delta_top1": {}, "teacher_top1": None, "student_top1": None}
def top1_from(l, Hadd, sel):
    """re-run the doc-free model on sel with Hadd added to the residual after layer l at the final position"""
    idx = sel.nonzero().flatten().tolist(); acc = []
    for b in range(0, len(idx), 64):
        bi = idx[b:b + 64]; enc = [tok(ex[i]["s"], add_special_tokens=False).input_ids for i in bi]; Lm = max(map(len, enc)); pad = tok.pad_token_id
        x = torch.tensor([[pad] * (Lm - len(e)) + e for e in enc]).cuda(); am = torch.tensor([[0] * (Lm - len(e)) + [1] * len(e) for e in enc]).cuda()
        add = Hadd[bi].to(torch.bfloat16) if Hadd is not None else None
        def hk(m, i_, o):
            h = o[0] if isinstance(o, tuple) else o; h[:, -1] += add
            return o
        hh = LAY[l].register_forward_hook(hk) if add is not None else None
        lg = model(input_ids=x, attention_mask=am).logits[:, -1].float()
        if hh: hh.remove()
        acc += (lg.argmax(-1) == tg[bi]).tolist()
    return round(sum(acc) / len(acc), 3)
R["student_top1"] = top1_from(0, None, te)
with torch.no_grad():
    lgT = model.lm_head(model.model.norm(HT[:, -1].to(torch.bfloat16))).float(); R["teacher_top1"] = round(float((lgT.argmax(-1) == tg)[te].float().mean()), 3)
for l in range(9, NL, 2):
    X = HS[:, l]; mu = X[tr].mean(0); Xc = X - mu
    cent = torch.zeros(len(cls), 1024, device="cuda").index_add_(0, y[tr], Xc[tr]); cnt = torch.zeros(len(cls), device="cuda").index_add_(0, y[tr], torch.ones(int(tr.sum()), device="cuda"))
    cent /= cnt.clamp(min=1)[:, None]; Wc = Xc[tr] - cent[y[tr]]; Cw = Wc.T @ Wc / len(Wc); Cw += 0.05 * torch.trace(Cw) / 1024 * torch.eye(1024, device="cuda")
    Li = torch.linalg.cholesky(torch.linalg.inv(Cw.double())).float()
    pred = torch.cdist(Xc[te] @ Li, cent @ Li).argmin(1); R["sep_nc_acc"][l] = round(float((pred == y[te]).float().mean()), 3)
    D = HT[:, l] - HS[:, l]
    md = torch.zeros(len(cls), 1024, device="cuda").index_add_(0, y[tr], D[tr]) / cnt.clamp(min=1)[:, None]
    R["oracle_mean_delta_top1"][l] = top1_from(l, md[y], te)
    R["per_example_delta_top1"][l] = top1_from(l, D, te)
    print(l, R["sep_nc_acc"][l], R["oracle_mean_delta_top1"][l], R["per_example_delta_top1"][l], flush=True)
print(json.dumps(R), flush=True); json.dump(R, open("sep_diag.json", "w")); print("t", round(time.time() - t0))
