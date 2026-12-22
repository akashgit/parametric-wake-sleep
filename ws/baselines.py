"""Blind baselines: they use B through the same server and the same query budget as Opus, but with no reasoning.

If Opus's queries-to-accuracy curve beats these, it's evidence that Opus is *modeling* B (learning its
language) rather than searching blindly.

TODO (exercise): write a smarter `surrogate` baseline. Probe random vectors, fit a model of B
(e.g. ridge regression on random features, or a small MLP), then optimize on the surrogate.
That's the "numerical analyst" baseline, and the one Opus most needs to beat.
"""
import numpy as np


def random_search_free(c, budget, batch=25, seed=0):
    """Free mode: sample random vectors and keep the first one that lands in each class."""
    info = c.info()
    rng = np.random.default_rng(seed)
    d, k, m = info["vec_dim"], info["n_classes"], info["max_abs"] or 3.0
    margin = info.get("margin", 0.0)
    found, best_margin, curve, used = {}, {}, [], 0
    while used < budget:
        n = min(batch, budget - used)
        V = rng.uniform(-m, m, (n, d))
        out = c.probe(V)["outputs"]
        used += n
        for v, o in zip(V, out):
            top2 = sorted(o["logits"])[-2:]
            mg = top2[1] - top2[0]
            if mg > best_margin.get(o["argmax"], -1):  # keep the most confident vector per class
                found[o["argmax"]], best_margin[o["argmax"]] = v, mg
        curve.append((used, sum(mg >= margin for mg in best_margin.values()) / k))
    pairs = c.pairs()
    fallback = next(iter(found.values()))
    vecs = [found.get(a + b, fallback) for a, b in pairs]
    return {"curve": curve, "classes_found": sorted(found), "result": c.submit_vecs(vecs)}


def es_separable(c, budget, sigma=0.5, seed=0):
    """Separable mode: (1+1)-evolution strategy on the embedding table.
    Each fitness evaluation costs n_symbols^2 queries (all pairs), so it's very query-hungry by design."""
    info = c.info()
    rng = np.random.default_rng(seed)
    n, d, m = info["n_symbols"], info["vec_dim"], (info["max_abs"] or 3.0) / 2
    pairs = [(a, b) for a in range(n) for b in range(n)]
    target = np.array([a + b for a, b in pairs])

    def fitness(E):
        X = np.clip([E[a] + E[b] for a, b in pairs], -2 * m, 2 * m)
        out = c.probe(X)["outputs"]
        return float(np.mean([o["argmax"] for o in out] == target))

    E = rng.uniform(-m, m, (n, d))
    best, used, curve = fitness(E), n * n, []
    curve.append((used, best))
    while used + n * n <= budget:
        cand = np.clip(E + sigma * rng.normal(size=E.shape), -m, m)
        f = fitness(cand)
        used += n * n
        if f >= best:
            E, best = cand, f
        curve.append((used, best))
    return {"curve": curve, "result": c.submit_embed(E)}
