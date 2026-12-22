# Report: learning to talk to B (separable mode)

## 1. Strategy and query use (1077 of 3000 used)
| Phase | Queries |
|---|---|
| Structure probing: origin, ±2 axes, line through the origin, scale/mean-shift, additivity, class directions, local-Jacobian ascent test | 208 |
| Random cube dataset (uniform, scales 1/2/3) to train surrogates | 400 |
| Affine vocabulary `embed[a] = x0/2 + a·v`: local-LP steps, surrogate line design, 12-direction finite-difference Newton | 304 |
| General vocabulary designed on a tanh-MLP surrogate ensemble, verified on all 55 distinct sums (3 rounds × 55) | 165 |

The approach went in stages. First I characterised B with designed probes. Then I tried the "number line" vocabulary (affine embeddings), which failed. Finally I fitted an ensemble of four tanh-MLP surrogates to every probe so far and optimised a free 10×32 vocabulary against the whole ensemble, keeping all embed entries in [-1.5, 1.5]. That keeps every sum inside the probeable cube, so all 55 distinct sums could be checked exactly on B. I retrained the surrogates with the verification data and re-optimised once.

## 2. B's language (checkable claims)
- **Origin:** B(0) gives class 10 with weak logits (range ≈0.75; logit_10 = 0.40).
- **Near-linear core:** for |x|∞ ≤ 1, an affine fit explains the logits to rms 0.056. The Jacobian at 0 has Frobenius norm ≈3.4–3.9 and its singular values decay slowly (no low-rank bottleneck visible). The curvature at radius 2 is small (≈3% of the linear term).
- **No ordinal structure in the linear readout:** rows of the Jacobian for adjacent classes are uncorrelated (mean correlation −0.13 at lag 1). So no single input direction raises the answer by about 1 per unit. An affine number-line vocabulary can reach a margin of only ≈0.007 under the linear model, and in practice got ≤35% of pairs.
- **Saturation:** along a ray, B(x) ≈ b + α(|x|)·W·x, with α ≈ 1.1 (|x|<3), 0.94 (3–6), 0.66 (6–9), 0.51 (9–12), 0.36 (>12). The non-radial residual grows to 33–55% of the effect at |x| > 6. Smooth, tanh-like, no ReLU kinks: a tanh surrogate fits better than a ReLU one.
- **Not invariant** to scale or to adding a constant to all coordinates. Clearly **non-additive** across coordinates: disjoint-support interaction rms ≈0.35 against an effect of ≈0.75.
- **Every class is reachable:** moving along d_c = W_c − mean(W_other) (W = linear fit on |x|<4 data) to L2 norm 3–8 gives argmax c for all 19 classes, with top-2 gaps of 0.7–2.9. Confidence never exceeded a gap of ≈3.3 anywhere I looked.
- **The working vocabulary (answer.json)** is high-dimensional, not a line. The rows have norm ≈6–6.8 and 36% of entries sit at ±1.5. The centered table has rank 9 with singular values 8.9…3.9 (spread over 9 dimensions). Consecutive digit steps e[a+1]−e[a] are *anti*-correlated (cos ≈ −0.4 to −0.6). Sum points have norm ≈8–14, which is the regime where B's nonlinearity is strong. B composes these words into sums through that nonlinear regime, not through its near-linear core.

## 3. Predicted score
I probed all 55 distinct sums embed[a]+embed[b] for the submitted table: **100/100 ordered pairs correct**, with min top-1 − runner-up margin 0.02 and median 0.39. The required margin is 0, so I expect **100%**. The weakest pairs have margin ~0.02. Tiny float32 → float64 rounding (~1e-7) can't flip them, so I expect no failures.
