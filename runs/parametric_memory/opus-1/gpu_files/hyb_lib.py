"""Hybrid feature construction + scoring (shared by hybrid tuning and predict.py)."""
import os, math, collections
import numpy as np

FEATS = ["d", "knn", "b", "sfp", "sd", "pop", "near"]


class Ctx:
    """names: index order list; pos: name->idx; I: index; E: doc embeddings (N x H, float32 normalized, rows aligned to names);
    MQ: memory goal embeddings (M x H); MU: list of used-lists for memory goals; pop: Counter of usage in memory goals; bm: SparseBM25 over names."""
    def __init__(self, names, I, E, MQ, MU, bm, knn_k=32, knn_tau=0.02, pool_d=150, pool_b=150):
        self.names, self.I, self.E, self.MQ, self.MU, self.bm = names, I, E, MQ, MU, bm
        self.pos = {n: i for i, n in enumerate(names)}
        self.pop = collections.Counter(u for us in MU for u in us)
        self.knn_k, self.knn_tau, self.pool_d, self.pool_b = knn_k, knn_tau, pool_d, pool_b
        self.byfile = collections.defaultdict(list)
        for n in names: self.byfile[I[n]["file"]].append(n)


def goal_features(ctx, g, q, allowed_idx):
    """g: goal dict; q: goal embedding (H,); allowed_idx: np.array of candidate indices (usable minus goal).
    Returns (cand_idx array, feature matrix [n x len(FEATS)])."""
    E = ctx.E; names = ctx.names; I = ctx.I
    d_all = E[allowed_idx] @ q
    b_all = ctx.bm.scores(g["stmt"])[allowed_idx]
    # kNN vote over memory goals
    ms = ctx.MQ @ q; top = np.argpartition(-ms, ctx.knn_k)[: ctx.knn_k]; w = np.exp((ms[top] - ms[top].max()) / ctx.knn_tau); w /= w.sum()
    vote = collections.defaultdict(float)
    for wi, m in zip(w, top):
        for u in ctx.MU[m]: vote[u] += wi
    allowed_set = {int(i): k for k, i in enumerate(allowed_idx)}
    pool = set(np.argpartition(-d_all, min(ctx.pool_d, len(d_all) - 1))[: ctx.pool_d].tolist())
    pool |= set(np.argpartition(-b_all, min(ctx.pool_b, len(b_all) - 1))[: ctx.pool_b].tolist())
    for n in ctx.byfile.get(g.get("file"), []):
        k = allowed_set.get(ctx.pos[n]);
        if k is not None: pool.add(k)
    for u in vote:
        k = allowed_set.get(ctx.pos.get(u, -1))
        if k is not None: pool.add(k)
    pool = np.array(sorted(pool)); ci = allowed_idx[pool]
    gp = ctx.pos.get(g["name"], 10 ** 9); gf = g.get("file"); gd = os.path.dirname(gf or "")
    bmax = max(b_all.max(), 1e-9)
    Fm = np.zeros((len(pool), len(FEATS)), dtype=np.float32)
    Fm[:, 0] = d_all[pool] / 0.04
    Fm[:, 1] = [vote.get(names[i], 0.0) for i in ci]
    Fm[:, 2] = b_all[pool] / bmax
    Fm[:, 3] = [1.0 if (I[names[i]]["file"] == gf and i < gp) else 0.0 for i in ci]
    Fm[:, 4] = [1.0 if os.path.dirname(I[names[i]]["file"]) == gd else 0.0 for i in ci]
    Fm[:, 5] = [math.log1p(ctx.pop.get(names[i], 0)) for i in ci]
    Fm[:, 6] = Fm[:, 3] * np.exp(-(gp - ci - 1).clip(0, 10 ** 6) / 8.0) if gp < 10 ** 9 else 0.0
    return ci, Fm


def rank(ci, Fm, w, names, k=20):
    s = Fm @ np.asarray(w, dtype=np.float32)
    o = np.argsort(-s, kind="stable")[:k]
    return [names[ci[j]] for j in o]
