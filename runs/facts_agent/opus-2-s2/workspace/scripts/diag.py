"""Activation diagnostics: (1) logit-lens emergence of the answer / bridge entity across layers at the last prompt token,
(2) residual-stream alignment of the doc-free model with the awake teacher (doc in context), (3) where the weight change lives."""
import json, os, sys, time, math, random
sys.path.insert(0, os.path.expanduser("~/wsp/fagent")); os.chdir(os.path.expanduser("~/wsp/fagent"))
from common import *
STUDENT = os.environ.get("STUDENT", "ckpt_v2a")
OUT = os.environ.get("DIAGOUT", "diag.json")

def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
    base = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.bfloat16).cuda().eval()
    stud = AutoModelForCausalLM.from_pretrained(STUDENT, dtype=torch.bfloat16).cuda().eval()
    rng = random.Random(0)
    qs = [q for q in probe_questions() if q["t"] == 0]
    sample = []
    for key in ["direct", "reversal", "twohop"]:
        sub = [q for q in qs if q["type"] == key]; rng.shuffle(sub); sample += sub[:40]
    def first_tok(s): return tok(s, add_special_tokens=False).input_ids[0]
    def bridge(q):
        if q["rel"] == "mentor_city" or q["rel"] == "mentor_prof": return gold("mentor", q["n"])
        if q["rel"] == "birth_country": return gold("city", q["n"])
        return None
    @torch.no_grad()
    def lens(model, prompt):
        ids = tok(prompt, add_special_tokens=False, return_tensors="pt").input_ids.cuda()
        out = model(input_ids=ids, output_hidden_states=True)
        hs = out.hidden_states  # emb + 24 layers
        inner = model.model
        norm = inner.norm if hasattr(inner, "norm") else inner.language_model.norm
        H = torch.stack([norm(h[0, -1]) for h in hs[:-1]])
        logits = torch.cat([model.lm_head(H).float(), out.logits[0, -1:].float()], 0)   # final layer: the model's own logits
        raw = torch.stack([h[0, -1].float() for h in hs])
        return logits, raw
    res = {"rows": []}
    for q in sample:
        row = {"type": q["type"], "rel": q["rel"]}
        a_t = first_tok(q["a"]); b = bridge(q); b_t = first_tok(b) if b else None
        for name, model, style in [("teacher", base, "user"), ("student", stud, "none"), ("base", base, "none")]:
            lg, raw = lens(model, prompt_for(tok, q["q"], "latent", style))
            rank_a = (lg > lg[:, a_t:a_t + 1]).sum(1).tolist()
            row[name + "_rank_ans"] = rank_a
            if b_t is not None: row[name + "_rank_bridge"] = (lg > lg[:, b_t:b_t + 1]).sum(1).tolist()
            row[name + "_raw"] = raw
        for name in ["student", "base"]:
            row[name + "_cos_teacher"] = torch.nn.functional.cosine_similarity(row[name + "_raw"], row["teacher_raw"], dim=-1).tolist()
        for name in ["teacher", "student", "base"]: del row[name + "_raw"]
        res["rows"].append(row)
    # summaries
    S = {}
    for key in ["direct", "reversal", "twohop"]:
        rows = [r for r in res["rows"] if r["type"] == key]
        for name in ["teacher", "student", "base"]:
            ranks = torch.tensor([r[name + "_rank_ans"] for r in rows]).float()
            S[f"{key}/{name}/top1_by_layer"] = [round(x, 2) for x in (ranks == 0).float().mean(0).tolist()]
            S[f"{key}/{name}/top10_by_layer"] = [round(x, 2) for x in (ranks < 10).float().mean(0).tolist()]
            if key == "twohop":
                br = torch.tensor([r[name + "_rank_bridge"] for r in rows]).float()
                S[f"{key}/{name}/bridge_top10_by_layer"] = [round(x, 2) for x in (br < 10).float().mean(0).tolist()]
        for name in ["student", "base"]:
            S[f"{key}/{name}/cos_to_teacher_by_layer"] = [round(x, 3) for x in torch.tensor([r[name + "_cos_teacher"] for r in rows]).mean(0).tolist()]
    # weight-change localization
    bs = dict(base.named_parameters()); dW = {}
    for n, p in stud.named_parameters():
        if n in bs and p.dim() == 2:
            d = (p.float() - bs[n].float()).norm().item() / (bs[n].float().norm().item() + 1e-8)
            parts = n.split(".")
            li = next((int(x) for x in parts if x.isdigit()), -1); kind = parts[-2]
            dW.setdefault(kind, {})[li] = round(d, 4)
    S["rel_weight_change"] = dW
    # null-space statistics: share of general-text (GSM8K) MLP-input energy in the top-k eigen-directions, and the share of
    # FACT-QUERY input energy that falls in that same protected subspace (how much the constraint "costs" the facts)
    KL = torch.load("gsm_kl.pt")[:200]; stats = {}; fstats = {}; hooks = []; cur = {"d": stats}
    def mk(name):
        def f(mod, inp, out):
            x = inp[0].detach().reshape(-1, inp[0].shape[-1]).float(); cur["d"][name] = cur["d"].get(name, 0) + x.T @ x
        return f
    for name, mod in base.named_modules():
        if name.endswith("mlp.gate_proj") or name.endswith("mlp.down_proj"): hooks.append(mod.register_forward_hook(mk(name)))
    with torch.no_grad():
        for k in KL:
            base(input_ids=torch.tensor([tok(chat(tok, k["user"]), add_special_tokens=False).input_ids + k["resp_ids"]]).cuda())
        cur["d"] = fstats
        for q in probe_questions()[::3]:
            base(input_ids=tok(prompt_for(tok, q["q"], "latent", "none"), add_special_tokens=False, return_tensors="pt").input_ids.cuda())
    for h in hooks: h.remove()
    E = {}
    for name, C in stats.items():
        ev, U = torch.linalg.eigh(C); d = C.shape[0]; Cf = fstats[name]
        for frac in [0.25, 0.5, 0.65, 0.75]:
            kk = int(frac * d); Uk = U[:, -kk:]
            g = (ev[-kk:].sum() / ev.sum()).item(); fct = (torch.trace(Uk.T @ Cf @ Uk) / torch.trace(Cf)).item()
            E.setdefault(f"{name.split('.')[-1]}@{frac}", []).append((round(g, 4), round(fct, 4)))
    S["nullspace_energy(general,fact)_mean_over_layers"] = {k: (round(sum(a for a, _ in v) / len(v), 4), round(sum(b for _, b in v) / len(v), 4)) for k, v in E.items()}
    res["summary"] = S
    json.dump(res, open(OUT, "w"))
    for k, v in S.items(): print(k, v)

if __name__ == "__main__":
    main()
