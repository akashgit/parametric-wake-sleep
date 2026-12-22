"""E0c: add a skill (subtraction) to a network pretrained on addition.

B: x = [onehot(a) (10) | onehot(b) (10) | op (1)]  ->  ReLU hidden (64)  ->  19 logits.
Trained on op=0 -> class a+b. Target skill: op=1 -> class a-b+9 (also 0..18), with op=0 kept intact.
"""
import json
import numpy as np

N, K, D = 10, 19, 21


def inputs(op):
    X = np.zeros((N * N, D)); T = []
    for a in range(N):
        for b in range(N):
            i = a * N + b
            X[i, a] = 1; X[i, N + b] = 1; X[i, 2 * N] = op
            T.append(a + b if op == 0 else a - b + 9)
    return X, np.array(T)


def forward(P, X, hidden=False):
    H = np.maximum(0, X @ P["W0"] + P["b0"])
    L = H @ P["W1"] + P["b1"]
    return (L, H) if hidden else L


def score(P):
    out = {}
    for op, name in [(0, "add"), (1, "sub")]:
        X, T = inputs(op)
        L = forward(P, X)
        ok = L.argmax(1) == T
        s = np.sort(L, 1)
        out[name] = float(ok.mean())
        out[name + "_min_margin"] = float(np.where(ok, s[:, -1] - s[:, -2], L[np.arange(len(T)), T] - L.max(1)).min())
    return out


def edit_stats(P0, P1):
    h0, h1 = P0["W0"].shape[1], P1["W0"].shape[1]
    old = {"W0": P1["W0"][:, :h0], "b0": P1["b0"][:h0], "W1": P1["W1"][:h0], "b1": P1["b1"]}
    changed = sum(int((np.abs(old[k] - P0[k]) > 1e-6).sum()) for k in old)
    return {"hidden_before": h0, "hidden_after": h1, "units_added": h1 - h0, "existing_params_changed": changed}


def load(path):
    if str(path).endswith(".json"):
        d = json.load(open(path))
    else:
        d = dict(np.load(path))
    P = {k: np.asarray(d[k], dtype=float) for k in ("W0", "b0", "W1", "b1")}
    assert P["W0"].shape[0] == D and P["W1"].shape[1] == K, "bad shapes"
    assert P["W0"].shape[1] == P["b0"].shape[0] == P["W1"].shape[0], "hidden sizes disagree"
    return P


def save_json(P, path, decimals=4):
    json.dump({k: np.round(v, decimals).tolist() for k, v in P.items()}, open(path, "w"))
