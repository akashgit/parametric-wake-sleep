# Lab notebook — talking to B

Mode: separable, dim 32, 10 digits, 19 classes, |entry| <= 3 (probes also capped at 3), margin 0, budget 1000.

## Phase 1: axis probes (r1, 65 q; +65 wasted on an unsaved first run => 130 q)
- zero vector + ±3 e_i. Zero -> argmax 10, logits tiny (|l|<0.4).
- Curvature (second diff) ~0.15 vs linear part ~1.9 at scale 3: locally near-affine.
- Jacobian rows A[c] (class directions) are near-random: no ordinal/number-line structure,
  consecutive classes not correlated. SVD of A has no gap.

## Phase 2: linear-model designs
- H: B ≈ affine -> LP for arithmetic line E_a = q + a v maximizing margin. Model margin only ~0.01-0.03.
- Probe of line (r2, 19 q): argmax monotone but coarse (3,3,3,4,4,4,4,9,9,11,...,17). Failed.
- Free-mode check (r4, 19 q): LP per class within box -> all 19 classes hit with margins 0.6-3.3.
  (Free mode would be trivial; class regions exist for every sum.)
- Random ±3 sign corners vs ±1.5 (r3, 16 q): same argmax at both scales -> roughly direction-determined.

## Phase 3: nonlinearity
- Ray through class-10 corner (r5, 11 q): logit_10 = -3.9 ... 0.4 ... 4.2, tanh-like saturation with knee
  at |t|~0.3 (norm ~5). B is strongly saturating: H = one tanh hidden layer.
- 200 random probes (r6), norms 0.5-14, clipped to box. Fit tanh MLP (H=64, wd=1e-2): test rms 0.25
  (affine 0.30, relu worse). tanh > relu supports saturating hidden layer.
- Arithmetic line on surrogate: a straight line in the box only crosses ~7 regions (regions are big
  saturated cones). Arithmetic design infeasible in-box.
- Hypothesis "A rows = class centroids of a secret E* (M·E)": rejected (52.8% var vs 50% chance).

## Phase 4: general embedding (non-arithmetic) designed on surrogate ensemble
- Round 1 (r8, 55 q): surrogate predicted ~16-21/55, real 15/55 (28/100 ordered). Errors mostly off-by-1/2.
- Surrogate MLP trained without r8 predicts r8 argmax only 35%: global modeling of B is too poor.
  Gradient design on surrogate gets stuck in local optima (~30/100).

## Phase 5: combinatorial (MILP) design, then trust region with per-pair anchoring
- H: big affine-model margins are reliable (all 19 LP corners hit). Instead of all-55 tiny margins,
  MILP: maximize #ordered pairs with affine margin >= mu (binary z per pair, big-M), |E|<=1.5, |sum|<=3.
  mu=0.5 -> model 61/100; tanh surrogates agree (58-61). Real (rd_m1): 40/100.
- Trust region: anchor each pair's model at B's real logits at its current sum point:
  l_ab(x) = Yreal_ab + J_ab (x - x_ab); MILP with |dE|<=delta.
  * t1 (J=A, mu .3, d .5): 52.  t2 (same): 50 (lost pairs had margins <0.6).
  * Per-pair Broyden J updates: t3 (mu .5, d .4): 58 (pred 58).  t4: 60 (pred 60). <- BEST
  * x1 (d .8): 48.  Per-pair ridge-LS secant J: y2 (mu .4, d .6): 56 (pred 64).  z5 (mu .15, d .5): 33 (pred 65).
  * At d<=0.4 the model predicts no further gain: Et4 is a local optimum under the model.
- Lesson: the local model is accurate for steps |dE|_inf <= 0.4 and falls apart beyond ~0.5.
- Final: Et4, 60/100 ordered pairs, verified exactly (all sums inside probe box, B deterministic).
  All 10 doubles (a,a) fail; min margin of correct pairs 0.16.
