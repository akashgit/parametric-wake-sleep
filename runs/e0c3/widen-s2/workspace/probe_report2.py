"""Causal checks of B's carry mechanism (original B.pt)."""
import torch, numpy as np, model
m = model.load('B.pt')
rng = np.random.default_rng(1)
N = 6000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, model.PLUS)
ad = np.stack([(a // 10 ** k) % 10 for k in range(3)], 1); bd = np.stack([(b // 10 ** k) % 10 for k in range(3)], 1)
cin = np.zeros((N, 4), int)
for k in range(1, 4): cin[:, k] = ((a % 10 ** k) + (b % 10 ** k)) >= 10 ** k


def forward_blocked(x, blocks):
    """blocks: dict layer -> list of (qpos, kpos) attention entries to remove (all heads)."""
    h = m.tok(x) + m.pos(torch.arange(x.shape[1]))
    for li, blk in enumerate(m.blocks):
        B_, L, D_ = h.shape
        q, k, v = blk.qkv(blk.ln1(h)).split(D_, 2)
        q, k, v = (t.view(B_, L, blk.h, D_ // blk.h).transpose(1, 2) for t in (q, k, v))
        att = (q @ k.transpose(-1, -2)) / (D_ // blk.h) ** 0.5
        att = att.masked_fill(torch.triu(torch.ones(L, L, dtype=torch.bool), 1), float('-inf'))
        for qp, kp in blocks.get(li, []):
            if qp < L: att[:, :, qp, kp] = float('-inf')
        h = h + blk.proj((att.softmax(-1) @ v).transpose(1, 2).reshape(B_, L, D_))
        h = h + blk.out(torch.relu(blk.fc(blk.ln2(h))))
    return m.head(m.lnf(h))


@torch.no_grad()
def tf_pred(x, blocks):
    """teacher-forced predictions of c0..c3"""
    return forward_blocked(x[:, :11], blocks)[:, 7:11].argmax(-1)


def report(name, blocks):
    p = tf_pred(s, blocks)
    msg = name + ': '
    for k in range(4):
        ok = (p[:, k] == s[:, 8 + k]).numpy()
        msg += f'c{k} acc {ok.mean():.3f} (carry-in=1: {ok[cin[:, k] == 1].mean() if k else float("nan"):.3f}) | '
    print(msg)


report('baseline', {})
report('L0: block answer pos 7+k -> a_k,b_k', {0: [(7, 2), (7, 6), (8, 1), (8, 5), (9, 0), (9, 4)]})
report('L1: block pos 7+k -> previous answer pos', {1: [(8, 7), (9, 8), (10, 9)]})
report('L1: block pos 7+k -> a_{k-1},b_{k-1}', {1: [(8, 2), (8, 6), (9, 1), (9, 5), (10, 0), (10, 4)]})
# own-token test: feed a wrong previous digit and see whether the carry follows [s_{k-1} - c_fed >= 5]
with torch.no_grad():
    for k in (1, 2, 3):
        x = s.clone()
        shift = torch.tensor(rng.integers(1, 10, N))
        x[:, 7 + k] = (x[:, 7 + k] + shift) % 10           # corrupt c_{k-1} (sits at position 7+k)
        p = forward_blocked(x[:, :11], {})[:, 7 + k].argmax(-1).numpy()
        sk = ad[:, k] + bd[:, k] if k < 3 else np.zeros(N, int)
        s_prev = ad[:, k - 1] + bd[:, k - 1]
        c_fed = x[:, 7 + k].numpy()
        carry_formula = (s_prev - c_fed >= 5).astype(int)
        pred_formula = (sk + carry_formula) % 10
        pred_true = (sk + cin[:, k]) % 10
        diff = pred_formula != pred_true
        print(f'corrupt c{k-1}: model follows [a+b - c_fed >= 5] rule on {(p == pred_formula).mean():.3f} of cases; '
              f'on the {diff.sum()} cases where rule and true carry disagree: follows rule {(p == pred_formula)[diff].mean():.3f}, true carry {(p == pred_true)[diff].mean():.3f}')
