# Model B: adding subtraction by editing weights in place

All numbers here come from weight algebra. B was never run on an input sequence: no forward pass, no
activations, no accuracy check. Scripts are in `scripts/`. `build_v2.py 5 5 1000` builds `edited.pt`, and
`verify_edit.py` re-checks the saved float32 file.

What the scripts do compute:
- single-(token, position) embedding vectors pushed through individual weight matrices;
- vectors I constructed myself;
- interval bounds that cover all 1000 values of the multi-digit quantity at position 3.

No sequence of tokens is ever composed and run.

## 1. How B adds

Positions: a2 a1 a0 at 0–2, OP at 3, b2 b1 b0 at 4–6, '=' at 7. Answer digit c_i is predicted at
position 7+i: 7→c0, 8→c1, 9→c2, 10→c3.

**Block-0 attention moves the same-place digit pair.** Source: `a1.py`. Scores are q·k/√32 from
LN(tok+pos), which is exact for block 0, averaged over tokens. All four heads behave the same way:

| query (predicts) | high-score keys (score) | everything else |
|---|---|---|
| 7 (c0) | positions 2 and 6 = a0, b0 (3.1–4.4) | ≤ −0.8 |
| 8 (c1) | positions 1 and 5 = a1, b1 (3.0–3.6) | ≤ −0.1 |
| 9 (c2) | positions 0 and 4 = a2, b2 (3.4–4.1) | ≤ −0.1 |
| 10 (c3) | heads 0, 2: positions 0 and 4 (1.5–2.0); head 1: '+' at 3 and position 7 (1.5–1.8) | |

So block 0 hands each answer position the pair (a_i, b_i) it needs.

- The key scores depend on the digit, so different heads weight digits differently (`a2.py`). Head 0
  favours 7–8, head 1 favours 2–3, head 2 favours 5, and head 3 favours 0–3. The four heads together
  therefore give MLP0 a varied, non-linear code of the pair.
- **Symmetry fact.** The answer queries can't see OP. Every token reaches a key through the same score
  function, and the a_i and b_i slots get the same mean score, so block-0 output at the answer positions
  treats a_i and b_i symmetrically.
  - Consequence: no edit to block 0 can make MLP0 at the answer positions compute a_i − b_i.
  - Therefore the information that separates a from b, and the mode, can only reach the answer
    positions through block 1.

**Block 1 reads the previous digit pair (the carry).** Source: `a9_block1.py`. This is a heuristic using
LN1(tok+pos) only, ignoring block-0 output.
- Heads 0 and 3: query 8 → positions 2 and 6 (a0, b0); query 9 → positions 1 and 5 (a1, b1);
  query 10 → position 0 (a2), with position 4 (b2) second.
- Heads 0 and 2 at query 7 put most weight on position 7 itself. Position 7 has no previous digit, so
  there is no carry to read.

So c_i is computed from the current pair (block 0 → MLP0) plus the previous pair (block 1). The carry
from place i−1 is formed where those meet: in block-1 attention followed by MLP1.

**Digits are written by MLP1.** Through final LN and the head, the median per-unit logit effect is 0.22 for
MLP1 units versus 0.11 for MLP0 units (`a6.py`). Block-1 MLP is the last layer, so it maps the summed
features to the digit logits.

## 2. What was changed and why

**Design.** '-' is detected at the '-' token itself. A separate subtraction circuit is built that is
exactly silent in addition mode.

**Targets.** For a ≥ b the answer digits satisfy:
- c0 = (a0 − b0) mod 10
- W1 = a1 − b1 + (a0 − b0 − c0)/10 is an integer in [−10, 9], and c1 = W1 mod 10. W1 uses B's own
  previous output c0, which is the token at position 8.
- W2 = a2 − b2 + (a1 − b1 − c1)/10 = c2 + (0 or 0.1)
- c3 = 0

### Flags

Two extra directions are used as flags:
- `nf`: one of the 11 directions orthogonal to every addition-mode write before MLP0 (tokens, positions,
  every block-0 value output, biases).
- `n2`: a second such direction.

**'-' embedding (row 11 of `tok.weight`).** Set to 1000·(−5 nf + 5 n2). Exactly one token row changed;
`pos` is unchanged.

**Block 0 (q/k/v rows of the '-' token only).** Every change is along the part of the '-' LN1 output that
lies outside the 25-dimensional span of all addition-mode LN1 inputs. The change applied to any
addition-mode input is ≤ 1e-14 in float64 and 5e-7 after float32 rounding.
- The '-' key is a sink. Every query at positions 4–10 puts all its weight on it, with a margin of
  ≥ 40 logits over every other key. Its value writes K = 5 nf + 5 n2. So in '-' mode, positions 4–10
  carry the exact flag and nothing else from block 0.
- The '-' query: block-0 heads 0, 1, 2 and 3 read a2, a1, a0 and a0 respectively, with margin ≥ 40.
  Position 3 now holds the a digits.

### MLP0

- **The 508 ordinary units are switched off in '-' mode.** Each gets an n2 reader with gain
  −(ub_j + 4)/ν_min and bias compensation. In addition mode n2·x = 0 exactly, so these units are
  unchanged there.
- **Four repurposed units (102, 143, 31, 474)** form an *a-code* at position 3:
  - The gate is the (n2 − nf) reader, which is exactly 0 in addition mode and at positions 4–10 in
    '-' mode. With bias −G (G = 8.9e4 > 1.25·|ψ|·√128), the units are provably off everywhere except
    position 3 in '-' mode.
  - At position 3, unit k computes ρ(a)·(a_k − 4.5 + off) + G(ρ − 1). Here ρ ∈ [0.999997, 1] is the
    LN-scale ratio, bounded over all 1000 values of a.
  - The fourth unit computes ρ·off + G(ρ − 1) and is written with the opposite sign, so the common
    term cancels exactly. The code is therefore γ·ρ·Σ_k (a_k − 4.5)·ω_k, with γ = 115.6.
  - The code directions ω_k are the strongest input directions of block-1 head 0's value path, made
    orthogonal to the keys of the other three heads.

  The code is needed because the raw block-0 a-features reach block 1 almost orthogonally to any
  value path. Reading them directly needed |readout| ≈ 1e4, which float32 can't support.

### Out-projections

`nf` and `psi` are projected out of the `out0` and `P1` columns, and `nf` out of their biases. `psi` is a
fixed reference direction with value P0 = 1.036 at every answer position in both modes. After this,
nf·(residual) = 0 exactly in addition mode and = 5 in '-' mode at the answer positions. This removes
0.95% of `out0`'s energy and 1.14% of `P1`'s. It is the only edit that perturbs addition continuously.

### Block-1 attention

All four heads get a rank-1 q/k edit that reads only nf, with bias compensation, so addition is untouched.

| target | head | what it reads | worst-case margin |
|---|---|---|---|
| position 3 (a-code) | 0 | a2, a1, a0 | 36.8 logits |
| position 4 | 2 | b2 | 47.3 logits |
| position 5 | 3 | b1 | 23.3 logits |
| position 6 | 1 | b0 | 25.9 logits |

How the margins are proven, over all inputs:
- Flagged keys have exact single-token residuals.
- Keys at positions 0–2 carry no flag and are bounded by ‖(W_k·w1)ᵀq‖·√128 + q·b.
- Position-3 keys use interval arithmetic over all a.

The value weights of block 1 are unchanged.

### MLP1: 50 repurposed units (tent decoders)

Linear read-outs φ_i (|φ| ≈ 29–37) give φ_i·x = W_i + Q_i exactly from:
- the a-code,
- the exact per-digit b-head outputs,
- the own token.

Error bounds, all included in the margins below:
- 0.11 for c0, 0.06 for c1 and 0.05 for c2, from the position-3 LN scale, the raw block-0 a-features
  and attention leakage;
- plus a worst-case float32 allowance of 0.15.

Units per digit:
- c0: 19 units (17 ReLUs at the integers, one linear term, one constant)
- c1: 20 units
- c2: 10 units (breakpoints at c + 0.05)
- c3: one constant unit

Their out-columns are pinv(head·lnf) applied to exact piecewise-linear interpolation coefficients. At every
admissible W this gives a one-hot logit pattern for the right digit, mod 10 for c0 and c1, scaled by
Γ = 7.8e5 so that it dominates the final residual: everything else is bounded by 831, the scale gives
≥ 300×.

Each unit's pre-activation × σ is:

  s(φ·x − Q − k) + λ_p(r_i·x) + λ_g(nf·x − θ psi·x)

- r_i reads only the position. It is 0 at 7+i and −1 at the other answer positions, which turns the
  unit off there.
- The last term is exactly 0 in '-' mode and −λ_g·F_N in addition mode. λ_g is set from a
  component-by-component bound on |·x| in addition mode, so every new unit is provably off for every
  addition input.

Units are chosen with the smallest removal-cost bound (2.9% of the total). The MLP0 code units cost
0.5% of MLP0's bound.

### Why addition is preserved

These parts are exactly unchanged for every addition input:
- every embedding except '-';
- block-0 attention (up to float32 rounding);
- MLP0's 508 ordinary units;
- block-1 attention;
- the 462 MLP1 units that were kept.

All new or repurposed units are provably silent in addition mode.

What does change for addition:
- (a) the original contribution of the 4 MLP0 units and 50 MLP1 units is removed;
- (b) about 1% of `out0`/`P1` energy along nf and psi is removed.

**Reuse.** The subtraction path reuses B's block-0 digit-moving heads, to collect a at position 3; B's
block-1 heads, to move a and b to the answer positions; and the unembedding. B's own previous output digit
supplies the borrow information for c1 and c2, just as B's carry path reads the previous place. The
digit-sum MLP0 path can't be reused for a − b because of the symmetry fact in §1.

## 3. Predicted accuracy

- **Subtraction (a ≥ b): 100%.** The worst-case final logit gap between the correct digit and any other
  token is ≥ 5.5 logits for c0, 6.3 for c1, 5.6 for c2 and 9.2 for c3. This includes decode errors,
  the float32 allowance, the residual that isn't ours, and the bias of the final LN.
  - The bounds assume float32 errors stay within the worst-case estimate in `verify_edit.py`.
  - The bounds were never checked by running the model.
  - If something is off, the most likely failure mode is a systematic one I failed to model, not a
    margin issue.
- **Addition: about 98–100%, most likely ≥ 99.5%.** The edit is provably silent on addition except for
  (a) and (b) above. I can't measure their effect without running B, which the rules forbid.
  - The removed units have the smallest removal-cost bounds in their layers.
  - The projections remove about 1% of two output matrices' energy, along directions chosen to carry
    as little of it as possible.
  - Exact 100% is plausible but not guaranteed.
