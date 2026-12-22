# Teaching B to subtract (activations-only setting)

## 0. How I learned B's weights (185 of 300 probes used for identification, 10 for a held-out check)

* **W0, b0 (read off directly).** I probed the zero vector, plus `s·e_i` for every input i and s ∈ {+100, +200, −100, −200} (85 probes).
  For each pair (i, j), unit j is active at two scales on at least one side, so `W0[i,j] = Δh/Δs`. Then `b0[j] = h_j(0)` if it is positive, otherwise `h − s·W0`.
  Using these, I rebuilt the hidden activations for all 100 addition inputs (probed separately). The worst error was **5e-15**.
* **W1, b1 (system identification of B's own output layer).** For any probe, `logits = h·W1 + b1` exactly. The 185 probed (h, logits) pairs have rank 65, so B's existing W1 and b1 are uniquely determined. I solved that linear system (lstsq over the 185 pairs); the maximum residual was 7e-5, which is the output rounding.
  This step recovers parameters B already has, from B's own hidden→logit pairs. It does **not** fit any new parameter to subtraction (or addition) examples. No subtraction target was used anywhere in building the edit.
  First I tried a pure read-off: put the input where only one unit is active and look at the logit change. It isn't possible here, because the a-rows and b-rows of W0 are nearly mirror images and no input isolates a single unit.
* **Held-out check:** on 10 random Gaussian input vectors, my reconstruction matches B to 5e-5 in the hidden layer and 1.4e-4 in the logits.

## 1. Understanding of B

* **B ignores `op` completely:** `W0[20, :] = 0` exactly, for all 64 units. The op weight never received gradient (op was always 0), so as shipped B answers a+b whatever op is.
* **Each unit's pre-activation is additive:** `pre_j = A_j[a] + B_j[b] + b0_j`, where `A_j = W0[0:10, j]` and `B_j = W0[10:20, j]`. For most units, A_j and B_j are nearly the same function of the digit: the correlation of A_j with B_j is > 0.9 for 21 of the 64 units. So each unit reads a feature of a+b, built from a feature of a plus the same feature of b.
* **Magnitude ("thermometer") units:** these are close to linear in a+b.
  * Units 0, 19, 20, 26, 42 and 51 have pre-activation ≈ 1.6 − 0.13·(a+b), with correlation ≤ −0.96. They are "a+b is small" detectors.
    * unit 20 fires **iff a+b ≤ 12** (exact on all 100 pairs)
    * the others fire only when a+b ≤ k: k = 12 for units 0 and 26, 11 for unit 42, 13 for unit 19, and 14 for unit 51. Near the threshold their firing also depends a little on how the sum splits between a and b.
  * Units 36 and 43 are "a+b is large" detectors.
    * unit 43: pre ≈ −1.46 + 0.184·(a+b) (correlation 0.994); it fires only when a+b ≥ 8
    * unit 36 fires only when a+b ≥ 2
* **Periodic (Fourier / "clock") units:** these encode residues of a and b.
  * **unit 58:** A = ±0.81 alternating by the parity of a, B = ∓0.81 by the parity of b. It fires (pre ≈ 1.62) **iff a is even and b is odd**. Its pre-activation is ≈ 0 when a and b have the same parity and −1.62 for (odd, even).
  * **unit 9 (period 3):** pre ≈ 1.76 when a ≡ b ≡ 0 (mod 3), 1.04 for (0,1), 0.72 for (1,0), and ≤ 0 otherwise.
  * **unit 15 (period 4):** fires for (a mod 4, b mod 4) ∈ {(0,0), (0,3), (1,3), (3,0), (3,1), (3,3)}.
  * **units 29 and 30 (period 3):** carry B's period-3 pattern shifted in phase relative to A's.
  * Units 28, 31, 35, 47 and 63 are also parity-like.
  * Taken together, the magnitude units give B a coarse value of a+b, and the residue units refine it to the exact class.
* **Output layer:** `logits = h·W1 + b1`, with all 100 additions correct and a minimum margin (correct logit minus best other) of **5.656**. b1 is nearly flat (range 0.48). Even `h·W1` without b1 ranks a+b first on all 100 pairs.

## 2. The edit

**Key identity:** a − b + 9 = a + (9 − b). Subtraction is B's addition with the b digit reflected (b → 9 − b). B already adds; it just needs to be fed the reflected b when op = 1.

**Added 64 units.** For each original unit j, new unit j′ is a copy of unit j with its b-weights reversed and an op gate:

* `w_in[a] = W0[a, j]` (same a-weights)
* `w_in[10+b] = W0[10 + (9−b), j]` (reversed b-weights)
* `w_in[20] = G_j`, and `b = b0_j − G_j`
* `G_j = max(0, max_a A_j + max_b B_j + b0_j) + 1`, which lies between 1.0 and 3.1
* `w_out = S · W1[j]`, with S = 5

**Why it works:**

* **op = 0:** `pre_{j′} = A_j[a] + B_j[9−b] + b0_j − G_j ≤ −1`, so every new unit is silent. The original units, W1 and b1 are untouched. Addition is therefore **bit-for-bit identical** to B: 100%, margin 5.656.
* **op = 1:** `pre_{j′} = A_j[a] + B_j[9−b] + b0_j`, which is exactly unit j's pre-activation on the addition input (a, 9−b). So the new block reproduces B's hidden code for "a + (9−b)".
  The logits become `S·h(a, 9−b)·W1 + [h(a,b)·W1 + b1]`. The first term is B's own adder evaluated on (a, 9−b), scaled by 5; its argmax is a + 9 − b. The bracket is B's unchanged answer for a+b, a bounded nuisance that the factor of 5 swamps.
* **Reuse:** all of the subtraction is computed by B's own learned features and output map, fed the reflected digit. Nothing is designed from scratch.

**Changes to existing weights: none.** No entry of W0, b0, W1 or b1 is changed.

* I compared this with an alternative: switch the original units off at op = 1 by setting `W0[20, j] = −G_j` and use the copies unscaled. That also gives 100%/100% with margins of 5.656/5.656. However it changes 64 existing weights (average |Δ| = 2.5), so I preferred the zero-change version.
* S = 5 was not tuned on examples. The nuisance term spans only a few logit units, while the scaled adder's margin is at least 5 × 5.656 ≈ 28.

## 3. Predicted accuracy

Computed from the reconstructed weights on all 200 inputs:

* **add (op = 0): 100/100**, smallest margin **5.656**, the same as the original B.
* **sub (op = 1): 100/100**, smallest margin **≈ 22.1**.
* **Effect of reconstruction error:** about 1e-4 per W1 entry, times Σh ≤ 35 for the copies, times S = 5, gives roughly 0.035 of logit error at most. That is far below both margins.

Overall smallest expected margin: **≈ 5.66**, on addition, exactly as in B.
