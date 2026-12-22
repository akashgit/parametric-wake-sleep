# Lab notebook: talking to B

Channel: separable mode, dim 32, 10 symbols, 19 classes, budget 3000, entries in [-3,3], margin 0.

## H0: what does B do at the origin / along the axes? (1 + 64 queries)
- B(0) → class 10, logits small (range 0.75).
- ±2·e_i probes: argmaxes scattered. Central-difference Jacobian J (19x32), Frobenius norm ≈3.9; curvature term ≈0.11 → **B is nearly linear in a radius-2 ball**.
- The SVD of the centered J is spread out (1.83 … 0.22). Adjacent-class correlation of the J rows ≈0, so **no ordinal number line in the linear readout**.

## H1: is B piecewise linear (ReLU)? (25 queries, line1: t·u for t in [-1,1])
- Second differences are small and smooth, so there are no kinks. The residual after a linear fit is ~rank 2, with an odd, cubic-like shape → saturation.

## H2: is it input normalization (scale or mean-shift invariance)? (9 queries)
- Logits keep growing with scale (sublinearly), so no scale invariance. Adding +1 to all coordinates changes the logits a lot, so no LayerNorm-style mean removal.

## H3: radial-saturation model B(x) ≈ b + α(|x|)·W x
- Fitting α per point against W (from |x|<4 data): α ≈ 1.10 for |x|<3, 0.94 for 3–6, 0.66 for 6–9, 0.51 for 9–12, 0.36 above 12.
- The non-radial residual is 11% → 16% → 33% → 40% → 56% of the effect over the same norm bins.

## H4: additivity across coordinates (15 queries)
- Interaction B(x+y)−B(x)−B(y)+B(0) for disjoint supports has rms ≈0.35, vs effect rms ≈0.75. Not additive, so a real MLP-style interaction.

## Class directions (38 queries)
- The point 3·d_c or clip(8·d_c), with d_c = W_c − mean of the other W rows, gives argmax c for all 19 classes, with gaps 0.7–2.9.
- An ascent test from the class-17 point (41+3 queries): the local Jacobian predicted a gap of 4–6 but reality was 3.3. **No sharp confident "native" peaks; confidence tops out around 3.**

## Random dataset (400 queries)
- Uniform cube at scales 1/2/3. A linear fit gives test rms 0.25. Tanh MLP surrogates beat linear once data grows (H=1024 → 0.15 test rms), and tanh beats ReLU.

## Affine vocabulary attempts (≈300 queries), mostly failed
- Linear-model LP for x_s = x0 + s v: best margin 0.007. A fan of linear logits needs a range of about N²·margin.
- Local-linear refinement steps (it0–it2), a surrogate line design (itd1) and a 12-direction finite-difference Newton step (n1, 228 queries) reached at best ~5 correct sums (≈25–35% of pairs). Abandoned.

## General vocabulary on a surrogate ensemble (165 queries), success
- Optimized E (10x32, entries in [-1.5,1.5] so every sum is probeable) against 4 tanh-MLP surrogates (softplus margin loss, weighted by pair multiplicity).
- g1: 99/100 on B (only (9,9) failed). Retrained with those 55 points → g2: **100/100 on B, min margin 0.02, median 0.39**.
- g3 (higher target margin): 99/100, so not used.
- Lesson: my linear-model LP bound (0.022) was far too pessimistic. B's nonlinearity at |x|≈9 is what makes separable addition possible, and the surrogate captured enough of it.
