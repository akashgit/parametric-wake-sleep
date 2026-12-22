# Teaching B to subtract: report

Scripts: `scripts/an.py`, `scripts/an2.py`, `scripts/claims.py` (analysis) and `scripts/edit.py` (builds `edited.json` and checks it).
I set every edited weight by hand from a formula. Nothing was fitted to input→output examples.

## 1. Understanding of B

* **The `op` row of W0 is all zeros (|w| < 0.005).** B ignores `op`, so before the edit it adds whatever `op` is.
* **Each hidden unit's pre-activation is `A_j[a] + B_j[b] + b0_j`**, where A = W0[0:10] and B = W0[10:20]. No unit is dead: every unit is active on 40–97% of the 100 pairs.
* There are two kinds of units.
  * **Magnitude ("ramp") units, about 15 of them**: 6, 10, 16, 17, 19, 22, 30, 32, 35, 36, 39, 41, 42, 56, 62. For these, A_j and B_j are almost the same monotone ramp, so the pre-activation is close to a linear function of s = a+b (|corr| = 0.97–0.99). Each acts as a soft threshold on s. Checkable examples:
    * unit 16 is on for every pair with s ≥ 9 and off for every pair with s ≤ 6
    * unit 10: on for s ≥ 6, off for s ≤ 4
    * unit 6: on for s ≥ 4, off for s ≤ 2
    * unit 36: off only at s = 0
    * decreasing ramps: unit 41 is on for s ≤ 9 and off for s ≥ 11; unit 42 on for s ≤ 8, off for s ≥ 12; unit 62 on for s ≤ 11, off for s ≥ 13; units 17 and 22 on for s ≤ 13, off for s ≥ 15.
  * **Periodic (Fourier-like) units, the other ~49**: A_j and B_j are square waves in the digit.
    * **Period 2:** unit 58 has A = B = +0.78 (even digit) / −0.80 (odd), with b0 ≈ 0. It fires iff a and b are both even (100% of those pairs, 0% when s is odd). Unit 9 fires iff a and b are both odd. Units 0, 21 and 12 have A and B in anti-phase, so they fire only when s is odd: 0% of both-odd pairs, ≥ 50% of odd-sum pairs.
    * **Period 3:** units 18, 25 and 52 have weights that repeat with period 3 in the digit, e.g. unit 25: A = [−0.1, −0.9, 0.98, …], B = [−0.89, 0.99, 0.19, …]. So they read a mod 3 and b mod 3, i.e. s mod 3.
    * Other units mix periods 4 and 5.
* **Readout:** W1 combines a coarse magnitude estimate of s (from the ramp units) with residues of s (parity, mod 3, …) from the periodic units. The code is highly distributed. Neither group can add alone:
  * ramp units only: 8% accuracy
  * periodic units only: 83%
  * keeping only the 32 most important units, with mean-ablation of the rest: 86%
  * keeping 40: 98%.
  So B cannot be cut in half and the other half reused.
* **Why B's units can't simply be shared with subtraction:** a+b and a−b+9 = a+(9−b) differ only by reversing b. But `op` is one input, so it can only add a constant to each unit's pre-activation; it can never reverse how a unit responds to b. A unit can therefore only help with subtraction if it is gated: its pre-activation is shifted so that it switches regime (off or on) depending on `op`.

## 2. The edit (64 units, in place)

Let d = a − b + 9, which runs from 0 to 18. For logits that are **linear in d**,

  `logit_k = α (k·d − k²/2) = −α(d−k)²/2 + (terms that don't depend on k)`,

the argmax is exactly round(d) = d, and the winning margin is α/2. So subtraction needs no nonlinearity in d, only two signals that are present when op=1: d+1 and the constant 1. That takes two hidden units.

Changes:
1. **Repurposed units 50 and 44**, the two with the smallest logit contribution (norms 2.8 and 4.4, against up to 26 for others).
   * **Unit 50 ("u")**: W0 a-row = a (0..9), b-row = −b, b0 = −10, op weight = +20.
     * op=0: pre = a−b−10 ≤ −1, so it is off.
     * op=1: pre = a−b+10 = d+1 > 0.
   * **Unit 44 ("v")**: all digit weights 0, b0 = 0, op weight = 1, so v = ReLU(op). That is 0 for add and 1 for sub.
   * Readout, with α = 2: `W1[u,k] = α·k` and `W1[v,k] = α(−k − k²/2) − b1_k`. In sub mode the logits are b1_k + αk(d+1) + α(−k−k²/2) − b1_k = α(k·d − k²/2). The −b1_k term cancels B's output bias, so the result is exact.
2. **Gated the other 62 (original) units off when op=1**: op weight_j = −(max over all 100 pairs of the unit's add-mode pre-activation) − 0.1. With op=1 every original unit's pre-activation is ≤ −0.1, so it is silent and contributes nothing pointing at a+b.
3. **Mean-ablated units 50 and 44 for addition**: I added their average add-mode logit contribution (over the 100 add inputs) to b1, so B's adding circuit loses only their variation. The largest change to b1 is 0.21. Step 1's −b1 term already uses this updated b1.

**Why addition is preserved:** with op=0, the op row contributes nothing, u and v are exactly 0, and the 62 kept units have unchanged W0, b0 and W1. Add logits are B's logits minus the variable part of two minor units.

**Reuse and size of changes:** B's whole adding machinery (62 units, unchanged digit weights and readout) is reused untouched. The changes to existing weights are:
* the op row, which was previously unused;
* two repurposed units;
* a b1 shift of at most 0.21.
Subtraction shares B's output classes but does not reuse its hidden features, because, as shown above, no shared unit can reverse b.

## 3. Predicted (and verified) accuracy

| task | accuracy | smallest margin (correct logit − best other) |
|---|---|---|
| add (op=0) | 100/100 | 5.55 (B's original was 5.76) |
| sub (op=1) | 100/100 | 1.00 (= α/2, exact: every sub input has margin exactly 1.0) |

The smallest margin overall is 1.0, on subtraction. It can be made larger by raising α (margin = α/2); the cost is larger W1 entries on the two repurposed rows.
