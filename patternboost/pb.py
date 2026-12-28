"""Wake–sleep into external weights on a search problem (PatternBoost-style pilot).

Problem: the most edges in a graph on N vertices with no 4-cycle (C4). Optimum ex(N, C4) is known up to N = 40 (OEIS A006855).
Every candidate is checked exactly, so there is no judging.

Wake  = local search: greedy insertion (seed edges first, in the seed's order, then all other pairs at random) + K rounds of
        "drop r random edges, re-add greedily", keeping moves that do not lose edges.
Sleep = train a small transformer on the best graphs found so far (edge bit-strings after a degree-based relabelling).
Arms (same number of local searches per generation, same K):
  plain : seeds are empty graphs (pure local search, restarted).
  elite : seeds are elite graphs from the database with a fraction of edges dropped (evolution without weights).
  model : seeds are samples from the transformer trained on the database (wake–sleep into weights).
  hybrid: half elite seeds, half model samples (does the model add anything to evolution?).
  transfer:PATH : like model, but the first generation starts from a model trained at another N (permanence / reuse).

    python pb.py OUT N ARM [--gens 20] [--searches 4000] [--K 30] [--procs 32] [--top 4000] [--seed 0] [--init MODEL.pt]
state: OUT/log.jsonl (one line per generation), OUT/db.npz, OUT/model.pt
"""
import json, math, os, random, sys, time
import multiprocessing as mp
import numpy as np

EX_C4 = [0, 0, 1, 3, 4, 6, 7, 9, 11, 13, 16, 18, 21, 24, 27, 30, 33, 36, 39, 42, 46, 50, 52, 56, 59, 63, 68, 72, 76, 80, 85, 90, 92,
         96, 102, 106, 110, 113, 117, 122, 127]          # index = N


def arg(name, default):
    if name in sys.argv:
        v = sys.argv[sys.argv.index(name) + 1]; return type(default)(v) if default is not None else v
    return default


# ---------------- graphs as neighbour bitmasks ----------------
def pairs(n):
    """Colex order: the pairs among the first m vertices come first, so a model trained at N=m is a prefix model at larger N."""
    return [(i, j) for j in range(n) for i in range(j)]


def can_add(nb, u, v):
    """Adding uv creates a C4 iff some a in N(u)-v and b in N(v)-u are adjacent."""
    Nv = nb[v] & ~(1 << u); m = nb[u] & ~(1 << v)
    while m:
        low = m & -m; a = low.bit_length() - 1; m ^= low
        if nb[a] & Nv: return False
    return True


def greedy(n, nb, order):
    for (u, v) in order:
        if not (nb[u] >> v) & 1 and can_add(nb, u, v):
            nb[u] |= 1 << v; nb[v] |= 1 << u
    return nb


def edges_of(n, nb): return [(u, v) for u in range(n) for v in range(u + 1, n) if (nb[u] >> v) & 1]


def is_c4_free(n, nb):
    for u in range(n):
        for v in range(u + 1, n):
            if bin(nb[u] & nb[v]).count("1") > 1: return False
    return True


def local_search(args):
    n, seed_edges, K, rs = args
    rng = random.Random(rs); P = pairs(n)
    nb = [0] * n
    se = list(seed_edges); rest = P[:]; rng.shuffle(rest)
    greedy(n, nb, se + rest)
    E = edges_of(n, nb); best = len(E)
    for _ in range(K):
        r = rng.choice((1, 1, 2, 2, 3))
        drop = rng.sample(E, min(r, len(E)))
        nb2 = nb[:]
        for (u, v) in drop: nb2[u] &= ~(1 << v); nb2[v] &= ~(1 << u)
        order = P[:]; rng.shuffle(order)
        greedy(n, nb2, order)
        E2 = edges_of(n, nb2)
        if len(E2) >= best: nb, E, best = nb2, E2, len(E2)
    return best, canon_bits(n, nb)


def canon_bits(n, nb):
    """Degree-based relabelling (not a full canonical form): sort by degree, then by sorted neighbour degrees."""
    deg = [bin(x).count("1") for x in nb]
    key = lambda u: (-deg[u], sorted((-deg[w] for w in range(n) if (nb[u] >> w) & 1)))
    perm = sorted(range(n), key=key); pos = {u: i for i, u in enumerate(perm)}
    bits = np.zeros(n * (n - 1) // 2, dtype=np.uint8); idx = {p: k for k, p in enumerate(pairs(n))}
    for (u, v) in edges_of(n, nb):
        a, b = sorted((pos[u], pos[v])); bits[idx[(a, b)]] = 1
    return bits


def bits_to_edges(n, bits, rng, shuffle=True):
    P = pairs(n); e = [P[k] for k in np.nonzero(bits)[0]]
    if shuffle: rng.shuffle(e)
    return e


# ---------------- the weights: a small autoregressive transformer over edge bits ----------------
def make_model(L, d=128, layers=4, heads=4):
    import torch, torch.nn as nn

    class GPT(nn.Module):
        def __init__(s):
            super().__init__()
            s.tok = nn.Embedding(3, d); s.pos = nn.Embedding(L + 1, d)
            s.blocks = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, heads, 4 * d, dropout=0.0, batch_first=True, norm_first=True), layers)
            s.ln = nn.LayerNorm(d); s.head = nn.Linear(d, 2)
            s.register_buffer("mask", torch.triu(torch.full((L + 1, L + 1), float("-inf")), 1))

        def forward(s, x):            # x: (B, T) tokens in {0,1,2=BOS}
            T = x.shape[1]
            h = s.tok(x) + s.pos(torch.arange(T, device=x.device))
            h = s.blocks(h, mask=s.mask[:T, :T], is_causal=True)
            return s.head(s.ln(h))
    return GPT()


def train(model, bits, steps, dev, bs=64, lr=3e-4):
    import torch, torch.nn.functional as F
    model.train(); opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    X = torch.tensor(bits, dtype=torch.long)
    for st in range(steps):
        b = X[torch.randint(0, len(X), (bs,))].to(dev)
        inp = torch.cat([torch.full((bs, 1), 2, device=dev), b[:, :-1]], 1)
        loss = F.cross_entropy(model(inp).reshape(-1, 2), b.reshape(-1))
        opt.zero_grad(); loss.backward(); opt.step()
    return float(loss)


def sample(model, num, L, dev, temp=1.0, bs=128):
    import torch
    model.eval(); out = []
    with torch.no_grad():
        for i in range(0, num, bs):
            B = min(bs, num - i); x = torch.full((B, 1), 2, device=dev, dtype=torch.long)
            for t in range(L):
                p = torch.softmax(model(x)[:, -1] / temp, -1)
                x = torch.cat([x, torch.multinomial(p, 1)], 1)
            out.append(x[:, 1:].cpu().numpy().astype(np.uint8))
    return np.concatenate(out)


# ---------------- driver ----------------
def main():
    out, n, arm = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    G, S, K, procs, top, seed = arg("--gens", 20), arg("--searches", 4000), arg("--K", 30), arg("--procs", 32), arg("--top", 4000), arg("--seed", 0)
    os.makedirs(out, exist_ok=True); L = n * (n - 1) // 2; rng = random.Random(seed); opt = EX_C4[n] if n < len(EX_C4) else None
    logp = f"{out}/log.jsonl"; start_gen = sum(1 for _ in open(logp)) if os.path.exists(logp) else 0
    db = {}                                                    # bits.tobytes() -> score
    if os.path.exists(f"{out}/db.npz"):
        z = np.load(f"{out}/db.npz"); db = {b.tobytes(): int(s) for b, s in zip(z["bits"], z["score"])}
    model = dev = None
    TS, TT = arg("--train-steps", 400), arg("--train-top", 0) or None
    if arm.startswith("model") or arm.startswith("transfer") or arm == "hybrid":
        import torch
        dev = "cuda" if torch.cuda.is_available() else "cpu"; torch.manual_seed(seed)
        model = make_model(L).to(dev)
        init = f"{out}/model.pt" if os.path.exists(f"{out}/model.pt") else (arm.split(":", 1)[1] if arm.startswith("transfer:") else None)
        if init:
            sd = torch.load(init, map_location=dev)
            if sd["pos.weight"].shape != model.pos.weight.shape:     # another N: copy what fits (positions past the old length stay random)
                own = model.state_dict()
                for k, v in sd.items():
                    if k in own and own[k].shape == v.shape: own[k] = v
                    elif k in ("pos.weight",):
                        m = min(v.shape[0], own[k].shape[0]); own[k][:m] = v[:m]
                    elif k == "mask": pass
                model.load_state_dict(own)
            else: model.load_state_dict(sd)
    pool = mp.Pool(procs)
    for g in range(start_gen, G):
        t0 = time.time(); info = {}
        ranked = sorted(db.items(), key=lambda kv: -kv[1])[:top]
        if g == 0 and not (arm.startswith("transfer") and model is not None):
            seeds = [[] for _ in range(S)]                     # generation 0: everyone starts from empty graphs
        elif arm == "plain":
            seeds = [[] for _ in range(S)]
        elif arm == "elite" or (arm == "hybrid" and model is None):
            el = [np.frombuffer(b, dtype=np.uint8) for b, _ in ranked[: max(1, top // 4)]]
            seeds = []
            for _ in range(S):
                e = bits_to_edges(n, el[rng.randrange(len(el))], rng); k = int(len(e) * rng.uniform(0.1, 0.4))
                seeds.append(e[k:])
        else:
            if ranked:
                X = np.stack([np.frombuffer(b, dtype=np.uint8) for b, _ in ranked[:TT]])
                first = not os.path.exists(f"{out}/model.pt") and g == start_gen
                tt = time.time(); info["loss"] = train(model, X, max(1500, TS) if first else TS, dev); info["train_s"] = round(time.time() - tt)
            nm = S // 2 if arm == "hybrid" else S
            tt = time.time(); Y = sample(model, nm, L, dev); info["sample_s"] = round(time.time() - tt)
            info["sample_edges"] = float(Y.sum(1).mean())
            seeds = [bits_to_edges(n, y, rng) for y in Y]
            if arm == "hybrid":
                el = [np.frombuffer(b, dtype=np.uint8) for b, _ in ranked[: max(1, top // 4)]]
                for _ in range(S - nm):
                    e = bits_to_edges(n, el[rng.randrange(len(el))], rng); k = int(len(e) * rng.uniform(0.1, 0.4))
                    seeds.append(e[k:])
        res = pool.map(local_search, [(n, s, K, rng.randrange(1 << 30)) for s in seeds], chunksize=16)
        for sc, b in res:
            kb = b.tobytes()
            if db.get(kb, -1) < sc: db[kb] = sc
        scores = np.array([sc for sc, _ in res]); best = max(db.values())
        if arm == "hybrid": info.update(model_half_best=int(scores[:S // 2].max()), elite_half_best=int(scores[S // 2:].max()),
                                        model_half_mean=round(float(scores[:S // 2].mean()), 2), elite_half_mean=round(float(scores[S // 2:].mean()), 2))
        bb = np.frombuffer(max(db.items(), key=lambda kv: kv[1])[0], dtype=np.uint8); nbv = [0] * n
        for (u, v) in bits_to_edges(n, bb, rng, shuffle=False): nbv[u] |= 1 << v; nbv[v] |= 1 << u
        assert is_c4_free(n, nbv) and int(bb.sum()) == best, "best graph fails the exact check"
        topk = sorted(db.values(), reverse=True)[:100]
        rec = dict(gen=g, arm=arm, n=n, best=best, opt=opt, gen_best=int(scores.max()), gen_mean=round(float(scores.mean()), 2),
                   top100=round(float(np.mean(topk)), 2), hits_opt=int(sum(1 for v in db.values() if opt and v >= opt)), db=len(db),
                   secs=round(time.time() - t0), **info)
        with open(logp, "a") as f: f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)
        keep = sorted(db.items(), key=lambda kv: -kv[1])[: 4 * top]
        np.savez(f"{out}/db.npz", bits=np.stack([np.frombuffer(b, dtype=np.uint8) for b, _ in keep]), score=np.array([s for _, s in keep]))
        if model is not None:
            import torch; torch.save(model.state_dict(), f"{out}/model.pt")
    pool.close()


if __name__ == "__main__":
    main()
