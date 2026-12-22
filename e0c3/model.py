"""Tiny transformer B for E0c v3.  Sequence: a2 a1 a0 OP b2 b1 b0 = c0 c1 c2 c3  (answer digits reversed, LSB first).
Vocab: '0'-'9' -> 0-9, '+' -> 10, '-' -> 11, '=' -> 12.  Pre-LN, causal, learned positions, ReLU MLP."""
import torch, torch.nn as nn, torch.nn.functional as F

V, T = 13, 12
PLUS, MINUS, EQ = 10, 11, 12


class Block(nn.Module):
    def __init__(s, d, h, m):
        super().__init__(); s.h = h
        s.ln1, s.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        s.qkv, s.proj = nn.Linear(d, 3 * d), nn.Linear(d, d)
        s.fc, s.out = nn.Linear(d, m), nn.Linear(m, d)

    def attn(s, x, return_pattern=False):
        B, L, D = x.shape
        q, k, v = s.qkv(s.ln1(x)).split(D, 2)
        q, k, v = (t.view(B, L, s.h, D // s.h).transpose(1, 2) for t in (q, k, v))
        att = (q @ k.transpose(-1, -2)) / (D // s.h) ** 0.5
        att = att.masked_fill(torch.triu(torch.ones(L, L, dtype=torch.bool, device=x.device), 1), float("-inf")).softmax(-1)
        y = (att @ v).transpose(1, 2).reshape(B, L, D)
        return (s.proj(y), att) if return_pattern else s.proj(y)

    def forward(s, x, cache=None):
        a, att = s.attn(x, True); x = x + a
        hmid = F.relu(s.fc(s.ln2(x))); x = x + s.out(hmid)
        if cache is not None: cache.append({"attn": att, "mlp_hidden": hmid, "resid": x})
        return x


class GPT(nn.Module):
    def __init__(s, d=128, h=4, m=512, n=2):
        super().__init__()
        ms = m if isinstance(m, (list, tuple)) else [m] * n
        s.tok, s.pos = nn.Embedding(V, d), nn.Embedding(T, d)
        s.blocks = nn.ModuleList([Block(d, h, ms[i]) for i in range(n)])
        s.lnf, s.head = nn.LayerNorm(d), nn.Linear(d, V, bias=False)

    def forward(s, idx, cache=None):
        x = s.tok(idx) + s.pos(torch.arange(idx.shape[1], device=idx.device))
        if cache is not None: cache.append({"resid": x})
        for b in s.blocks: x = b(x, cache)
        return s.head(s.lnf(x))


def make(a, b, op):
    """Build full sequences (list of ints) for arrays of operands."""
    import numpy as np
    a, b = np.asarray(a), np.asarray(b)
    c = a + b if op == PLUS else a - b
    rows = []
    for x, y, z in zip(a, b, c):
        ad, bd = [int(ch) for ch in f"{x:03d}"], [int(ch) for ch in f"{y:03d}"]
        cd = [int(ch) for ch in f"{z:04d}"][::-1]
        rows.append(ad + [op] + bd + [EQ] + cd)
    return torch.tensor(rows)


@torch.no_grad()
def answer(model, seqs):
    """Greedy-decode the 4 answer digits given the first 8 tokens. Returns predicted digit tensor (N, 4)."""
    x = seqs[:, :8].clone()
    for _ in range(4):
        nxt = model(x)[:, -1].argmax(-1, keepdim=True); x = torch.cat([x, nxt], 1)
    return x[:, 8:]


def accuracy(model, op, n=2000, seed=123, device="cpu"):
    import numpy as np
    rng = np.random.default_rng(seed)
    a = rng.integers(0, 1000, n); b = rng.integers(0, 1000, n)
    if op == MINUS: a, b = np.maximum(a, b), np.minimum(a, b)
    s = make(a, b, op).to(device)
    return float((answer(model, s) == s[:, 8:]).all(1).float().mean())


def load(path, arch=None):
    """Load a (possibly MLP-widened) model. arch: dict like {"m": [512, 640]} or path to arch.json."""
    import json, os
    if isinstance(arch, str): arch = json.load(open(arch)) if os.path.exists(arch) else None
    sd = torch.load(path, map_location="cpu")
    m = [sd[f"blocks.{i}.fc.weight"].shape[0] for i in range(2)]
    model = GPT(m=m); model.load_state_dict(sd); return model.eval()
