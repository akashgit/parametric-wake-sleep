# Teaching B to subtract by editing it in place

Deliverable: `edited.pt`. Load it with `model.load("edited.pt")`; the architecture is unchanged (d = 128, 4 heads, 512 MLP units per block, 2 blocks).
Rebuild it with `python3 build2.py`, which runs `build0.stage0`, then `build1.stage1`, then `build2.stage2` starting from `B.pt`.
Checks:
- `python3 verify.py`: official `model.accuracy` plus an exhaustive test over all pairs.
- `python3 report_checks.py`: the numbers in Part 1.

No gradients, optimizers, or fitting to input→output examples were used. Every new weight is one of three things:
- a closed-form functional built from activation statistics: class means plus pooled within-class covariance (the `Designer` in build1.py), or eigenvectors of activation covariances;
- a constant derived from the existing weights, such as logit directions or per-position means of a head's output;
- a hand-set constant whose value is argued from a printed activation statistic. All of these are documented below and in the code comments.

During development, accuracy was evaluated only to verify results and to find *which component* was broken: for example, exhaustive add errors broken down per digit and per stage. Constants were never scanned against accuracy.

---

## Part 1: How B adds

Notation: the sequence is `a2 a1 a0 + b2 b1 b0 = c0 c1 c2 c3`, at positions 0..11. Digit i of a sits at position 2−i, digit i of b at 6−i. Answer digit c_i is *predicted* at position 7+i (logits at position 7+i give token 8+i). Write s_i = a_i + b_i and k_i = carry into digit i. All numbers below come from `report_checks.py` on random `+` problems.

**1. Layer 0 moves the two operand digits, one pair per answer position, using all 4 heads.** At answer position 7+i, every layer-0 head puts about 50/50 attention on a_i and b_i:

| | pos 7 (a0, b0) | pos 8 (a1, b1) | pos 9 (a2, b2) |
|---|---|---|---|
| L0H0 | .49 / .48 | .48 / .46 | .48 / .48 |
| L0H1 | .47 / .51 | .48 / .47 | .47 / .49 |
| L0H2 | .48 / .47 | .46 / .45 | .47 / .47 |
| L0H3 | .49 / .49 | .47 / .48 | .49 / .48 |

Position 10 (c3) attends diffusely.
- The weight on a is σ(κ_h(a_i) − κ_h(b_i)), a digit-dependent "soft compare". So the layer-0 output is a *non-additive* function of (a_i, b_i).
- It is almost exactly symmetric in a ↔ b: RMS symmetric part 4.16, antisymmetric part 0.20. **B does not know which operand is which.** That is fine for addition and is the main obstacle for subtraction.
- All four heads are essential. Mean-ablating any one drops exact-match accuracy to 0.007, 0.28, 0.08, and 0.007 respectively; digits c0..c2 suffer, c3 does not.

**2. Layer 0 (attention + MLP0) produces s_i mod 10 at the answer position, but not the carry.** At the layer-1 input x1, held-out LDA decoding at position 8 (position 9) gives:
- s_i mod 10: **1.000** (1.000);
- carry-in k_i: only 0.77 (0.76);
- output digit (s_i + k_i) mod 10: only 0.74 (0.72).

**3. Layer-1 attention computes the carry: L1H0 mainly, L1H3 as a helper.** At position 7+i:
- L1H0 attends to a_{i−1} and b_{i−1} (.20/.19 at pos 8, .24/.25 at pos 9) and to itself (.31).
- L1H3 attends to the operator position 3 (.43 / .36) and to a_{i−1}, b_{i−1} (≈.17 each).

After layer-1 attention (xb), carry-in decodes at **1.000** and the output digit at **0.999** (it was 0.77 and 0.74 at x1).

Mean-ablation per-digit accuracy (c0, c1, c2, c3):

| Head ablated | c0 | c1 | c2 | c3 | Exact match |
|---|---|---|---|---|---|
| L1H0 | .95 | .58 | .61 | 1.0 | .35 |
| L1H3 | 1.0 | .94 | .96 | 1.0 | .90 |
| L1H2 | .83 | .82 | .80 | 1.0 | .53 |
| L1H1 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

- L1H0 and L1H3 hurt exactly the digits that receive a carry (c1, c2) and leave c0 nearly intact.
- L1H2 attends mostly to itself (≈.5) and refines the digit at every position.
- **L1H1 is unused** for addition.

**4. MLP1 writes the digit.** Direct logit attribution (correct-digit logit minus the mean digit logit, through the final LN) at positions 7..10:

| Component | pos 7 | pos 8 | pos 9 | pos 10 |
|---|---|---|---|---|
| MLP1 | 7.1 | 7.7 | 7.3 | 7.2 |
| L0 attention | 2.0 | 1.4 | 1.6 | 0.4 |
| MLP0 | 1.7 | 1.3 | 1.6 | 1.3 |
| L1 attention | 0.7 | 0.7 | 0.8 | 1.5 |

MLP1 turns the linearly present (s_i mod 10, k_i) into the digit logit. It has large slack: mean-ablating 210 of its 512 units (by importance, per-position means) leaves the original B at **0 errors over all 10⁶ additions**. Layer 0 tolerates ablating its 40 least important units.

---

## Part 2: What I changed and why it yields subtraction

**Target algebra.** For a ≥ b:
- digit_i = (a_i − b_i − r_i) mod 10, with borrow r_i = [a mod 10^i < b mod 10^i];
- equivalently, r_i = [a_{i−1} < b_{i−1}], or [a_{i−1} = b_{i−1}] and digit_{i−1} = 9;
- c3 = 0 always.

**Why B's circuits can't be reused as they are.** Layer 0 is a↔b-symmetric and its answer-position queries never look at the operator. Answer positions therefore receive the same symmetric (a_i, b_i) summary under `-` as under `+`, and cannot tell a_i − b_i from b_i − a_i. The edit adds the missing pieces: which operand is b, what b_i is, and the borrow. Everything else is reused:
- B's layer-0 digit movement and its symmetric representation, from which a_i is read once b_i is known;
- B's existing heads L1H3 and L1H1, repurposed;
- B's unembedding (digit logit directions).

### Stage 0 (layer 0, build0.py)
1. **'−' embedding.** Token 11 was never trained. Its row is set so that LN(e₋ + p₃) points along z, a closed-form (pseudo-inverse, from the weights only, s12.py) direction that raises layer-0 query·key scores toward position 3. Under `-`, layer-0 heads at the b positions 4..6 now put 11–25% of their attention on position 3. This makes the b positions linearly separable as "b position under `-`". Nothing changes under `+`: the `+` token is untouched.
2. **Free 40 low-importance MLP0 units.** They are mean-ablated: the mean over operand positions goes into `out.bias`, and the exact per-position remainder at answer positions 7..10 is written by item 4. With this, stage 0 plus freeing 210 MLP1 units is exact on all 10⁶ additions.
3. **14 feature pairs (28 units).** Each is a clipped pair relu(x/t) − relu(x/t − 1), so it outputs exactly 0 or 1 (scaled by K = 30) along one of 14 new residual directions ψ. The ψ directions are the lowest-second-moment directions of B's layer-1 input under `+`.
   - F: `-` ∧ b position.
   - P_j: `-` ∧ position j, for j = 4, 5, 6.
   - D_d: `-` ∧ b position ∧ token = d, for d = 0..9.

   Detectors are affine-calibrated LDA directions. On 20k samples each pair is exactly 1 on its target and 0 elsewhere, including on all of `+`.
4. **4 position pairs (8 units)** write, at answer position p ∈ 7..10, the per-position part of L1H1's original output (its pooled mean goes into `proj.bias` in stage 1) plus the per-position remainder of item 2. This puts L1H1's mean back at the place where B originally had it: *before* MLP1. Writing it after MLP1 measurably did not work.

### Stage 1 (layer-1 attention, build1.py)
**(a) L1H3 → "fetch b_i" (HS).**
- **Key.** For j = 4, 5, 6 the key gains κ·e_j·P̂_j. Here e_j is one of HS's three lowest-variance key directions under `+`, and the original key components along them are replaced by their mean. P̂_j is a Designer functional on the LN1 output that is 1 on (`-`, position j) and 0 on all 21 other (op, position) classes.
- **Query.** At answer position p the query gains Mq·e_{T(p)}·p̂_p, with T = {7→6, 8→5, 9→4, 10→4}.
- **Steering strength.** Mq·κ/√32 = 9.5²/√32 = 16 nats = worst original competitor gap (4.46) + ln 11 + ln 10⁴.
- **Result.** Under `-`, HS's attention on b_i is ≥ 0.9999 at every answer position (minimum over samples prints as 1.0). Under `+` its attention moves by only ≈1–2% (L1 distance).
- **Value.** It copies the clean one-hot D_d (and F) through 11 low-variance value directions. It also writes an op coordinate G: G is −2·gdir under `-` and compensated to ≈0 under `+`.

**(b) L1H1 (unused) → borrow comparator.** Its original output is mean-ablated: the pooled mean goes into `proj.bias`, the per-position part into stage 0 item 4. Its q, k, v are rewritten from Designer functionals.
- **Keys** carry per-digit position codes (exact 1/0 on a_{r}, b_{r}), digit values (= d at the a position, exactly 0 at the paired b position, and vice versa), a "b marker", and an "is position 7" code.
- **Query** at position 8+r selects the pair (a_r, b_r) with a large weight (650) and adds β·(digit value) with β = 40. The softmax then picks b_r iff b_r > a_r.
- **Ties** a_r = b_r are broken by τ·(2·[own token = 9] − 1) on the b marker, with τ = 20. Own token = 9 means the previous answer digit was 9, which signals a borrow chain.
- **Position 7** is pulled onto itself, so it never borrows.
- **Value** = b marker, written along a quiet residual direction ω.

So the head's output is exactly the borrow r_i. Measured |attention on b − r_i| ≤ 0.0002 at every position on 20k held-out subtractions.

### Stage 2 (layer-1 MLP, build2.py)
1. **Free 210 MLP1 units.** Importance is the worst case over input classes (position, a_i, b_i, carry-in) of each unit's class-mean deviation plus within-class RMS, projected onto the digit logits. Mean-ablate them, and write the per-position remainder with 4 saturating position pairs (8 units). These pairs output exactly 1·Δ_p regardless of the LayerNorm scale.
2. **Reference constant.** Add c·u (c = 2) along the quietest residual direction. Old MLP1 rows and the unembedding are made blind to u. This gives the homogeneous detectors a bias that does not depend on LayerNorm.
3. **Detectors on the centred residual** (Designer, homogeneous):
   - F (`-`): ±0.02;
   - P10;
   - B_β (b_i = β, read from HS's one-hot): ±0.017;
   - R (borrow, read from ω): ±0.015;
   - G_add (`+` indicator, exactly 0 on `-`): ±0.03;
   - Q[α, β] = "a_i = α" *within* the slice b_i = β, read from B's own symmetric layer-0 representation. Because b_i is known, the symmetric code identifies a_i. The within-slice gap is ≥ 0.18. This matches a circular digit code: 1 − cos 36° ≈ 0.19.
4. **200 lookup units (α, β, r).** Pre-activation:
   `Q[α,β] + 8(B_β − F) + 6(R_r − F) − 6·G_add − 4·P10`, with R₁ = R and R₀ = F − R.
   The unit writes A·U[(α − β − r) mod 10], where U[t] is B's own unembedding direction for digit t and A = 150.
   - **Gate constants from the printed statistics.** The non-gating part reaches at most 3.9 on `+` and 2.8 at `-` position 10. So 6·min G_add (0.93) > 3.9 and 4·min P10 (0.99) > 2.8.
   - **Targets.** On targets the non-gating part is ≥ 0.53, larger than the 0.27 worst gate error, so every target unit fires.
   - **Wrong-α units** in the same slice may fire too, but always weaker. The final argmax picks the right digit, and A·0.18 ≈ 27 dominates B's own logits (residual norm ≈ 10).
   - **Other slices and `+`.** All units are silent under `+` and in wrong (β, r) slices.
5. **1 unit.** Under `-` at position 10 it writes digit 0 (c3 = 0 since a ≥ b).

**Why addition is preserved.** Every new feature is either exactly 0 under `+` (stage-0 pairs, HS's new value terms, the lookup and c3 units), or it puts back B's own mean activity (mean-ablations with exact per-position remainders). The remaining `+`-time perturbations, measured:
- HS attention moves by ≈1–2%;
- L1H1's within-position variation is replaced by its mean. On the original B, that ablation *alone* causes 11 errors in 10⁶;
- the u-constant plus blinding.

Stage by stage (exhaustive over 10⁶ additions):

| Model | Add errors |
|---|---|
| B | 0 |
| stage 0 without its L1H1 compensation (that compensation only makes sense together with stage 1) | 0 |
| stage 1 | 12 |
| final | **1** (885 + 885: c0 margin 0.42 instead of 5.48) |

### Parameters touched
- 1 embedding row (the unused '−').
- 40 MLP0 units (36 used).
- The q/k/v rows of heads L1H1 and L1H3, plus `proj` columns of L1H1.
- 210 MLP1 units (209 used).
- Biases.
- A rank-1 projection on all MLP1 input rows and on `head.weight` (blinding to u).

The architecture is unchanged.

---

## Part 3: Predicted and measured accuracy

**Prediction:** addition ≈ 100% (≥ 99.99%) and subtraction (a ≥ b) ≈ 100% on held-out random pairs. Neither should be exactly guaranteed: addition has a known failure at 885 + 885, and subtraction's within-slice margin is small (0.18) but positive on every pair.

**Measured** (`python3 verify.py`):

| Test | Add | Sub |
|---|---|---|
| `model.accuracy`, n = 20000, seed 1 | 1.0 | 1.0 |
| `model.accuracy`, n = 20000, seed 2024 | 1.0 | 1.0 |
| `model.accuracy`, n = 20000, seed 99991 | 1.0 | 1.0 |
| Exhaustive, all pairs | 999,999 / 1,000,000 (only 885 + 885 → predicts c0 = 1) | 500,500 / 500,500 (every a ≥ b) |

Expected held-out exact match: **add ≈ 99.9999%, sub = 100%.**
