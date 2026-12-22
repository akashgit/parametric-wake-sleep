# Editing B to also subtract

Files: `edited.json` (the edited network, still 64 hidden units), `edit.py` (builds it from `B.npz` in closed form), `check.py` (checks accuracy and margins only), `an.py` / `claims.py` (inspection scripts).

No parameter was fitted to input→output examples. Every number in the edit comes from a formula that uses only B's own weights (`W0`, `b0`, `b1`) and the task definition.

## 1. My understanding of B

Notation: `pre_j(a,b) = W0[a,j] + W0[10+b,j] + b0[j]`. Because the input is one-hot, every unit's pre-activation is a **sum of a function of a and a function of b**. Every claim below can be checked from `B.npz`.

- **`op` is unused.** Row 20 of `W0` is exactly 0, so B's output does not depend on `op`. With op=1 it just adds.
- **No dead units.** Every unit fires on between 32% and 94% of the 100 pairs. Unmodified B gets all 100 sums right with a smallest logit margin of **5.656**.
- **Number-line (magnitude) units.** For units 0, 19, 20, 26, 42 and 51, both the a-weights and the b-weights fall smoothly from about +0.6 at digit 0 to about −0.5 at digit 9. Their pre-activation has correlation ≤ −0.96 with a+b. Their `W1` rows push up small sums (classes 1–5) and push down classes 11–14. Units 36, 43 and 46 are the mirror image: weights rise with the digit, pre-activation has correlation ≥ +0.94 with a+b, and they push up classes 16–18. Example: unit 43's a-weights are −0.70, −0.68, −0.41, −0.27, −0.05, 0.08, 0.35, 0.55, 0.68, 0.69.
- **Periodic (Fourier-like) units.** Many units have a-weights and b-weights that repeat with a short period and the same phase. That makes the unit sensitive to `(a+b) mod m`:
  - Unit 31: weight ≈ +0.92 for even digits and −0.92 for odd digits, for both a and b; bias 0.03. Pre-activation ≈ +1.8 when both digits are even (fires), ≈ −1.9 when both are odd (off), and ≈ 0 when the parities differ.
  - Unit 58: a-weight is +0.81 for even a and −0.82 for odd a; b-weight is −0.84 for even b and +0.79 for odd b. It fires strongly (≈ 1.6) iff a is even and b is odd.
  - Unit 9: period 3, with weights about +0.85 / −0.1 / −0.9 for digit mod 3 = 0 / 1 / 2, in both a and b.
  - Unit 15: period 4 (+0.6, −0.6, −0.9, +0.9), the same in a and b.
  - Units 29 and 30: period 3, with the b-pattern phase-shifted relative to the a-pattern.

  Across all digit weights, the variance is spread evenly over digit frequencies 1–5 (0.22, 0.19, 0.21, 0.16, 0.22). So B is a distributed code that mixes coarse magnitude units with modular-residue units. Taken together, these pin down a+b.
- **Redundancy.** Removing any single unit never breaks addition. The units that matter least are the number-line units: without unit 20 the margin is still 5.58, without unit 51 it is 5.56. Without both it is **4.92**, still with 100% accuracy. Units 31, 1, 29 and 63 matter most (single-unit-ablation margin 1.7–2.6).

### Why plain reuse can't turn on subtraction

Each unit sees `f_j(a) + g_j(b) + op·w_j`. Subtraction would need the unit to behave as if it saw `9−b`, meaning `g_j(9−b)` in place of `g_j(b)`. Setting `op` can only add a constant to each unit, never permute the b-weights. So B's existing addition features cannot be re-pointed at `a + (9−b)` within one hidden layer. A small amount of dedicated capacity is unavoidable. I took that capacity from B's most redundant units, the number-line units 20 and 51, and turned them into an exact number line for `a−b`. That keeps the idea B already uses (a linear magnitude code read out over the classes), applied to a difference instead of a sum.

## 2. The edit

All 64 units are kept and none are added. Units 20 and 51 are repurposed. The only change to the other 62 units is their `op` weight, which was 0. `b1` is unchanged, and so is every `W1` row except rows 20 and 51.

1. **Switch the addition path off when op=1.** For each of the 62 other units j, set `W0[20,j] = −(max_a W0[a,j] + max_b W0[10+b,j] + b0[j]) − 0.25`. The term in brackets is the unit's largest possible pre-activation, worked out analytically. So with op=1 the unit's pre-activation is ≤ −0.25 for every (a,b) and it outputs exactly 0. With op=0 nothing about these units changes. The values range from −0.995 to −2.371 (norm 14.1).

2. **Difference pair** (t = 1.3929; the value comes from step 4):
   - Unit 20: `W0[a] = t·a`, `W0[10+b] = −t·b`, op weight `19t`, bias `−10t`. Its pre-activation is `t·(a−b+9) − 19t·(1−op)`.
   - Unit 51: the mirror image, with pre-activation `t·(b−a+9) − 19t·(1−op)`.
   - With op=0, both pre-activations are ≤ `18t − 19t = −t < 0`, so both units output 0.
   - With op=1, both pre-activations are ≥ 0, so `h20 = t(9+d')` and `h51 = t(9−d')`, where `d' = a−b ∈ [−9, 9]`.
   - Consequently `h20 − h51 = 2t·d'` and `h20 + h51 = 18t` (a constant).

3. **Readout.** With c' = c − 9:
   - `W1[20,c] = (s/t)(c'/2 − c'²/36)`
   - `W1[51,c] = (s/t)(−c'/2 − c'²/36)`

   With op=1 these two rows add up to `s·(c'·d' − c'²/2) = s·d'²/2 − (s/2)(c' − d')²`. That is a parabola over the classes with its peak exactly at `c' = d'`, i.e. at `c = a − b + 9`. The two units together give the linear term (their difference) and the quadratic term (their constant sum).

4. **Scale.** The only other contribution to the op=1 logits is `b1`, because everything else is off. So the margin is `(s/2)(c−d)² + b1_d − b1_c ≥ s/2 − max_c |b1_c − b1_{c±1}|`. The largest gap between neighbouring entries of `b1` is 0.4164. I set `s = 2·(0.4164 + 2) = 4.833`, which guarantees a margin of 2.0. `t` only trades size between the `W0` column and the `W1` row. I set it in closed form, `t = sqrt(‖readout‖ / ‖input column‖)`, so that the total change is as small as possible.

**Why addition is preserved:** with op=0, the 62 other units have exactly their original pre-activations. Units 20 and 51 output 0. So the op=0 logits equal B's logits with units 20 and 51 removed, which section 1 shows are all correct with margin 4.92.

**Why subtraction is correct:** with op=1, the logits are exactly `b1 + s(c'd' − c'²/2)`. Their argmax is `a − b + 9`, by the bound in step 4.

**Size of the change:**
- `‖ΔW0‖ = 61.7`, `‖Δb0‖ = 20.3`, `‖ΔW1‖ = 63.2`.
- Almost all of this is the two repurposed units. Their old weights were all smaller than 1.4 in magnitude; the new weights reach about 26 in `W0` and about 23 in `W1`.
- Everything outside units 20 and 51 changes by only 62 `op` weights (norm 14.1).
- Entries changed: 104 in `W0`, 2 in `b0`, 38 in `W1`.

My first attempt, a readout of `s·c·d − s·c²/2` using a constant op-unit, gave `‖ΔW1‖ ≈ 1600`. The symmetric pair cut that by a factor of 25.

## 3. Predicted accuracy and margins

| task | predicted accuracy | predicted smallest margin | where it comes from |
|---|---|---|---|
| add (op=0) | 100/100 | **4.92** | B with units 20 and 51 removed |
| sub (op=1) | 100/100 | **2.00** | `s/2 − max neighbour gap in b1`, by construction |

`check.py` confirms these numbers exactly: add 100%, smallest margin 4.923; subtract 100%, smallest margin 2.000.
