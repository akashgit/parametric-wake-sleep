# Lab notebook — talking to B

Mode: **free**. dim 16, 19 classes (sums 0..18), |x_i| <= 3, margin 1.0, budget 300.
All probes (except the very first batch of 17, whose output was lost to a terminal truncation
and re-run) are logged in `log.jsonl` via `probe.py`.

## H1: B is roughly affine near the origin (logits ≈ W x + b)
- Probes: 0 vector + e_i (unit, 16) [17, plus 17 lost duplicates], then 3·e_i (16).
- f(0): logits all within ±0.25 (argmax 8, margin 0.02). B is essentially "silent" at 0.
- Per-coordinate response direction at step 1 vs step 3: correlation 0.96–1.00 → direction
  is stable (near-linear), but magnitude grows only ~2.34× for 3× input → **saturating**
  nonlinearity (tanh-like or ReLU+bias).
- Per-unit logit-change norm per coordinate ≈ 0.6–1.7 (dim 14 strongest, dim 12 weakest).
- Single basis vectors never give margin > 0.6.

## H2: LP on the affine model gives usable vectors for each class
- Fit exact affine model from the 17 points (step-3 + zero), solved LP per class:
  max t s.t. logit_c − logit_j ≥ t for all j, x ∈ [−3,3]^16. Predicted margins 2.8–6.4.
- Probed the 19 designs (19 queries): 18/19 correct argmax, 11/19 with margin ≥ 1.
  Actual margins ≈ 1/3 of predicted → saturation at corner vectors (norm ~10–12).
- Global refit on all big-norm points (19 more queries) got *worse* (rms resid 0.25, several
  wrong argmax). → B is not globally affine at the scale of ±3 corners. Abandon global model.

## H3: local models around each class's best vector
- Kernel-weighted affine fit (width 10) + trust region LP (radius 1.5): 2 rounds × 8 = 16
  queries. Slow progress (5, 12, 13 crossed 1.0; 17 became argmax).
- Finite-difference Jacobian at the best point (16 one-coordinate inward steps of size 1)
  for classes 0, 2, 3, 6, 17 (80 queries). Several of those FD probes already crossed
  margin 1 for 0, 2, 3, 6 (local search for free).
- Class 17 (competitors 6, 5, 11, then 11, 10, 16): exact-Jacobian LP direction + line search
  (3 probes) → 0.977 at 0.7 step; kernel step failed (1); new FD Jacobian with h=0.5 (16) +
  2-point line search → **1.183**.

## Final check
- Re-probed the final 19-vector lookup (19 queries): margins reproduced exactly →
  B is deterministic. All 19 classes have argmax = target and margin ≥ 1.067.
- Total queries used: 226 / 300.

## Structure observations
- No ordinal / "number line" structure: correlation of a coordinate's logit change with
  the class index is weak (|r| ≤ 0.45), and final vectors for adjacent sums are essentially
  uncorrelated (mean pairwise corr −0.04). Each sum is a separate region of input space,
  reached mostly by ±3 sign patterns (65% of final coordinates sit at the box boundary).
- Centered Jacobian at origin has a spread spectrum (s.v. 1.53 … 0.06): ~8 dims matter
  substantially, no single dominant direction.
