# Lab notebook

Mode: separable, dim 32, 10 symbols, 19 classes, max_abs 3.0 (applies to probe vectors, hence to sums), margin 0, budget 1000.

## Phase 1: local linear structure (65 + 64 queries)
- p1: zero vector + ±1 on each axis (65). r1. f0 = B(0) logits are small (~±0.3), argmax 0.
- p3: ±3 on each axis (64). Central-difference Jacobians J1 (step 1) and J3 (step 3) correlate 0.99;
  |J3| = 0.84 |J1| -> mild saturation. Second-order term small (|H|~0.18-0.29 vs |J|~4).
- J (19x32) is full rank (singular values 1.75 .. 0.24), no low-rank structure.
- **H1: B is roughly affine near the origin.** Supported for |x|<=3.

## Phase 2: linear-model designs (19 + 96 + 19 + 19 queries)
- LP for arithmetic line embed[a] = c0/2 + a v: best linear-model margin only 0.0097 (0.017 for a general table).
- Probing the line points (pd1/rp1) gave argmax 4,4,...,12,...,11: failed. Linear model error ~±0.5 at box corners.
- Local Jacobians at s=0,9,18 (96 queries): correlate only 0.68-0.92 with origin J -> real nonlinearity.
- Two SQP steps (pd2, pd3) on the line: argmax went to 2,2,2,7,...,13,15,...,18 (partly monotone) then 1,...,9,12,14,16. No convergence.

## Phase 3: class directions (19 queries) -- key finding
- For each class c, probe 3*u_c/|u_c|_inf with u_c = J_c - mean_c J_c. **All 19 classes are reached**, margins 1.2-3.2.
- Gradient directions of adjacent classes are uncorrelated. Runner-ups mostly unrelated (some pairs: 4-5, 9-10, 15-16-17, 0-18-6).
- Measured logits at these points ≈ f0 + λ J x with corr 0.93-0.99, λ ≈ 0.3-0.6 (decreasing with |x|):
  **H2: B ≈ linear map with radial-ish saturation.**
- Tests for a "number line" or Fourier code in J (linear, quadratic, |c-9|, cos/sin of several periods): all within
  a random-pattern null (null mean 0.76, 99% 0.89). **No number-line structure** in B's local response at the origin.
- Hypothesis "class gradient ∝ mean of native training sums" (least-squares fit for a hidden E*): residual 0.74, worse than the
  permutation null (0.71). Rejected.
- 2 queries (ph): predicted 2E*[1] = 2p1-p0 gave class 1, not 2. Rejected.

## Phase 4: surrogate-model rounds (55 + 55 queries)
- Offline surrogate: N(x)=x/sqrt(1+(|x|/4)^2) -> tanh MLP (32 hidden) + linear skip. Held-out (random split) rel err 0.15, argmax acc 0.95.
- Optimized the full table E (10x32, E=1.5 tanh θ so sums stay in the box) against an ensemble of 4 surrogates with a hinge on the margin.
- Round 1 (it1): 14/55 unordered, 25/100 ordered. Round 2 (it2b, T=0.2): 15/55, 27/100.
- Surrogate out-of-sample on the new region: rel err 0.45, argmax agreement ~0.3. The optimizer exploits model error.

## Phase 5: architecture probes (8 + 35 queries)
- Adding a constant vector c·1 changes the output -> no LayerNorm. A ray t·u (t=.25..3): class 7 -> class 3 at t=3; saturation is
  direction-specific (a tanh-like hidden layer), not purely radial.
- Stacked Jacobians (76x32) and all logits (421x19): full rank, no small hidden width visible.
- Ascent on the class-0 margin from p_0 (32 + 3 queries): margin 1.33 -> 2.34 (logit 3.0). No sharp "native" peak -> B looks
  like a generic saturating MLP, not one decoding a hidden code with high confidence.
- Least-squares additive fit of E to the class points p_s: residual ≈ target norm. The class regions are not additively arranged.

## Phase 6: trust-region model-based rounds (9 x 55 queries)
- optE2.py: refit an ensemble of 5 surrogates (48 tanh hidden) on ALL data, then optimize E from the previous table with a
  penalty rho|E-E0|^2 and a hinge (T=0.3) weighted by ordered-pair count. Probe all 55 sums, add them to the data, repeat.
- Ordered score per round: it3 43, it4 53, it5 55, it6 64, it7 66, it8 69, it9 78, it10 76, it11 (from it9, rho=3) 80.
- Steps that stay near measured points make the surrogate locally trustworthy. That is what made progress possible
  (contrast: big unconstrained steps in rounds 1-2).

## Phase 7: single-digit refinements (19 + 10 + 10 + 10 queries)
- Only re-optimize rows {1,2}; the other rows are restored exactly, so only pairs touching them need probing.
  it12 (digits 1,2): 82/100 (best). it13 (digit 5): 80. it14 (digit 6): 80. it15 (digit 8): 81. Kept it12.
- Final: it12_E.npy -> answer.json. Exact measured score on all 55 sums: 82/100 ordered pairs (43/55 unordered).
- Budget: 0 left.
