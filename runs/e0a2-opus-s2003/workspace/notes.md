# Lab notebook — talking to B

Mode: **separable**, dim 32, 10 digits, 19 classes, budget 1000, max_abs 3.0 (probe rejects any entry > 3), margin 0.
Because pairwise sums (incl. a=a) must be probe-able (|z|<=3), I constrain |embed| <= 1.5.

## Phase 1 — local structure at origin (65 queries)
- f(0): argmax 7, logits all within ±0.3 (≈ output bias b2).
- ±1.5·e_i for all 32 axes (64 q). Finite-difference Jacobian J (19x32): full rank, singular values 1.57 … 0.16.
  Even part (f(x)+f(-x))/2 - f0 has mean |.| 0.007 vs odd part 0.196 → B is **almost exactly odd around f0** near origin
  (consistent with tanh-like hidden units with ~zero biases).
- Class rows of J show no ordinal structure (corr of adjacent classes ≈ 0). No "number line" visible.

## Phase 2 — saturation (6 + 6 + 10 queries)
- Along w = J^T(k-9) (direction most correlated with class index): t·w, t=±1,±2,±3.
  -w → class 7, +w → class 17 for all t; logits saturate: class-7 logit 1.66, 2.18, 2.41 (fits a·t/sqrt(t²+1.45)).
  Only two classes visited → no line through the classes along this direction.
- Random box vectors: logits never exceed ~2.5. B is low-confidence everywhere seen.
- Scale / shift test (u, 2u, 3u, u±1): not scale-invariant and not shift-invariant (so no LayerNorm in front);
  the logit profile keeps its shape along rays and grows sub-linearly → saturating activation.

## Phase 3 — linear-model design (19 queries) — FAILED
- LP on f0 + J z for a line embed[i]=c+i·d: max margin only 0.007–0.015 even under the linear model.
- Probed the 19 sums: only 3/19 correct; classes 8/9 dominate. Large-norm sums are far outside the linear regime.

## Phase 4 — global surrogate (200 random + 55 design queries)
- 200 random probes in box (scaled uniform). tanh-MLP surrogate: test RMSE ~0.22 (logit std 0.57); tanh beats ReLU/GELU
  (supports saturating activation). 2-layer tanh 128 best (0.18).
- Designed free embeddings on a 5-model ensemble (|e|<=1.5) → predicted ~78% but actual **9/55 (16%)**;
  predicted and actual margins uncorrelated (optimizer exploited surrogate error).

## Phase 5 — low-dimensional subspace design
Hypothesis: if the embedding lives in a 4-D affine subspace, all 55 sums lie in a 4-D slice of B that I can sample densely
and model accurately, instead of modeling B on all of R^32.

- s1: rank-4 design from global surrogate. Probed 55 design sums (14/55 correct, but argmax now clearly trends with the
  sum) + 120 random points in the slice. **A local 2-layer tanh model on the 4-D slice coordinates has 5-fold CV RMSE 0.023**
  (logit std 0.37) → confirmed: B is very smooth and easy to model in a low-dimensional slice.
- But in this slice classes 8, 16, 17 never win → best predicted ~35%. The slice is too poor.
- s3: added 2 directions (global surrogate picks them, orthogonal to the old slice, same base point c so old data stays in the slice).
  55 design + 120 random → design 22/55. 6-D local model CV RMSE 0.024.
- s4: optimized in the 6-D slice: predicted 30, actual **26/55** (89% agreement on which pairs pass).
- s5: extended to 8-D (55 design + 70 random): design itself **31/55 (53/100 ordered pairs)**.
- s6: optimized in 8-D local model: predicted 37, actual 30/55 (the model is optimistic by about 10 pp).
- s7: refit with all 585 slice points, optimized starting from s5 with digit 0 frozen (so pair (0,0) is already verified),
  trust region 1.0 sd from data. Probed remaining 54 sums: **33/55 unique, 60/100 ordered pairs**. Budget now 0.
- Submitted s7.

Per-sum verified accuracy (ordered pairs): 0:1/1 1:2/2 2:2/3 3:2/4 4:3/5 5:4/6 6:2/7 7:4/8 8:6/9 9:6/10 10:9/9
11:0/8 12:3/7 13:6/6 14:2/5 15:2/4 16:3/3 17:2/2 18:1/1. Errors are mostly near misses (off by 1–4), e.g. (1,1)→3, (4,4)→10, (7,7)→13.
