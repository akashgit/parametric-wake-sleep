# Teaching B to subtract by editing it

## 1. Understanding of B

**The op input is dead weight.** Row 20 of `W0` (the `op` row) is exactly 0 for all 64 units, because op was always 0 in training and so never received a gradient. As shipped, B ignores op completely. With op = 1 it would just add.

**Weight scale.** Every entry of the a-rows and b-rows of `W0` satisfies |w| ≲ 1.03. The largest positive a-weight is about 0.982 (unit 25, a = 5) and the largest positive b-weight is about 0.991 (unit 25, b = 1). `max b0` = 0.7788 (unit 36). So every hidden pre-activation is strictly below 0.982 + 0.991 + 0.779 ≈ **2.75**. This bound is loose because it combines maxima from different units.

**B represents a and b in nearly the same way, so the hidden layer is (approximately) a function of a+b.** For most units, the a-row and the b-row of W0 are close copies of each other. Two kinds of features stand out:

* **Parity units.** Their weights alternate in sign with the digit's parity:
  * **Unit 0:** odd a → +0.52, even a → −0.62. Even b → +0.58, odd b → −0.56. Bias 0.04. Pre-activation ≈ 1.14 iff (a odd, b even); otherwise it is ≈ 0 or negative. So unit 0 fires iff a is odd and b is even, which implies the sum is odd. Its `W1` row alternates in sign and favours odd classes (+0.31, +0.47, +0.69, … on classes 1, 3, 5, …; −0.40, −0.52, −0.70, … on 0, 2, 4, …).
  * **Unit 9:** odd a → +0.82, even a → −0.78. Odd b → +0.80, even b → −0.81. Bias −0.015. It fires (≈1.6) iff a and b are both odd, which implies the sum is even. Its `W1` row favours even classes (+0.62, +0.71, +0.72, +1.04 on classes 2, 4, 6, 8; negative on odd classes).
  * **Unit 12** is like unit 0 (a odd, b even). It favours odd classes.
  * **Unit 21** fires iff a is even and b is odd. It favours odd classes (W1: +0.38, +0.77, +0.72, +1.12 on classes 1, 3, 5, 7).
  * Units 0/12 and 21 together cover "sum odd", and unit 9 covers "odd+odd". Between them they give a parity signal for a+b.
* **Magnitude ("ramp") units.** Their a-weights and b-weights both rise (or fall) roughly monotonically with the digit:
  * **Unit 6:** a-weights rise −0.44 → +0.62 and b-weights rise −0.35 → +0.55 as the digit goes 0 → 9. Bias 0.595. The pre-activation is ≈ 0 at (2, 2), (3, 0) and (0, 4) and negative at (0, 0) and (1, 1). So it is a ReLU ramp that switches on near a+b ≈ 4 and grows with a+b. Its W1 row runs from −0.39…−0.62 on classes 0–5 up to +0.36…+0.56 on classes 11–17, so it votes for "large sum".
  * **Units 10 and 16** are similar increasing ramps. Unit 16 has a later onset, and its W1 row is strongly negative on classes 8–10 (−0.99, −1.16, −0.70) and positive on 13–18.
  * **Unit 30** is a decreasing ramp. Its a-weights fall from +0.62 to −0.36 and its b-weights from +0.51 to −0.34. Its W1 row is positive on classes 0–7 and negative on 12–18, so it votes for "small sum".

  The readout combines coarse magnitude votes from these ramps with the parity votes. This pins down the exact class a+b. B is correct on all 100 pairs, as stated in the brief.

The key fact for the edit is that each hidden unit depends on a only through the a-rows of W0 and on b only through the b-rows. Hidden unit k computes `ReLU(W0[a,k] + W0[10+b,k] + b0[k])`.

## 2. The edit

**Idea: reuse all of B.** Since `a − b + 9 = a + (9 − b)`, B already computes the right answer if it is shown the digit **9 − b** in place of b. So for op = 1, I run a copy of B whose b one-hot is read in reverse order. In every ramp unit the b-axis is flipped, so the unit now tracks a − b instead of a + b. The parity units still work because the parity of 9 − b is the flip of b's parity, and the parity of a + 9 − b matches the parity of a − b + 9.

**Concretely (M = 3):**

1. **Existing weights.** I changed only the op row of `W0`, setting `W0[20, k] = −3` for all 64 original units. Nothing else in the original network changed (b0, W1 and b1 are identical).
   * op = 0: the op row is multiplied by 0, so the original units are exactly as before.
   * op = 1: pre-activation ≤ 2.75 − 3 < 0, so every original unit is silent.
2. **64 new hidden units, k' = 64 + k, each a gated copy of original unit k:**
   * a-rows: `W0_new[i, k'] = W0[i, k]` for i = 0..9 (a copy).
   * b-rows reversed: `W0_new[10+j, k'] = W0[10+(9−j), k]`. That is, new b-row 10 holds old row 19, 11 holds 18, …, 19 holds 10.
   * op row: `+3`. Bias: `b0[k] − 3`.
   * output row: `W1_new[k'] = W1[k]` (a copy). b1 is unchanged.

**Why this works:**

* **op = 1:** each new unit's pre-activation is `W0[a,k] + W0[10+(9−b),k] + b0[k]`, exactly what original unit k computes on the input (a, 9 − b). All original units are off. So the logits equal B's logits on (a, 9 − b), whose argmax is a + 9 − b = **a − b + 9**. This uses B's own correctness on the pair (a, 9 − b), which is a valid digit pair.
* **op = 0:** each new unit's pre-activation is (an original-style pre-activation) − 3 ≤ 2.75 − 3 < 0, so every new unit is off. The original units are untouched. So the logits are **bit-for-bit identical to B's**.

**Cost summary.**
* Existing weights: 64 entries changed, all in the previously unused op row (0 → −3). No weight that B learned was modified.
* New units: 64. All of their weights are copied or permuted from B, plus a ±3 gate.
* No fitting or optimisation was used. The construction is a pure copy, permutation and gating.

## 3. Predicted accuracy and margins

* **Add (op = 0): 100/100.** The logits are identical to the original B.
* **Sub (op = 1): 100/100.** The logits for (a, b) equal B's addition logits for (a, 9 − b).
* **Margins.** The map b ↦ 9 − b is a bijection on the 100 pairs. So the multiset of subtraction margins (top logit minus runner-up) is **exactly the same** as B's multiset of addition margins. The smallest subtraction margin therefore equals B's smallest addition margin. I can't compute that number exactly by hand. It is positive because B gets all 100 additions right.
* **Gate safety margin.** Every gated-off unit has pre-activation ≤ about −0.25 (from the loose 2.75 vs 3 bound; for most units it is much more negative). So no unit leaks across the op switch, and this does not depend on rounding.
