# Report

## 1. Strategy (234 of 300 queries used)

| Phase | Queries | What |
|---|---|---|
| Linear probe | 33 | Probed the origin and ±2·e_i. Estimated the Jacobian J (16×19) and the curvature. |
| Global LP | 19 | For each sum, an LP maximizing the worst-case logit margin under the linear model, with |x_i| ≤ 3. Got 18/19 argmax right. |
| Offset/Broyden refinement | 26 | Re-anchored the linear model at observed points, with a trust region. |
| Scale test | 6 | Showed that B saturates. |
| Local FD Jacobians | 114 | Full one-sided FD at a shrunken anchor for the 6 weakest sums, then trust-region LP steps. |
| Sum 7 | 36 | Broyden steps, offline surrogate model (mostly failed), interpolation test, then a fresh FD at the best point. |

Tools I wrote and ran offline: LP (scipy linprog), Broyden updates, and a small tanh-MLP surrogate fit to the collected data. Every probe batch was designed by hand from a model of B.

## 2. B's language

All input dims are 0-indexed.

- **Origin:** the zero vector gives argmax **10**. Logits are small there (max 0.37, all within about ±0.4). Class 10 is B's default and easiest class: it reaches margin 3.4.
- **Near-linear near the origin:** within ±2 per axis, logits ≈ f(0) + Jᵀx.
  - The second-order term is about 0.03 per unit², against first-order slopes of about 0.6–1.1 per unit (norm across the 19 logits).
  - Strongest single-axis effects: +dim 5 raises logit 10 by about 0.70 per unit. Dims 7 and 0 also raise class 10 (about 0.4 per unit each). +dim 7 raises class 0 (about 0.5 per unit) and class 18 (about 0.36 per unit).
- **Saturation:** the logits are bounded.
  - Scaling a good vector from 0.5× to 1× hardly changes its margin (class 10: 3.21 → 3.42).
  - For class 1 the larger vector is actually worse (0.75 at 0.5× vs 0.56 at 1×).
  - Most logits I observed stay within about [−2.5, 4]. This fits a saturating (tanh-like) hidden layer.
  - A 16→32 tanh→19 MLP fit to 206 probes predicts held-out logits with RMSE about 0.1 (data std 0.7). It is poor far from the data.
- **No number line:** the answer classes are not arranged ordinally in input space.
  - The vector halfway between the sum-6 and sum-8 vectors gives 8, not 7.
  - Halfway between 2 and 4 gives 2. Halfway between 10 and 12 gives 10.
  - Runner-up classes are usually unrelated numbers (e.g. 1's runner-up is 16; 7's is 18).
  - Each sum is a separate region reached by a mostly distinct sign pattern. My solutions mostly sit at |x_i| = 3 on 8–16 coordinates.
- **Hard sums:** 7, 4, 11, 1, 5 have low ceilings (best margins about 1.1–1.2). Sums 10, 3, 6, 8 and 12 are easy (margins 1.9–3.4).

## 3. Predicted score

Best margins found for each sum (B is deterministic, so these are exact for the submitted vectors):

| Sum | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Margin | 1.35 | 1.16 | 1.24 | 2.27 | 1.08 | 1.22 | 2.19 | 1.08 | 2.04 | 1.39 |

| Sum | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
|---|---|---|---|---|---|---|---|---|---|
| Margin | 3.42 | 1.14 | 1.91 | 1.26 | 1.58 | 1.53 | 1.62 | 1.78 | 1.61 |

Every sum is correct with margin ≥ 1.0, so I expect **100%** of the pairs (a, b). The sums most at risk are 4 and 7 (margin about 1.08): they would fail only if scoring perturbs the inputs, or if rounding to 6 decimals changes the logits.
