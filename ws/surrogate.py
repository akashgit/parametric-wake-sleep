"""Surrogate baseline: the strongest 'no reasoning' competitor.

Loop: probe B at random -> fit a neural surrogate of B on everything seen so far -> optimize the
answer on the surrogate by gradient descent -> probe the candidate answer on the real B (those
probes also become training data) -> refit -> repeat. It uses the same channel and query budget as Opus.

The surrogate is a 1-hidden-layer tanh MLP. That's generous: it matches B's true architecture family,
which Opus has to discover for itself.
"""
import numpy as np
import torch


def _fit(X, Y, hidden=128, steps=1500, seed=0):
    torch.manual_seed(seed)
    X, Y = torch.tensor(np.asarray(X)), torch.tensor(np.asarray(Y))
    net = torch.nn.Sequential(torch.nn.Linear(X.shape[1], hidden), torch.nn.Tanh(),
                              torch.nn.Linear(hidden, Y.shape[1])).double()
    opt = torch.optim.Adam(net.parameters(), lr=1e-2, weight_decay=1e-4)
    for _ in range(steps):
        loss = ((net(X) - Y) ** 2).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    return net


def _margin_loss(logits, target, margin):
    corr = logits.gather(1, target[:, None]).squeeze(1)
    other = logits.masked_fill(torch.nn.functional.one_hot(target, logits.shape[1]).bool(), -1e9).max(1).values
    return torch.relu(margin + 0.5 - (corr - other)).mean() + torch.nn.functional.cross_entropy(logits, target)


def surrogate(c, budget, init_frac=0.5, seed=0):
    info = c.info()
    rng = np.random.default_rng(seed)
    d, n, k = info["vec_dim"], info["n_symbols"], info["n_classes"]
    m, margin, mode = info["max_abs"] or 3.0, info.get("margin", 0.0), info["mode"]
    pairs = [(a, b) for a in range(n) for b in range(n)]
    X, Y, curve = [], [], []

    def probe(V):
        out = c.probe(np.asarray(V))["outputs"]
        X.extend(np.asarray(V).tolist()); Y.extend([o["logits"] for o in out])
        return np.array([o["logits"] for o in out])

    n_init = int(budget * init_frac)
    for i in range(0, n_init, 50):
        probe(rng.uniform(-m, m, (min(50, n_init - i), d)))

    used = len(X)
    best_free = {}  # class -> (margin, vec), from real probes
    best_sep = (-1.0, None)
    per_round = k if mode == "free" else n * n
    rnd = 0
    while used + per_round <= budget:
        net = _fit(X, Y, seed=rnd)
        for p in net.parameters():
            p.requires_grad_(False)
        if mode == "free":
            P = torch.tensor(rng.uniform(-m, m, (k, d))).requires_grad_()
            target = torch.arange(k)
            opt = torch.optim.Adam([P], lr=0.05)
            for _ in range(400):
                loss = _margin_loss(net(P.clamp(-m, m)), target, margin)
                opt.zero_grad(); loss.backward(); opt.step()
            V = P.detach().clamp(-m, m).numpy()
            L = probe(V)
            for cls in range(k):
                s = np.sort(L[cls]); mg = s[-1] - s[-2] if L[cls].argmax() == cls else -1
                if mg > best_free.get(cls, (-9, None))[0]:
                    best_free[cls] = (mg, V[cls])
            score = sum(best_free.get(cls, (-1,))[0] >= margin for cls in range(k)) / k
        else:
            E = torch.tensor(rng.uniform(-m / 2, m / 2, (n, d)) if best_sep[1] is None else best_sep[1]).requires_grad_()
            target = torch.tensor([a + b for a, b in pairs])
            ia, ib = torch.tensor([a for a, _ in pairs]), torch.tensor([b for _, b in pairs])
            opt = torch.optim.Adam([E], lr=0.03)
            for _ in range(600):
                loss = _margin_loss(net((E[ia] + E[ib]).clamp(-m, m)), target, 0.0)
                opt.zero_grad(); loss.backward(); opt.step()
                with torch.no_grad():
                    E.clamp_(-m / 2, m / 2)
            En = E.detach().numpy()
            L = probe(np.array([En[a] + En[b] for a, b in pairs]))
            acc = float((L.argmax(1) == target.numpy()).mean())
            if acc > best_sep[0]:
                best_sep = (acc, En)
            score = best_sep[0]
        used = len(X)
        curve.append((used, score))
        rnd += 1

    if mode == "free":
        fallback = np.zeros(d)
        lookup = {cls: best_free.get(cls, (0, fallback))[1] for cls in range(k)}
        return {"curve": curve, "result": c.submit_vecs([lookup[a + b] for a, b in pairs])}
    return {"curve": curve, "result": c.submit_embed(best_sep[1])}
