# Teaching B to subtract by editing it

## 0. How I read B without its weights (165 of 300 probes)

- **W0, b0 (first layer).** I probed with a large random input `x0 = 10·v` and with `−10·v`, then nudged each of the 21 coordinates by +0.5 (44 probes). Within its active region a ReLU unit is affine, so `Δh/Δx_i` gives `W0[i,j]` and `h(x0) − x0·W0[:,j]` gives `b0[j]`. Each unit is active at one of `±x0`, so this covered 63 units. Unit 45 was inactive at both, so I read it the same way from the addition pair (5,6), where it is active (21 more probes).
  *Check:* the recovered W0/b0 reproduce all 64 hidden activations on all 100 addition inputs to within 0.0074 (the outputs are rounded to 4 decimals).
- **W1, b1 (second layer).** The logits are exactly linear in `[h, 1]`. The 165 probes give rank 65, so the existing readout is determined uniquely. Solving that linear system leaves a residual of 2.8e-4, which is rounding level. This only *reads* B's existing weights. Nothing in the edit was fitted to subtraction examples.
- **Addition (100 probes).** I probed all 100 addition pairs. B gets 100/100, with a minimum logit margin of 5.76 at (0,0).

## 1. Understanding of B

1. **The op input does nothing today.** Row 20 of W0 (the `op` input) is exactly 0 for all 64 units: the measured gradient was 0.0000 at three different bases. So B currently ignores `op`, and with `op=1` it predicts `a+b` for every pair.
2. **Each unit adds a digit-a code and a digit-b code.** The pre-activation of unit j on a one-hot input is `A_j[a] + B_j[b] + b0_j`, with `A_j = W0[0:10,j]` and `B_j = W0[10:20,j]`. The largest pre-activation over all 100 inputs is 2.16.
3. **About 15 units form a "number line" for the sum.** Units 6, 10, 16, 17, 19, 22, 30, 32, 35, 36, 39, 41, 42, 56 and 62 have pre-activations that depend almost only on `a+b`: they deviate from a pure function of a+b by ≤ ~0.3 of their range. Their a-code and b-code have correlation ≥ 0.9, and both rise or fall roughly linearly in the digit. Checkable claims:
   - **Unit 35 fires iff a+b ≤ 14.** **Unit 62 fires iff a+b ≤ 12.** Both are exact over all 100 pairs.
   - Units 17, 19, 22, 30, 39, 41, 42 and 56 are "small-sum" ramps. Their pre-activation is about +1.1 to +1.7 at a+b=0 and falls below 0 at large sums. Each fires only for sums in 0..11 to 0..16, and their W1 rows favour classes 1–5.
   - Units 6, 10, 16, 32 and 36 are "large-sum" ramps. They are negative at a+b=0, about +1.6 to +2.2 at a+b=18, and active only for sums ≥ 2..8. Their W1 rows favour classes 14–18.
4. **The rest of the units are not sum features on their own.** The remaining ~49 units mix a and b non-symmetrically; some have negative a/b correlation, e.g. units 0, 12 and 21. Through W1 they act together as the finer classifier that separates neighbouring sums.
5. **Summary.** B is a function `F(onehot a, onehot b) → class a+b`, built from additive digit codes `A_j[a] + B_j[b]`.

## 2. The edit

**Idea:** `a − b + 9 = a + (9 − b)`. B already knows how to add. So when `op=1`, I run a copy of B's own circuit in which the b input is mirrored (digit b is wired to the weights B uses for digit 9−b).

**I added 64 units. For each existing unit j there is a copy j′:**
- `w_in[j′][0:10] = W0[0:10, j]`: same a-wiring.
- `w_in[j′][10+b] = W0[10+(9−b), j]`: b-wiring mirrored.
- `w_in[j′][20] = +50`, `b[j′] = b0[j] − 50`: an op gate.
- `w_out[j′] = 4 · W1[j]`: B's own readout, scaled by k=4.

**I changed no existing weights or biases** (the `delta` section is empty).

**Why addition is preserved.** With `op=0`, each new unit has pre-activation `A_j[a] + B_j[9−b] + b0_j − 50 ≤ 2.16 − 50 < 0`. So every new unit outputs exactly 0, and the network is bit-for-bit the original B.

**Why it subtracts.** With `op=1`, the gate cancels and copy j′ outputs exactly `h_j(a, 9−b)`, which is B's unit j on the addition input (a, 9−b). The logits become

`logits = F_B(a, b) + 4 · (F_B(a, 9−b) − b1)`

Here `F_B(a, b)` is the old units, which still add because their op weight is 0. The second term is 4× B's addition answer for `a + (9−b) = a − b + 9`. B's own margin of ≥ 5.76 is multiplied by 4, and that swamps the competing "a+b" vote from the untouched old units. Silencing the old units at op=1 instead (64 edits of −M to the op row) would have worked with k=1. I chose the scaled readout so that the existing weights are not touched at all.

## 3. Predicted accuracy

These are computed from my exact reconstruction of B, with the old-unit part taken directly from the measured addition logits:

| task | accuracy | smallest margin |
|---|---|---|
| add (op=0) | **100/100** | **5.76** at (a,b) = (0,0) (unchanged from B) |
| sub (op=1) | **100/100** | **15.16** at (a,b) = (7,9) |

Margins for other values of k: k=2 gives 1.9, k=3 gives 8.5, k=4 gives 15.2 (chosen), k=6 gives 28.4. Reconstruction errors (≤ 1e-3 per weight) are negligible next to these margins.
