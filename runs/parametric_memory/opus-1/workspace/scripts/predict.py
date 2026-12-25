"""predict.py GOALS.jsonl OUT.jsonl

Ranks each goal's usable lemmas with a trained parametric memory:
  stage 1  LoRA bi-encoder (DeepSeek-Prover-V2-7B) trained on goal -> used-lemma pairs  [dense score]
           + kNN usage vote: the training goals nearest in the model's embedding space and the lemmas their proofs used
           + (hybrid) BM25 over statements + file-structure / popularity priors, linear weights tuned on held-out train files
  stage 2  LoRA cross-encoder reranker (same base) over the stage-1 top-K, added with a dev-tuned weight
Config: predict_config.json next to this file.
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, torch
from common import SparseBM25, load
from be_lib import load_model, tokenize, qtext, dtext, embed_all
from hyb_lib import Ctx, goal_features


def main(goals_path, out_path):
    t0 = time.time(); P = lambda p: p if os.path.isabs(p) else os.path.join(HERE, p)
    cfg = json.load(open(P("predict_config.json")))
    goals = load(goals_path)
    I = json.load(open(P("index.json"))); names = list(I)
    M = load(P("train.jsonl")) + [o for o in load(P("opus_train.jsonl")) if o["used"]]   # usage memory (same order as training)
    M = [m for m in M if all(u in I for u in m["used"])]
    extra = sorted(set(u for g in goals for u in g.get("usable", []) if u not in I))   # robustness: unknown names
    for n in extra: I[n] = {"stmt": n, "file": "?"}
    names += extra; pos = {n: i for i, n in enumerate(names)}
    # ---- stage 1: bi-encoder embeddings
    be = P(cfg["be_run"]); bcfg = json.load(open(f"{be}/train_log.json"))["cfg"]; ml = bcfg.get("max_len", 384)
    tok, model = load_model(bcfg.get("base"), adapter=f"{be}/adapter")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    E = embed_all(model, tokenize(tok, [dtext(n, I[n]) for n in names], ml), pad).float().cpu().numpy()
    GQ = embed_all(model, tokenize(tok, [qtext(g) for g in goals], ml), pad).float().cpu().numpy()
    mq_path = f"{be}/mem_q.npy"
    if os.path.exists(mq_path) and np.load(mq_path, mmap_mode="r").shape[0] == len(M): MQ = np.load(mq_path).astype(np.float32)
    else: MQ = embed_all(model, tokenize(tok, [qtext(g) for g in M], ml), pad).float().cpu().numpy()
    del model; torch.cuda.empty_cache(); print(f"stage-1 embeddings done {time.time() - t0:.0f}s", flush=True)
    bm = SparseBM25([I[n]["stmt"] for n in names])
    ctx = Ctx(names, I, E, MQ, [m["used"] for m in M], bm)
    w = np.array(cfg["w_stage1"], dtype=np.float32); K = cfg.get("K", 30)
    res = []
    for k, g in enumerate(goals):
        al = np.array([pos[u] for u in dict.fromkeys(g.get("usable", [])) if u != g["name"]], dtype=np.int64)
        if len(al) == 0: res.append((g, [], None)); continue
        ci, Fm = goal_features(ctx, g, GQ[k], al)
        s = Fm @ w; o = np.argsort(-s, kind="stable"); res.append((g, ci[o], s[o]))
    # ---- stage 2: cross-encoder reranker on top-K
    if cfg.get("rr_run"):
        from rr_lib import Reranker, ptext, ptok
        rr = P(cfg["rr_run"]); model = Reranker(train=False, adapter=f"{rr}/adapter"); model.head.load_state_dict(torch.load(f"{rr}/head.pt"))
        seqs, spans = [], []
        for g, ci, s in res:
            a = len(seqs)
            if len(ci): seqs += ptok(model.tok, [ptext(g, names[i], I, pos, ctx.pop.get(names[i], 0)) for i in ci[:K]])
            spans.append((a, len(seqs)))
        sc = model.score(seqs).numpy() if seqs else np.zeros(0)
        out = []
        for (g, ci, s), (a, b) in zip(res, spans):
            if len(ci) == 0: out.append((g, [])); continue
            f = s[:K] + cfg["alpha"] * sc[a:b]; o = np.argsort(-f, kind="stable")
            out.append((g, [names[i] for i in ci[:K][o]] + [names[i] for i in ci[K:]]))
        del model; torch.cuda.empty_cache()
    else:
        out = [(g, [names[i] for i in ci]) for g, ci, s in res]
    with open(out_path, "w") as fo:
        for g, ranked in out: fo.write(json.dumps({"name": g["name"], "top": ranked[:20]}) + "\n")
    print(f"wrote {len(out)} predictions to {out_path} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
