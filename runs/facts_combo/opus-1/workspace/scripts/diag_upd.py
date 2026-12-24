"""Where does each model's weight update act? Per layer: relative MLP-output perturbation on general-text inputs vs fact-context inputs,
  rel_gen(l) = sum_m tr(dW_m Sg dW_m^T) / tr(W_m Sg W_m^T),  rel_fact(l) likewise with Sf  (Sf, Sg = input second moments measured in g1)."""
import os, sys, json, torch
sys.path.insert(0, os.getcwd())
from cc import *
from transformers import AutoModelForCausalLM
Sf, Sg = [{k: v.cuda() for k, v in d.items()} for d in torch.load("projstats_g1.pt")]
base = {n: p.detach().cuda().float() for n, p in AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).named_parameters() if ".mlp." in n}
MODELS = [x.split(":") for x in os.environ.get("MODELS", "g1:ckpt_g1,p2a:ckpt_p2a").split(",")]
R = {}
for name, path in MODELS:
    W = {n: p.detach().cuda().float() for n, p in AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16).named_parameters() if ".mlp." in n}
    rg, rf = [], []
    for l in range(24):
        ng = dg = nf = df = 0.0
        for m, s in (("gate_proj", "gate_proj"), ("up_proj", "gate_proj"), ("down_proj", "down_proj")):
            n = f"model.layers.{l}.mlp.{m}.weight"; k = f"model.layers.{l}.mlp.{s}"; W0 = base[n]; dW = W[n] - W0
            ng += float(torch.einsum("oi,ij,oj->", dW, Sg[k], dW)); dg += float(torch.einsum("oi,ij,oj->", W0, Sg[k], W0))
            nf += float(torch.einsum("oi,ij,oj->", dW, Sf[k], dW)); df += float(torch.einsum("oi,ij,oj->", W0, Sf[k], W0))
        rg.append(round(ng / dg, 5)); rf.append(round(nf / df, 5))
    R[name] = {"rel_gen_by_layer": rg, "rel_fact_by_layer": rf, "mean_rel_gen": round(sum(rg) / 24, 5), "mean_rel_fact": round(sum(rf) / 24, 5),
               "fact_to_gen_ratio": round(sum(rf) / max(sum(rg), 1e-12), 2)}
    print(name, json.dumps(R[name]), flush=True)
    del W; torch.cuda.empty_cache()
json.dump(R, open("diag_upd.json", "w"))
