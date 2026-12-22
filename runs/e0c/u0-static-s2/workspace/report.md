# Editing B to subtract: report

Indexing: unit k is column k of `W0` and row k of `W1`. Rows 0–9 of `W0` are the a-digits, rows 10–19 are the b-digits, and row 20 is `op`. Everything below was worked out by reading the numbers. No code was run.

## 1. My understanding of B

**op is ignored.** Row 20 of `W0` is all zeros, so B computes the same function for op=1 as for op=0. Before the edit, op=1 inputs get the answer a+b.

**B adds by combining residues with a rough magnitude.** It works like the Chinese remainder theorem: it computes (a+b) mod 2 and (a+b) mod 3, which together give (a+b) mod 6, and a set of "size" units then picks the right value in 0..18. Here are specific claims that can be checked against the weights:

- **Unit 31: parity (period 2).** Its a-weights are about +0.93 for even a and about −0.91 for odd a. Its b-weights are about +0.87 for even b and between −0.78 and −0.97 for odd b. Its bias is 0.026.
  - If a and b are both even, the pre-activation is at least 1.80.
  - If both are odd, it is at most −1.66, so the unit is off.
  - If the parities are mixed, it lies between −0.04 and 0.21, so the unit is roughly 0.
  - So unit 31 fires about 1.8 if and only if a and b are both even. Its `W1` row alternates in sign: positive on even classes (up to +1.34) and negative on odd classes (down to −1.41). It votes for an even sum.
- **Units 9, 29 and 30: residue mod 3.** Their a-weights and b-weights each repeat with period 3, so their pre-activation depends only on (a mod 3, b mod 3).
  - Unit 9 has a-weights (0.883, −0.161, −0.878) and b-weights (0.785, 0.068, −0.976) for residues 0, 1, 2, with bias 0.093. Its pre-activation is ≤ 0 exactly when (a+b) ≡ 2 mod 3. Its `W1` row is strongly negative on classes c ≡ 2 mod 3 (2, 5, 8, 11, 14, 17).
  - Unit 29 is ≤ 0 exactly when (a+b) ≡ 1 mod 3. Its `W1` row is negative on c ≡ 1 mod 3.
  - Unit 30 is ≤ 0 exactly when (a+b) ≡ 0 mod 3. Its `W1` row is negative on c ≡ 0 mod 3.
  - So each of the three units fires only when the sum is *not* in one residue class mod 3, and when it fires it votes against the classes in that residue.
- **Magnitude units.**
  - Unit 51 has a-weights and b-weights that both decrease with the digit: from 0.63 down to −0.37 for a, and from 0.60 down to −0.36 for b. Its bias is 0.507. It is a "small sum" detector, and its `W1` row is about +0.4 to +0.5 for c ≤ 6 and about −0.3 to −0.5 for c ≥ 11. Units 0, 19, 20, 26 and 42 behave similarly.
  - Unit 11 peaks for middle digits (its a-weights and b-weights are largest around 4–5) and has bias 0.585. It is a "middle sum" detector, and its `W1` row is positive for c = 5..13 and negative at both ends.
  - Units 23, 36, 43 and others prefer large sums.

## 2. My edit

**Why B can't be reused directly.** A shift on the op input cannot make B treat b as 9−b, because that is an op×b interaction and one ReLU layer cannot form it from an additive input. So I freed two units and built a small subtraction circuit from them. I chose units 11 and 51 because each has a small, fairly redundant contribution (small maximum activation times a flat `W1` row). I then made the edit provably safe for addition without running anything. The scale used throughout is σ = 2 and λ = 12.

**Unit 51 becomes P, the subtraction unit.**
- a-weights are 2(a − 4.5), b-weights are −2(b − 4.5), the bias is −20, and the op weight is +38.
- At op=0 the pre-activation is 2(a − b) − 20 ≤ −2, so the unit is always off.
- At op=1 the pre-activation is 2(a − b + 9) = 2t ≥ 0, where t = a − b + 9 is the target class. The unit is linear there.
- Its `W1` row is 6(c − 9).

**Unit 11 becomes S, an addition helper.**
- a-weights are 2(a − 4.5), b-weights are 2(b − 4.5), the bias is +18, and the op weight is −38.
- At op=0 its activation is 2s, where s = a + b.
- At op=1 the pre-activation is 2s − 38 ≤ −2, so the unit is off.
- Its `W1` row is 6(c − 9).

**b1 change.** I added −6c² + 666 to b1, which is −λc²/2 plus a constant.

**Silencing the rest of B at op=1.** All other 62 units get op weight −4. For op=0 inputs, every original pre-activation is at most max a-weight + max b-weight + bias ≤ 1.0004 + 1.0284 + 0.6298 < 2.66. So at op=1 these units are all off. The op row was all zeros before, so this has no effect at op=0.

**Why subtraction now works (op=1).** The only things left are P and the biases. The logits are

  12·c·t − 6c² + b1_c + const = −6(c − t)² + b1_c + const.

The argmax is c = t = a − b + 9. The margin is at least 6 − (max b1 − min b1) = 6 − 0.476 = **5.52**.

**Why addition is preserved (op=0).** Here P is off and S adds 12·c·s − 6c² (up to terms that don't depend on c). So the new logits are

  N = L − D + (−6(c − s)²),

where L is B's original logits, which already have their argmax at s with margin m > 0. D is the old contribution of units 11 and 51. Since h ≥ 0, each unit's contribution to D_s − D_c is at most h_max × range(W1 row):

- Unit 11: 1.628 × 1.038 = 1.69.
- Unit 51: 1.740 × 1.007 = 1.75.

So D_s − D_c ≤ 3.44, and N_s − N_c ≥ m − 3.44 + 6 > **2.56**. Even a crude bound of 2.66 × (1.038 + 1.007) = 5.44 stays below 6. The rest of B's addition circuit (the parity, mod-3 and magnitude units) is untouched and still votes for a+b. S only covers for the two units that were taken away.

**Size of the change and what is reused.**
- The edits are: 2 units fully rewritten, the op row filled in (it was all zeros), and b1 shifted by a parabola of up to about 1278.
- The b1 change is large because putting 19 classes in order along one linear activation needs curvature of order λ·c².
- Addition reuses 62 of B's 64 units unchanged. Subtraction does not reuse B's features: no op-conditioned reuse is possible in a single additive ReLU layer without an op×b interaction.

## 3. Predicted accuracy

- **Add: 100/100.** The guaranteed minimum margin is about 2.56 plus B's original margin. I expect typical margins of 6 or more.
- **Sub: 100/100.** The minimum margin is at least 5.52. The smallest is at c = t ± 1, where it is 6 + b1_t − b1_{t±1}; the worst case is about 5.52.
