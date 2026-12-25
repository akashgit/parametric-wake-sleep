"""Ablation: zero-shot last-token embeddings (no contrastive training) from the base prover and from the generatively slept model."""
import os, sys, json, time
sys.path.insert(0, os.getcwd())
from common import *
from be_lib import *
import torch
I = load_index(); names = list(I); pos = {n: i for i, n in enumerate(names)}; V = load("val.jsonl")
for tag, path in [("base DeepSeek-Prover-V2-7B", BASE), ("slept rec/m1/comb (name-generation sleep recipe)", os.path.expanduser("~/wsp/pc/rec/m1/comb"))]:
    t0 = time.time(); tok, model = load_model(path)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    E = embed_all(model, tokenize(tok, [dtext(n, I[n]) for n in names]), pad).float()
    Q = embed_all(model, tokenize(tok, [qtext(g) for g in V]), pad).float()
    for center in [False, True]:
        e, q = E, Q
        if center:   # LLM last-token states are anisotropic; mean-centering is the standard zero-shot fix
            mu = E.mean(0, keepdim=True); e = torch.nn.functional.normalize(E - mu, dim=-1); q = torch.nn.functional.normalize(Q - mu, dim=-1)
        S = (q @ e.T).cpu().numpy(); R = {}
        for k, g in enumerate(V):
            U = [u for u in g["usable"] if u != g["name"]]; ii = np.array([pos[u] for u in U]); R[g["name"]] = [U[j] for j in np.argsort(-S[k, ii], kind="stable")]
        print(f"ZERO-SHOT {tag} centered={center}: val R@10 {recall_at(V, R, 10)[0]:.4f} R@50 {recall_at(V, R, 50)[0]:.4f}  ({time.time() - t0:.0f}s)", flush=True)
    del model; torch.cuda.empty_cache()
