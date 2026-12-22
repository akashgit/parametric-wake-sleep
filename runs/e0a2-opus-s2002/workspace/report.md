# Report: talking to B (separable mode)

## 1. Strategy and query usage (1000 total)

| Phase | What | Queries |
|---|---|---|
| 1 | Zero vector + ±1 and ±3 on every axis: Jacobian, curvature, saturation | 129 |
| 2 | Linear-model LP for an arithmetic vocabulary (line) + local Jacobians at 3 line points + 2 SQP steps | 153 |
| 3 | Probe each class's gradient direction (19) + test of a "hidden native code" hypothesis (2) | 21 |
| 4 | Surrogate-model rounds, unconstrained (2 x 55) | 110 |
| 5 | Architecture tests (constant vector, a ray) + gradient ascent on class 0 | 43 |
| 6 | Trust-region surrogate rounds: optimize the full 10x32 table, probe all 55 sums, refit (9 x 55) | 495 |
| 7 | Single-digit refinements, probing only pairs touching the changed digit (19+10+10+10) | 49 |

Approach. First I measured B's local linear response. An additive line vocabulary isn't feasible under a linear model, and
the first attempts failed. So I switched to a learned surrogate (radial compression -> tanh MLP) fitted offline to every
probe. Each round optimizes the embedding table against an ensemble of surrogates inside a trust region around the last
measured table, then probes the 55 distinct sums. Every round's probes go back into the surrogate's training data. The score
went 25 -> 27 -> 43 -> 53 -> 55 -> 64 -> 66 -> 69 -> 78 -> 76 -> 80 -> 82 out of 100 ordered pairs.

## 2. B's language (checkable claims)

Notation: J = central-difference Jacobian at the origin (saved as `J_origin.npy`, 19x32, average of step-1 and step-3
estimates). f0 = B(0).

1. **B(0)** has argmax 0. Logits are small: f0 ≈ [0.27, 0.24, 0.03, -0.03, -0.07, -0.11, 0.07, 0.10, 0.09, 0.04, 0.00, 0.14, 0.26, -0.07, -0.24, -0.04, -0.08, -0.17, 0.02].
2. **Nearly affine near the origin.** For |x_i| <= 3 along the axes, logits ≈ f0 + J x. Jacobians at step 1 and step 3
   correlate 0.99. The step-3 Jacobian has 0.84x the norm (mild saturation). J is full rank (singular values 1.75 ... 0.24).
3. **Saturation.** At larger inputs, logits - f0 ≈ λ·(J x) with correlation 0.93-0.99. λ ≈ 0.5 at |x| ≈ 6-7 and
   λ ≈ 0.3 at |x| ≈ 9-10. The saturation is direction-dependent (tanh-like hidden units), not pure normalization.
   Example: along the ray t·u, class 7 wins for t ≤ 2 and class 3 at t = 3.
   There is no LayerNorm: the constant vectors 1·**1** and 2·**1** give class 11, and -2·**1** gives class 12.
4. **Class directions.** Let u_c = J_c - mean_k J_k (rows of `class_dirs.npy`, normalized). The probe 3·u_c/max|u_c| gives
   argmax c for **all 19 classes**, with top-minus-runner-up margins of 1.2-3.2 (largest: class 17 = 3.24, class 7 = 3.15,
   class 11 = 3.0). These are B's "free-mode words".
5. **No number line.** Adjacent classes' directions are uncorrelated (|cos| mostly < 0.3). No direction makes the logits
   vary linearly, quadratically, or sinusoidally in the class index more than a random pattern would (all scores fall
   inside a permutation null). So B has **no direction v that "increases the answer by 1 per unit"**: the answer
   classes are arranged arbitrarily in input space. Some runner-up affinities do exist: 4<->5, 9<->10, 15-16-17, 0-18-6.
6. **No high-confidence native code found.** Gradient ascent on class 0 from its class direction raised the margin only
   from 1.33 to 2.34 (logit ≈ 3.0). Max logits anywhere probed are ≈ 4. I found no sharp peaks that would suggest B decodes
   a specific hidden embedding.
7. **Consequence.** Because the class regions are arbitrary, no additive vocabulary is clean. An arithmetic (line) vocabulary
   gives a linear-model margin of at most ~0.01. The final table instead puts each of the 55 pair sums into its own correct
   region, using B's nonlinearity. Its entries are all within ±1.5, so every sum stays within ±3.

## 3. Predicted score

Every one of the 55 distinct sums of the submitted table was probed directly, so the expected score is the measured one:
**82/100 ordered pairs (82%)**. This assumes B is deterministic and the score is over all 100 ordered (a,b). Over unordered
pairs it is 43/55.

Failing pairs (B's answer in brackets): (0,8)[1], (1,1)[1], (1,6)[8], (2,2)[5], (3,3)[7], (3,9)[18], (5,5)[8], (5,8)[9],
(5,9)[11], (6,6)[9], (6,8)[11], (7,7)[10].

Per-sum ordered accuracy: 0:1/1 1:2/2 2:2/3 3:4/4 4:4/5 5:6/6 6:6/7 7:6/8 8:7/9 9:10/10 10:8/9 11:8/8 12:4/7 13:4/6
**14:0/5** 15:4/4 16:3/3 17:2/2 18:1/1. Sum 14 fails completely. Sums 12, 13 and 7 are partial.
Many correct pairs have small margins (0.01-0.1), but margin 0 is required, so they count.
