import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
NPZ = open("an_r4_args.txt").read().strip()
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.lm_head.weight.detach().numpy()
texts = json.load(open("read4.json")); meta = json.load(open("read4_meta.json"))
Z = np.load(NPZ); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
H23 = Z["L23"].astype(np.float32)
def sm(x): x = x - x.max(-1, keepdims=True); e = np.exp(x); return e / e.sum(-1, keepdims=True)
def tgt(mt):
    a = mt["a"]; k = int(mt["kind"][1])
    return {0: None, 1: "2", 2: "(", 3: str(a)[0]}[k]
for k in range(4):
    for ph in (0, 1):
        for d in (1, 0):
            idx = [i for i, mt in enumerate(meta) if mt["kind"] == f"q{k}" and mt["ph"] == ph and mt["def"] == d]
            P = sm(H23[offs[1:][idx] - 1] @ E.T)
            ex = P[0]; top = [tok.decode([j]) + ":%.2f" % ex[j] for j in np.argsort(-ex)[:5]]
            s = ""
            if tgt(meta[idx[0]]) is not None:
                ps = [P[n, tok.convert_tokens_to_ids(tgt(meta[i]))] for n, i in enumerate(idx)]
                s = f"p(target)={np.mean(ps):.2f} top1={np.mean([P[n].argmax() == tok.convert_tokens_to_ids(tgt(meta[i])) for n, i in enumerate(idx)]):.2f}"
            print(f"q{k} ph{ph} def{d}: {s} | ex {texts[idx[0]][-18:]!r} -> {top}")
# side effects on negatives vs base read2
Zb = np.load("read_r2.npz"); lb = Zb["lens"]; ob = np.concatenate([[0], np.cumsum(lb)])
kls, flips = {}, {}
for i, mt in enumerate(meta):
    if not mt["kind"].startswith("neg"): continue
    j = mt["r2idx"]
    he = H23[offs[i]:offs[i+1]]; hb = Zb["L23"][ob[j]:ob[j+1]].astype(np.float32)
    pe, pb = sm(he @ E.T), sm(hb @ E.T)
    kl = (pb * (np.log(pb + 1e-12) - np.log(pe + 1e-12))).sum(-1)
    kls.setdefault(mt["kind"], []).append(kl.max()); flips.setdefault(mt["kind"], []).append(np.mean(pe.argmax(-1) != pb.argmax(-1)))
for k in kls: print(k, "max-pos KL mean %.4f max %.4f | top1 flip rate %.4f" % (np.mean(kls[k]), np.max(kls[k]), np.mean(flips[k])))
