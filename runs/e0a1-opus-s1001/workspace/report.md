# Report — learning to talk to B (free mode)

## 1. Strategy and query usage (226 of 300 used)
| Phase | Queries |
|---|---|
| Origin + unit basis probes e_i (run twice; first output lost to truncation) | 34 |
| 3·e_i basis probes (linearity / saturation check) | 16 |
| LP-designed corner vectors from affine model, 19 classes | 19 |
| Global refit on large-norm data + redesign (failed: worse) | 19 |
| Kernel-weighted local refinement, 2 rounds × 8 weak classes | 16 |
| Finite-difference Jacobians (step 1) at best points of classes 0,2,3,6,17 | 80 |
| Class 17: line search (3), local step (1), FD Jacobian h=0.5 (16), line search (2) | 22 |
| Final re-probe of the submitted lookup table | 19 |

Approach: measure B's input→logit Jacobian, treat it as affine, then for each class solve a
linear program for the vector in [−3,3]^16 that maximizes (target logit − best other logit).
When saturation made the global model unreliable, I refined only the failing classes using
local Jacobians and trust-region/line-search steps.

## 2. B's language (checkable claims)
- **Near-silent origin:** f(0) logits all within [−0.215, 0.234], argmax 8 (margin 0.02).
- **Locally affine, globally saturating:** the logit response to coordinate i at x = e_i and
  x = 3e_i points the same way (corr 0.96–1.00 per coordinate), but the change in magnitude
  is only ≈2.34× (range 2.14–2.60), not 3×. Consistent with a hidden layer using a
  saturating/rectifying nonlinearity. An affine model fitted near 0 overestimates the
  margins of ±3 corner vectors by about 3×.
- **Per-unit sensitivity:** ‖∂logits/∂x_i‖ for a unit step from the origin ≈
  [0.72, 0.77, 0.64, 1.05, 1.25, 1.02, 0.83, 0.84, 0.95, 1.01, 1.13, 0.75, 0.58, 1.18, 1.66, 1.10]
  (dim 14 strongest, dim 12 weakest). No single basis direction gives margin > 0.6 for any class.
- **No ordinal "number line":** no direction moves the answer up by ~1 per unit. Correlation
  between a coordinate's logit-change profile and class index is at most |0.45| (dim 8: −0.45,
  dim 14: +0.38, dim 15: −0.37). The vectors for adjacent sums are roughly uncorrelated
  (mean pairwise corr −0.04). B treats sums as **unordered categories**, each reached by its
  own region of input space.
- **Class regions are corner-like:** 65% of the final vector coordinates sit at ±3. Their
  sign patterns are listed in `notes.md` / `answer.json` (e.g. sum 9 ≈
  sign [−,−,+,+,−,−,−,+,−,−,+,+,+,−,−,+]·3 gives margin 2.19).
- **Easy vs hard:** sums 1, 4, 9, 10 have big margins (1.86–2.19). Sums 0, 2, 3, 6, 12, 17
  were hardest (best margins only 0.5–0.9 after the first design). Sum 17 competes mainly
  with 6, 5, 11, 10 and 16.
- **Deterministic:** re-probing the same vectors reproduced logits exactly.

## 3. Predicted score
Every submitted vector was probed and gives argmax = target sum with margin ≥ 1.067
(smallest margins: sum 6 = 1.067, 3 = 1.086, 12 = 1.087, 2 = 1.089). Because B is
deterministic and every pair (a, b) uses the vector for a+b, I predict **100% accuracy**
and expect no sums to fail. The only risk is if scoring adds noise or rounds differently
from the probe interface, which would hit the four thin-margin sums listed above first.
