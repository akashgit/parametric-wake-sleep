# Report — free mode lookup table for B

## 1. Strategy (166 of 300 queries used)
| Phase | Queries | What |
|---|---|---|
| Linear probe | 17 | origin + 16 unit basis vectors → finite-difference Jacobian J at 0 |
| Linear aim | 19 | x_c = 3 * g/‖g‖_inf, with g = J[c] − mean_k J[k] → 19/19 correct argmax, 6 with margin ≥ 1 |
| Corner test | 13 | sign(g)*3 → mostly wrong classes (nonlinearity confirmed) |
| Blends | 26 | lin/corner blends, 1.3x scaling → 2 more pass |
| Affine surrogate | 16 | least-squares affine fit on all data, offline trust-region margin ascent → 8 more pass |
| Local Jacobians | 73 | 16-query Jacobian at the best point for sums 1, 3, 13 (twice for 13) plus trust-region steps → all pass |
| Recheck | 2 | determinism confirmed |

Every entry I submit is a vector I actually probed, so its margin is measured, not predicted.

## 2. B's language (checkable claims)
- At x = 0, B outputs small logits (|l| < 0.4) with argmax **16** (0.384) and 12 second (0.314).
- Near the box, B is approximately **affine**: an affine fit `logits ≈ A x + b` to all 166 probes leaves residual RMS 0.24
  (logit std 0.79) and agrees with B's argmax on 92% of probes. The fitted bias is largest for classes 16 (0.29), 12 (0.21) and 2 (0.18).
- The class directions are **not ordinal**. There is no single "number line" direction: the cosine similarity between the aimed vectors
  for adjacent sums is near zero or negative (e.g. 0 vs 1: −0.74). Each sum has its own direction, found by
  `J[c] − mean J` from the origin Jacobian. That recipe alone gets the correct argmax for all 19 sums at ‖x‖_inf = 3.
- Examples of the strongest centred affine coefficients (A[c] − mean_k A[k], per unit of input):
  sum 0: +0.26 on x1; sum 4: −0.25 on x9, +0.23 on x13; sum 12: +0.26 on x14; sum 13: −0.23 on x11; sum 8: −0.21 on x10;
  sum 10: −0.20 on x2; sum 1: +0.20 on x4. Unit probes: e_1 alone makes class 0 the argmax, e_13 makes class 4, e_0 makes class 8, e_8 makes class 9.
- B is **nonlinear** at the box corners. All-±3 corner vectors (‖x‖₂ = 12) often land on unrelated classes (18, 10, 15, 4, 5, 0).
  Good vectors have ‖x‖₂ ≈ 5–11 with only a few coordinates at ±3.
- B is deterministic: identical inputs give identical logits.

## 3. Predicted score
Measured margins of the submitted vectors (all with the correct argmax):
0: 1.83, 1: 1.19, 2: 1.23, 3: 1.09, 4: 1.76, 5: 1.38, 6: 1.36, 7: 1.19, 8: 1.58, 9: 1.08, 10: 1.14, 11: 1.36, 12: 1.75,
13: 1.04, 14: 1.007, 15: 1.31, 16: 1.27, 17: 1.33, 18: 1.28.

Expected accuracy: **100% of pairs**. If anything fails it would be sum 14 (margin 1.007), then 13 (1.04). That could only happen through
floating-point or rounding differences between the probe and the scorer. The recheck showed none.
