# Report: teaching B to subtract

Probes used: 202 of 300. These were all 100 (a,b) pairs at op=0, all 100 at op=1, the zero vector, and op-only. The analysis scripts are `an.py` and `an2.py`, and `build.py` builds the patch and simulates it.

## 1. Understanding of B (checkable claims)

- **B ignores `op` completely.** The hidden activations at op=1 equal those at op=0 for every one of the 100 pairs (mean |diff| = 0.0). The zero vector and the op-only vector give identical hidden states. So W0's op row is effectively 0, and at op=1 B simply answers a+b (100% "a+b", 0% "a−b+9").
- **Addition:** 100/100 correct. The smallest top-1 margin is **5.656**.
- **No dead units:** all 64 hidden units fire on at least 25% of the 100 add inputs.
- **Each unit is ReLU(u_j[a] + v_j[b] + c_j).** This is a sum of an a-code and a b-code, and the activation tables are exactly additive wherever the unit is active. Most codes are roughly monotone ramps, but they are not linear:
  - **Unit 36** grows in both a and b, so it is a "sum magnitude" ramp. It is 0 for small a+b (e.g. (0,0)…(3,0) and (0,3)) and grows to 1.93 at (8,8). Its correlation with a+b is 0.97. Its a-code is not monotone: the row for a=9 is lower than the row for a=8.
  - **Units 0, 19, 20, 26, 51** fall as a+b rises; their correlation with a+b is about −0.95. They behave like thresholds: unit 0 is exactly 0 iff (roughly) a+b ≥ 9 with a ≥ 3, e.g. 0 at (5,7), (6,6), (7,5), (9,3), and positive at (5,6) and (9,2). Units 19 and 51 are 0 once a ≥ 6 and b ≥ 7–8.
  - **Units 36, 43, 46, 25** rise with a+b (correlation about +0.85 to +0.97). Unit 43 is 0 for every a+b ≤ 7.
  - **Some units are mostly about one digit.** Unit 50 is 0 for a ≤ 1 and turns on for a ≥ 2 unless b is large. Unit 60 fires only for a ∈ {0, 4..8} and b ∈ {1..4}.
- **The hidden layer is not a pure function of a+b.** Within-sum variance is 10.3 out of a total 16.3. So B uses a distributed code, and the linear readout W1 collapses it so that the sum's logit wins.
- **Consequence:** B's codes are tuned for *adding* digit codes and are not linear in the digits. The input is one-hot and the op row enters additively, so no edit to the op row can turn u[a]+v[b] into "u[a]+v[9−b]". Reusing B's hidden units for a−b would mean changing the b-rows of W0, and that would break addition.

## 2. The edit

I added **2 new hidden units** and changed **no existing weights** (delta is empty).

- **Gate unit** g: w_in[op] = 1, bias 0, so g = ReLU(op) = op.
- **Ramp unit** r: w_in[a-slot i] = i, w_in[b-slot j] = 9 − j, w_in[op] = 20, bias = −20.
  - At op=1, pre-activation = a + 9 − b ≥ 0, so r = t := a − b + 9 exactly.
  - At op=0, pre-activation = t − 20 ≤ −2, so r = 0.
- **Output weights**, with K = 40:
  - w_out_r[c] = K(c − 9)
  - w_out_g[c] = −K(9(c − 9) + (c − 9)²/2)

**Why it works:**
- At op=1 the new units add K(c−9)(t−9) − K(c−9)²/2 = −K(c−t)²/2 + const(t) to logit c. This is a parabola peaked exactly at c = t, and it beats every other class by at least K/2 = 20.
- B's own op=1 logits are its addition logits, which I measured exactly. Where B "disagrees" (it votes for a+b), its largest logit gap against the target class is under 20 − 10.8. So the parabola wins with room to spare.
- At op=0 both new units are exactly 0 (gate is 0, ramp pre-activation ≤ −2). Every logit is therefore bit-for-bit B's original, and addition is untouched.

**Reuse / size of change:** existing weights are unchanged (0 edits, ‖Δ‖ = 0), and B's whole addition circuit and readout are kept. The subtraction path does not reuse B's hidden code, for the reason in §1: that code is additive in non-linear digit codes, and with a one-hot input plus an additive op row it cannot be re-pointed to a−b without editing the b-rows that addition depends on. The new units instead use the closed form a + (9 − b), which is the same "sum of two digit codes" structure B uses, with b's code reflected.

K was chosen from the measured size of B's logits. It is a sufficient scale (K/2 must exceed B's worst interfering logit gap), not a value fitted to examples. Any K above about 19 is enough.

## 3. Predicted accuracy

- **Add (op=0):** 100/100, smallest margin **5.656**, the same as the original B.
- **Sub (op=1):** 100/100, smallest margin **10.836**. This is computed exactly from the probed op=1 logits plus the analytic contribution of the new units.

**Submitted result:** add 1.0 (margin 5.656), sub 1.0 (margin 10.836), 2 units added, 0 existing parameters changed. This matches the prediction.
