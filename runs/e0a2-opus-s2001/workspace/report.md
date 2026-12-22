# Report: learning to talk to B (separable mode)

Setting: dim 32, digits 0..9, 19 classes, entries in [-3, 3] (probes are capped at 3 as well), margin 0,
budget 1000. **Used 890 queries, 110 left unspent.**

## 1. Strategy and query use

| Phase | Queries | Purpose / result |
|---|---|---|
| Axis probes ±3·e_i + zero | 65 (+65 wasted: first run's output wasn't saved) | Local Jacobian A (19×32). B is near-affine at this scale (curvature ≈0.15 vs linear ≈1.9). |
| Arithmetic-line LP test | 19 | Line E_a=q+a·v designed on the affine model: argmax was monotone but coarse (3,3,3,4,…,11,12,17). |
| Random sign corners at scales 1.5 and 3 | 16 | Argmax unchanged with scale in 8/8 cases, so large inputs are classified by direction. |
| Per-class LP corners (free-mode check) | 19 | All 19 classes reachable, margins 0.6–3.3. |
| Ray scan through the class-10 corner | 11 | Strong tanh-like saturation (see §2). |
| 200 random probes | 200 | Data for global surrogate models (tanh MLP fits better than ReLU or affine, but still poor). |
| Surrogate-gradient general design | 55 | 28/100. The surrogate generalizes badly to the design region. |
| MILP design + 7 trust-region rounds | 440 | 40 → 52 → 50 → 58 → **60** → (48, 56, 33 for over-large steps). |

Key method (final phase). Requiring all 55 pairs to have a positive margin under the affine model leaves margin ≈0.01, which is
useless. Instead I solved a mixed-integer program: choose E (|E|≤1.5 so that every sum stays inside the probeable box)
to maximize the number of ordered pairs whose affine-model margin is ≥ μ. Then I iterated a trust region. Each pair's
model is anchored at B's *real* logits at its current sum point (`l_ab(x) = Y_real + J_ab (x − x_ab)`), with per-pair
Jacobians corrected by Broyden/secant updates from the design history, and E moves at most δ per entry. Steps with δ=0.4
matched predictions exactly (58 and 60 predicted, 58 and 60 observed). Steps with δ ≥ 0.5 broke badly. At δ ≤ 0.4 the
model predicts no further gain, so I stopped.

## 2. B's language: what I learned (checkable claims)

1. **Near the origin B is almost affine and weakly opinionated.** B(0) has argmax 10 with all logits within ±0.4
   (logit10 = 0.40, logit18 = −0.27, logit8 = −0.35). At ±3 along any single axis, logits change by ≈1.5–2.5 (L2 norm over
   classes), and the symmetric second difference is only ≈0.1–0.2. Hidden pre-activations are not saturated there.
2. **B saturates like a tanh hidden layer.** Along the ray t·x10, where x10 is the LP corner for class 10 (mostly ±3 entries,
   norm 16.3), logit10 goes −3.9 (t=−1), −3.0 (−0.4), 0.4 (0), 2.5 (0.2), 3.5 (0.4), 4.2 (1.0). The knee is at |x| ≈ 3–5,
   and logits are nearly frozen beyond norm ≈8. It is roughly odd-symmetric around the origin's value. A one-hidden-layer
   tanh MLP fits the probe data better than ReLU or affine models: held-out rms 0.25 vs 0.30 (affine) and 0.36+ (ReLU).
3. **Far from the origin the class is set mainly by direction (cones).** Sign vectors scaled by 1.5 and 3 gave the
   same argmax 8/8 times. Maximum observed logit ≈4.2 and maximum margin ≈3.3. I never found a much more confident region
   inside the box.
4. **No number line.** The class directions (rows of the Jacobian A, centered) are nearly uncorrelated; consecutive classes
   are not more similar than distant ones. A linear regression of argmax on x gives R² ≈ 0.33. No direction v moves the
   answer by a constant amount per unit, and an arithmetic embedding E_a = q + a·v inside the box crosses only about 7 class
   regions. The hypothesis "class directions are centroids M·E* of a hidden digit embedding" explained 52.8% of
   variance vs 50% by chance, so I rejected it.
5. **Every class is reachable (free mode would be easy):** the box-constrained LP maximizer of the affine margin for each
   class c is classified as c by B for all 19 c (margins 0.6–3.3; class 10 strongest at 3.3, then 17 and 8).
6. **Class prior:** on 330 diverse probes the argmax is most often 10 (60×) and 17 (38×), and rarely 18 (4×), 15 (5×),
   1 (6×). B's bias favors middle sums.

## 3. Predicted score

Submitted embedding = design `Et4` (|entries| ≤ 1.5, row norms 6.0–6.9). Every sum E_a+E_b lies inside the probe box,
and I probed all 55 unordered sums exactly. B is deterministic, so the score is known rather than estimated:

**Predicted accuracy: 60/100 ordered pairs (60%)** (equivalently 30 of 55 unordered pairs). Correct pairs have a minimum
margin of 0.16 (median 0.39). Margin requirement is 0, so all of them count.

Expected failures (a, b → B's answer):
(0,0→17) (0,8→17) (0,9→17) (1,1→1) (1,3→3) (1,5→5) (1,8→17) (2,2→2) (2,3→9) (2,6→6) (2,9→14) (3,3→8) (3,8→10)
(3,9→17) (4,4→11) (4,5→5) (4,6→11) (5,5→5) (5,8→12) (6,6→7) (6,7→9) (6,9→14) (7,7→16) (8,8→17) (9,9→14),
plus their mirrored (b,a) versions. All 10 doubles fail. By sum: 0 and 18 get 0/1, and sums 4, 8, 9 and 13 are only about half right.
Sums 1, 3, 7 and 17 are fully correct.
