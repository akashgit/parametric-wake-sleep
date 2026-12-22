# Report: teaching B to add (separable mode)

## 1. Strategy and query use (1000 total)

| Phase | Queries | What |
|---|---|---|
| Origin + axis Jacobian | 65 | f(0); ±1.5·e_i for all 32 axes → finite-difference Jacobian J, oddness test |
| Saturation / invariance tests | 22 | rays along the "class-index" direction w, random box points, scale/shift tests |
| Linear-model line design | 19 | LP on f0 + J z for embed[i] = c + i·d. Failed (3/19) |
| Global random sample | 200 | data for a global tanh-MLP surrogate |
| Global surrogate design | 55 | 9/55: optimizer exploited surrogate error |
| 4-D slice (s1) | 175 | 55 design sums + 120 random points in a 4-D affine slice |
| 6-D slice (s3, s4) | 230 | +2 directions: 175 sampled, then 55 to verify the optimized design (26/55) |
| 8-D slice (s5, s6) | 180 | +2 directions: 125 sampled (s5 design 31/55), 55 to verify s6 (30/55) |
| Final design (s7) | 54 | verified 54 of the 55 sums; pair (0,0) was already known because digit 0 was frozen |

The key idea: B is too nonlinear across the full 32-D box for a global model to be trusted under optimization (predicted
and real margins had correlation ≈ 0). So I restricted the vocabulary to a low-dimensional affine subspace
`embed[i] = c + Q α_i` (Q is 32×k orthonormal, k = 4 → 6 → 8). All 55 pair sums then lie in the k-D slice `2c + Q β`.
I sampled B densely in that slice, fitted a small local model on β, and optimized α on it, with a trust region that
keeps sums near sampled data. I grew the slice whenever a slice was missing classes. All probes were batches designed
from these models; there was no optimizer calling B.

## 2. B's language (checkable claims)

- **Bias:** f(0) = output bias ≈ [-0.141, 0.055, -0.043, -0.049, 0.15, -0.007, 0.001, 0.274, 0.157, -0.142, -0.019,
  -0.057, -0.022, -0.02, 0.139, -0.014, 0.11, 0.111, -0.015]; argmax 7.
- **Nearly odd around the bias:** for x = ±1.5·e_i, mean |(f(x)+f(−x))/2 − f(0)| = 0.007, versus a mean odd part of 0.196.
  At norm ~8 the even part is still only ~6% of the odd part. This implies saturating (tanh-like) hidden units with
  near-zero hidden biases.
- **Linear near the origin:** J = ∂logits/∂x (19×32, saved in `lab/J.npy`) has full rank 19, with singular values from 1.57
  down to 0.16. The class rows of J are essentially uncorrelated, and adjacent classes are no more similar than distant ones
  (mean correlation 0.015). **B has no built-in number line.**
- **Saturation:** the logit profile keeps its shape along rays and grows sub-linearly. Along w = J^T(k−9)/‖·‖_∞,
  t·w gives class 17 for t > 0 and class 7 for t < 0. The class-7 logit is 0.27, 1.66, 2.18, 2.41 at t = 0, −1, −2, −3,
  which fits ≈ 2.6·t/√(t²+1.45). Logits never exceeded ~2.5 anywhere I probed, so B is low-confidence everywhere.
- **No input normalization:** f(u), f(2u), f(3u) and f(u±1) all differ, so B is neither scale- nor shift-invariant.
- **Tanh fits better than ReLU or GELU:** on held-out random points, tanh surrogates fit better than ReLU/GELU ones
  (RMSE 0.22 vs 0.34). A 2-hidden-layer tanh MLP was the best global fit (0.18).
- **Smooth in low-dimensional slices:** within the final 8-D slice (base `lab/final_c.npy`, basis `lab/final_Q.npy`), a
  2-layer tanh model on slice coordinates predicts B's logits with CV RMSE 0.026, against a logit std of 0.37.
- **Final vocabulary:** `answer.json` / `lab/s7.json`, all entries within ±1.5 so that every pair sum stays within the
  ±3 probe range. Every embedding lies in the 8-D affine subspace c + span(Q).

## 3. Predicted score

I measured all 55 unordered pair sums of the submitted vocabulary directly on B. That is every pair the scorer uses,
assuming B is deterministic and the scorer feeds it the same sums.
**33/55 unordered pairs correct, which is 60/100 ordered pairs. Predicted accuracy: 0.60.**

Per sum (ordered pairs correct / total): 0:1/1, 1:2/2, 2:2/3, 3:2/4, 4:3/5, 5:4/6, 6:2/7, 7:4/8, 8:6/9, 9:6/10,
10:9/9, 11:**0/8**, 12:3/7, 13:6/6, 14:2/5, 15:2/4, 16:3/3, 17:2/2, 18:1/1.

Failing pairs (and B's answer): (0,3)→2, (0,6)→8, (0,7)→11, (1,1)→3, (1,3)→3, (1,5)→4, (2,3)→6, (2,5)→4, (2,7)→10,
(2,9)→10, (3,3)→9, (3,5)→9, (3,6)→13, (3,8)→13, (3,9)→10, (4,4)→10, (4,7)→14, (4,8)→9, (5,6)→13, (6,8)→15,
(7,7)→13, (7,8)→13. Sum 11 fails for every pair.

Caveat: some correct pairs win by a very small gap (smallest 0.001, median 0.058). The margin is 0, so they count, but
only if B is deterministic.
