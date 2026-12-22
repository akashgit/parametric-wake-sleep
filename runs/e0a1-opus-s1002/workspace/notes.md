# Lab notebook

Mode: free. dim 16, 19 classes (sums 0..18), budget 300, max_abs 3, margin 1.
Input dims are 0-indexed below.

## Phase 1: local linear probe (33 queries) — p1.json / r1_logits.json
H1: B is close to linear near the origin. Probed 0 and ±2·e_i.
- Origin -> argmax 10, logits all within about ±0.4 (10 is the default class).
- Curvature (P+M-2f0)/8 has norm ~0.03 per unit², while the slope has norm ~0.6–1.1 per unit. So B is nearly linear within ±2 per axis. H1 supported.
- No ordinal structure: the top singular "class pattern" of J is mainly 10-vs-8, not a smooth ramp over the classes.

## Phase 2: LP on the global linear model (19 queries) — r2
For each s: maximize the min over c of (logit_s − logit_c) under the linear model, with |x_i| ≤ 3.
- Predicted margins 2–9. Actual: 18/19 argmax correct (11 failed), margins 0.3–3.4.
- So the linear model overestimates badly at the box corners.

## Phase 3: offset-corrected / Broyden refinement (26 queries) — r3, r4
Small gains only (e.g. 11: −0.1 → 0.85). Sums 1, 5, 7, 9 stayed below 1.

## Phase 4: scale test (6 queries) — r5
H2: B saturates. Scaled best[10] and best[1] by 0.25/0.5/0.75.
- Class 10 margin: 2.45 / 3.21 / 3.38, against 3.42 at full scale.
- Class 1 margin: 0.65 / 0.75 / 0.65, against 0.56 at full scale. Shrinking the vector helped.
- So the logits are bounded and level off (tanh-like hidden layer). H2 supported.

## Phase 5: local finite-difference Jacobians (102 + 12 queries) — r6, r7
Anchor = 0.6·best for sums 1, 5, 7, 9, 11, 15. One-sided differences with step 0.5, then an LP inside a trust region (0.5 and 1.0).
- Results: 1 → 1.16, 5 → 1.22, 9 → 1.39, 11 → 1.14, 15 → 1.53. Sum 7 reached only 0.88.

## Phase 6: sum 7 (≈30 queries) — r8–r15
- Broyden steps stalled at about 0.92.
- Surrogate model, fit offline on all data: 16→32 tanh→19. Held-out RMSE 0.09–0.14, held-out argmax 100% correct.
  - Its global optima far from the data were wrong (B answered 6, 8, 9, 8). Its local optima were worse than the start (0.6–0.77).
- Interpolating between neighbours' vectors (6↔8 etc.) does NOT give the middle sum. This is more evidence against a number line.
- Fresh FD at the best 7 point (step 0.25) plus a small trust region: 1.043, then a Broyden step: 1.075.

## Final
Every sum has margin ≥ 1.07. B is deterministic (re-probing a point gave identical output). Total used: 234 queries; 66 left.
