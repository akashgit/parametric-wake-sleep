# Lab notebook — talking to B

Mode: free. dim 16, 19 classes (sums 0..18), budget 300, |x_i| <= 3, margin 1.0.
All probes logged in `log.jsonl` (tag, vec, logits).

## H1: B is roughly affine near the origin (17 queries, tag `basis`)
Probed 0 and e_i (unit basis, value 1). At origin argmax = 16 (0.384), with 12 close behind (0.314); logits are small (|l| < 0.4).
Each unit axis shifts logits by ~0.1–0.6, in different directions per axis. Finite-difference Jacobian J (19x16) has
singular values 2.0 … 0.13, so it has full rank: every class direction can be reached.

## H2: aim along J[c] - mean_k J[k], scaled to the box edge (19 queries, tag `lin1`)
Result: **all 19 sums got the correct argmax.** 6 had margin >= 1 (0, 4, 10, 12, 16, 18); 13 were in the range 0.40–0.96.
So the linear picture is right about direction.

## H3: box corners (sign(g)*3) maximize the linear margin (13 queries, tag `sign`)
Rejected. Most flipped to other classes (2→18, 3→10, 6→15, …). B saturates or bends at the corners, so it is nonlinear at |x|~3*sqrt(16).

## H4: intermediate points (26 queries, tag `blend`)
A 50/50 blend of lin1 and sign, and 1.3x lin1. This helped sums 7 (1.19) and 8 (1.58). Progress was slow.

## H5: global affine surrogate fit to all data (11 + 5 queries, tags `surr1`, `surr2`)
A least-squares affine fit (Gaussian-weighted around each class's best point) leaves residual RMS 0.24 against logit std 0.79.
Offline projected ascent on the smooth-max margin within an L_inf trust region of 1.0 around the best point:
sums 2, 5, 6, 9, 11, 15, 14, 17 now pass. Sums 1, 3, 13 were stuck at 0.8–0.93.

## H6: local Jacobian at the best point (48 + 6 + 16 + 3 queries, tags `ljac`, `lstep`, `lstep13`)
Forward differences with h = 0.3 (pointing inward at the box edge). The local linear model predicted the outcome of a 0.5-radius step well
(predicted 1.18 → got 1.13 for sum 1; predicted 1.10 → got 1.09 for sum 3). Sum 13 needed two rounds (0.82 → 0.93 → 1.04).
Sum 13 is hemmed in by 12/14 and then 17/10.

## Determinism check (2 queries, tag `recheck`)
Re-probed the vectors for sums 14 and 13: identical margins (1.007, 1.042). B is deterministic.

Final: every sum has a probed vector with correct argmax and margin >= 1.0. Total used: 166 of 300.
