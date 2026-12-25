"""Encode memory (train) goals with a trained bi-encoder, build hybrid features, tune weights on DEV, report DEV + VAL."""
import os, sys, json, time, collections
sys.path.insert(0, os.getcwd())
from common import *
from hyb_lib import *
import numpy as np
RUN = json.load(open("hyb_cfg.json"))["run"] if os.path.exists("hyb_cfg.json") else "be1"
OUT = f"runs/{RUN}"; t0 = time.time()
cfg = json.load(open(f"{OUT}/train_log.json"))["cfg"]
I = load_index(); names = list(I); pos = {n: i for i, n in enumerate(names)}
T = load("train.jsonl"); V = load("val.jsonl"); O = [o for o in load("opus_train.jsonl") if o["used"] and all(u in I for u in o["used"])]
dev_files = set(json.load(open("runs/dev_files.json"))); D = [t for t in T if t["file"] in dev_files]
M_all = T + O
if not os.path.exists(f"{OUT}/mem_q.npy"):
    import torch
    from be_lib import *
    tok, model = load_model(cfg.get("base", BASE), adapter=f"{OUT}/adapter")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    MQ = embed_all(model, tokenize(tok, [qtext(g) for g in M_all], cfg["max_len"]), pad).float().cpu().numpy()
    np.save(f"{OUT}/mem_q.npy", MQ.astype(np.float16)); del model; torch.cuda.empty_cache()
    print("memory encoded", time.time() - t0, flush=True)
MQ = np.load(f"{OUT}/mem_q.npy").astype(np.float32)
E = np.load(f"{OUT}/doc_emb.npy").astype(np.float32); VQ = np.load(f"{OUT}/val_q.npy").astype(np.float32); DQ = np.load(f"{OUT}/dev_q.npy").astype(np.float32)
bm = SparseBM25([I[n]["stmt"] for n in names])
# downstream files (cannot be imported) for dev candidate sets
edges = collections.defaultdict(set)
for t in T:
    for u in t["used"]:
        if I[u]["file"] != t["file"]: edges[I[u]["file"]].add(t["file"])   # used-file -> user-file
def downstream(f):
    seen = set(); st_ = [f]
    while st_:
        x = st_.pop()
        for y in edges.get(x, ()):
            if y not in seen: seen.add(y); st_.append(y)
    return seen
file_of = np.array([I[n]["file"] for n in names])
mem_dev = [k for k, g in enumerate(M_all) if g.get("file") not in dev_files]
ctx_dev = Ctx(names, I, E, MQ[mem_dev], [M_all[k]["used"] for k in mem_dev], bm)
ctx_val = Ctx(names, I, E, MQ, [g["used"] for g in M_all], bm)
def build(goals, QE, ctx, allowed_fn):
    out = []
    for k, g in enumerate(goals):
        al = allowed_fn(g); ci, Fm = goal_features(ctx, g, QE[k], al)
        tg = set(u for u in dict.fromkeys(g["used"]) if u != g["name"] and pos.get(u, -1) in set(al.tolist()))
        if not tg: continue
        y = np.array([names[i] in tg for i in ci]); out.append((ci, Fm, y, len(tg)))
    return out
ds_cache = {}
def allowed_dev(g):
    f = g["file"]
    if f not in ds_cache:
        ds = downstream(f); ds_cache[f] = np.array([i for i in range(len(names)) if file_of[i] not in ds])
    a = ds_cache[f]; return a[a != pos[g["name"]]]
def allowed_val(g):
    return np.array([pos[u] for u in g["usable"] if u != g["name"]])
DEV = build(D, DQ, ctx_dev, allowed_dev); print("dev built", len(DEV), time.time() - t0, flush=True)
VAL = build(V, VQ, ctx_val, allowed_val); print("val built", len(VAL), time.time() - t0, flush=True)
print("dev mean allowed", np.mean([len(allowed_dev(g)) for g in D[:50]]), "pool size dev", np.mean([len(x[0]) for x in DEV]), "val", np.mean([len(x[0]) for x in VAL]))
print("pool coverage (frac targets in pool) dev", np.mean([x[2].sum() / x[3] for x in DEV]), "val", np.mean([x[2].sum() / x[3] for x in VAL]))
def R(data, w, k=10):
    w = np.asarray(w, dtype=np.float32); r = []
    for ci, Fm, y, nt in data:
        s = Fm @ w; o = np.argsort(-s, kind="stable")[:k]; r.append(y[o].sum() / nt)
    return float(np.mean(r))
GRID = [0, 0.03, 0.1, 0.3, 1, 3, 10, 30]
def tune(free, anchor, data, passes=3):
    w = np.zeros(len(FEATS)); w[FEATS.index(anchor)] = 1.0; best = R(data, w)
    for _ in range(passes):
        for f in free:
            j = FEATS.index(f)
            for v in GRID:
                w2 = w.copy(); w2[j] = v; r = R(data, w2)
                if r > best + 1e-9: best, w = r, w2
    return w, best
ST = ["sfp", "sd", "pop", "near"]
variants = [("BM25 (text only)", [], "b"), ("BM25+struct+pop (text+structure, no model)", ST, "b"),
            ("dense (model only)", [], "d"), ("kNN-vote via model (model only)", [], "knn"),
            ("dense+kNN (model only)", ["knn"], "d"), ("dense+kNN+struct+pop (model+structure, no BM25)", ["knn"] + ST, "d"),
            ("dense+BM25", ["b"], "d"), ("HYBRID all", ["knn", "b"] + ST, "d")]
res = {}
for nm, free, anc in variants:
    w, rd = tune(free, anc, DEV)
    rv = {k: R(VAL, w, k) for k in [1, 5, 10, 20]}
    res[nm] = dict(w=w.tolist(), dev10=rd, val=rv)
    print(f"{nm:55s} dev R@10 {rd:.4f} | val R@1 {rv[1]:.4f} R@5 {rv[5]:.4f} R@10 {rv[10]:.4f} R@20 {rv[20]:.4f} | w {dict(zip(FEATS, np.round(w, 3)))}", flush=True)
json.dump(res, open(f"{OUT}/hybrid_results.json", "w"), indent=1)
def per_goal(data, w, k=10):
    w = np.asarray(w, dtype=np.float32); return np.array([y[np.argsort(-(Fm @ w), kind="stable")[:k]].sum() / nt for ci, Fm, y, nt in data])
br = np.random.default_rng(0); bs = br.integers(0, len(VAL), size=(5000, len(VAL)))
for a, b in [("dense (model only)", "BM25 (text only)"), ("dense+kNN+struct+pop (model+structure, no BM25)", "BM25+struct+pop (text+structure, no model)"),
             ("HYBRID all", "BM25+struct+pop (text+structure, no model)"), ("HYBRID all", "dense+kNN+struct+pop (model+structure, no BM25)")]:
    d = per_goal(VAL, res[a]["w"]) - per_goal(VAL, res[b]["w"]); m = d[bs].mean(1)
    print(f"paired bootstrap VAL R@10: [{a}] - [{b}] = {d.mean():+.4f}  95% CI [{np.percentile(m, 2.5):+.4f}, {np.percentile(m, 97.5):+.4f}]")
# breakdown of val hits@10 by target type
def hits(data, w):
    w = np.asarray(w, dtype=np.float32); H = []
    for ci, Fm, y, nt in data:
        o = np.argsort(-(Fm @ w), kind="stable")[:10]; top = set(ci[o].tolist())
        H.append({names[i]: (i in top) for i, yy in zip(ci, y) if yy})
    return H
VG = [g for g in V if any(u != g["name"] and u in set(g["usable"]) for u in g["used"])]
cats = collections.defaultdict(lambda: collections.defaultdict(list))
for nm in ["BM25 (text only)", "BM25+struct+pop (text+structure, no model)", "dense (model only)", "dense+kNN+struct+pop (model+structure, no BM25)", "HYBRID all"]:
    H = hits(VAL, res[nm]["w"])
    for g, h in zip(VG, H):
        for t in set(u for u in g["used"] if u != g["name"] and u in set(g["usable"])):
            hit = h.get(t, False); sf = I[t]["file"] == g["file"]; hu = ctx_val.pop.get(t, 0) > 0
            cats[nm][("same-file" if sf else "other-file") + "/" + ("used-in-train" if hu else "never-used-in-train")].append(hit)
            cats[nm]["ALL targets"].append(hit)
print("VAL hit@10 by target category (n targets):")
for c in sorted(cats["HYBRID all"]):
    print(f"  {c:40s} n={len(cats['HYBRID all'][c]):4d} " + " | ".join(f"{nm[:22]} {np.mean(cats[nm][c]):.3f}" for nm in cats))
print("time", time.time() - t0)
