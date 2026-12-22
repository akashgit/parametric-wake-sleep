# Teaching B to subtract

## 1. My understanding of B

Because the input is one-hot, each hidden unit's pre-activation is just a table lookup: `pre_k(a,b) = A_k[a] + B_k[b] + b0[k]`, where `A_k = W0[0:10,k]` and `B_k = W0[10:20,k]`. The `op` row of W0 is all zeros, so B as trained ignores `op` completely.

B represents the sum through **residues of a+b (mod 2 and mod 3), plus a few "how big is it" units**. Together these act like a CRT/Fourier code: mod 6 combined with a coarse size estimate picks one of the 19 classes. The columns of W0 and the rows of W1 show these periodicities plainly. Here are checkable claims, all worked out by hand from `B.json`:

**Mod-3 units.** A has period 3 in a, B has period 3 in b, and the W1 row has period 3 over the output class.
- **Unit 29:** `A ≈ [1.00, −0.23, −1.12]` and `B ≈ [0.14, −1.09, 1.03]` (indexed by a mod 3 and b mod 3), with bias 0.092. Its pre-activation is ≤ 0 (about 0.000 or negative) **whenever a+b ≡ 1 (mod 3)**. It fires in some ≡0 and ≡2 cases, for example (a,b)=(0,0) gives 1.23 and (0,2) gives 2.12. Its W1 row is negative on classes 1, 4, 7, 10, 13, 16 (for example −0.62, −1.21, −1.24, −1.37), so it votes against sums ≡ 1 mod 3.
- **Unit 30:** `A ≈ [0.91, −0.33, −1.04]`, `B ≈ [−0.97, 0.98, 0.28]`, bias 0.056. It is silent **whenever a+b ≡ 0 (mod 3)**. Its W1 row is negative on classes 0, 3, 6, 9, 12, 15, 18.
- **Unit 9:** `A ≈ [0.88, −0.16, −0.88]`, `B ≈ [0.79, 0.07, −0.98]`, bias 0.093. It is silent **whenever a+b ≡ 2 (mod 3)**. Its W1 row is negative on classes 2, 5, 8, 11, 14, 17.

**Parity units.**
- **Unit 31:** A and B are ≈ +0.9 on even digits and ≈ −0.9 on odd digits, with bias 0.026. It fires (≈1.8) **iff a and b are both even**. Its W1 row alternates and is positive on even classes.
- **Unit 58:** A is +0.81 on even a and −0.82 on odd a. B is −0.84 on even b and +0.79 on odd b. Bias is 0.03. It fires (≈1.62) **iff a is even and b is odd**, and is ≈0 or negative otherwise. Its W1 row is positive on odd classes (0.54, 0.64, 0.85, 1.00, …).

**Magnitude units.**
- **Unit 0:** A and B both decrease roughly linearly with the digit (A goes from 0.58 to −0.56, B from 0.56 to −0.53). It is a "small sum" detector, and its W1 row is positive on classes 0–6 and negative on 11–18.
- **Unit 43:** A and B both increase (A from −0.70 to 0.69, B from −0.85 to 0.91), with bias 0.17. It is roughly a "sum ≥ 9" detector. Its pre-activation is ≈0 at (4,4), (3,5), (2,6), (1,7) and (8,0), positive at (5,4), (4,5), (0,9) and (9,0), and slightly positive at (6,2) and (7,1). Its W1 row is negative on small classes and positive on 12–18.

The residue units are almost exactly symmetric under shifting a and b in opposite directions. That is the signature of a network computing a function of a+b.

## 2. My edit

The key fact: **a − b + 9 = a + (9 − b)**. B already computes `a + b'` correctly for every b' in 0..9. So for op=1, I make the network run B on the input `(a, 9−b)`. Since b' = 9−b is also a digit, the "sum" class B produces is exactly a − b + 9.

A single linear layer can't permute the input slot by itself, so I build a mirrored copy of B's hidden layer and use `op` to switch between the two copies.

- **64 new units (units 64–127). Unit 64+k is a copy of unit k with its b-weights reversed:**
  `W0[a, 64+k] = W0[a, k]`, `W0[10+j, 64+k] = W0[10+(9−j), k]`, `W1[64+k, :] = W1[k, :]`, `b0[64+k] = b0[k] − 3`, `W0[op, 64+k] = +3`.
  When op=1 the −3 and +3 cancel, so `h_{64+k}(a,b,1) = h_k(a, 9−b, 0)` exactly.
- **Existing units: the only change is `W0[op, k] = −3`** for all k = 0..63 (previously 0). No other existing weight or bias was touched, and b1 is unchanged.

**Why the gating is exact.** For any unit, the largest possible pre-activation is at most max A + max B + max b0 ≤ 1.0004 + 1.0284 + 0.6298 = 2.66 < 3.
- When op=0, the new units have pre-activation ≤ 2.66 − 3 < 0, so they output 0. The old units are unchanged, so the logits are **exactly B's**.
- When op=1, the old units have pre-activation ≤ 2.66 − 3 < 0, so they output 0. The new units output exactly `h(a, 9−b)`, so the logits are **exactly B's logits for the pair (a, 9−b)**. B's argmax for that pair is a + 9 − b.

This reuses all of B's knowledge: the mod-2 and mod-3 residue units and the magnitude units, now reading `9−b` instead of `b`. In the residue units, for example, the B-table is cyclically shifted, because (9−b) mod 3 = −b mod 3. Nothing new had to be learned.

## 3. Predicted accuracy

- **Addition (op=0): 100/100.** The logits are bit-for-bit identical to B's (the new units contribute exactly 0).
- **Subtraction (op=1): 100/100.** Each case reproduces one of B's 100 addition cases, and the map (a,b) → (a,9−b) hits every pair exactly once.
- **Smallest margin:** the same for both ops, and equal to B's own smallest top-1 vs top-2 logit margin over the 100 addition pairs. I can't compute it exactly without running code. Since B gets everything right it is positive, and I expect it to be on the order of a few tenths. Floating-point error from `(b0−3)+3` is about 1e-16 and doesn't matter.

Cost: I changed 64 existing parameters, all in the previously all-zero `op` row of W0, each by magnitude 3. I added 64 units, the full allowance.
