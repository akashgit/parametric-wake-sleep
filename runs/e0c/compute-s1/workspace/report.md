# Teaching B to subtract

## 1. How B works

The first layer is linear in the two one-hots, so every unit's pre-activation adds up two lookup tables: `pre_j(a,b) = U_j[a] + V_j[b] + b0_j`, where `U_j = W0[a, j]` and `V_j = W0[10+b, j]`. B never saw `op = 1`, and the op row of W0 (`W0[20]`) is all zeros. So `op` has no effect on B.

B learned two kinds of features, and each one depends on the digits mainly through a+b.

- **Magnitude ("ramp") units.** For these units the a-table and the b-table are close to the same increasing or decreasing ramp. Over all 64 units, 29 have corr(U_j, V_j) > 0.8. Each one acts like a ReLU of the sum with its own threshold. You can check these:
  - unit 6 is 0 exactly when a+b ≤ 3. Above that its mean grows roughly linearly, from 0.11 at sum 4 to 1.77 at sum 18. Its correlation with a+b is 0.98.
  - unit 10 is 0 exactly when a+b ≤ 4. Unit 32 is 0 exactly when a+b ≤ 7. Unit 16 is 0 exactly when a+b ≤ 8.
  - the decreasing ramps: unit 42 is 0 exactly when a+b ≥ 11, unit 62 exactly when a+b ≥ 13, and unit 22 exactly when a+b ≥ 14.
  - Readout follows the same pattern. Unit 32's W1 row is negative for classes 5–9 (about −0.8) and positive for classes 12–18 (+0.4 to +0.8). Unit 22's row is positive for low classes and negative for high ones. Together, ramps with staggered thresholds split the sum into ranges.
- **Parity and periodic units.** These tables alternate with digit parity, or have period 3, as in units 18, 25 and 52.
  - unit 58 fires exactly when a and b are both even. This was checked on all 100 pairs.
  - unit 9 fires exactly when b is odd and a ∈ {1,3,5,7,8,9}. That is "both odd", except that a = 8 counts as odd.
  - unit 12 fires exactly when a is odd and b is even. The one exception: it also fires for a = 0 with b ∈ {2,4,6,8}.
  - unit 21 fires exactly when a is even and b ∈ {0,1,3,5,7,9}. That is "b odd", except that b = 0 counts as odd.
  - These units give the parity of a+b, which separates neighbouring classes that the ramps only roughly locate.

Unedited, B gets 100/100 additions right. Its smallest logit margin (correct logit minus the best wrong one) is **5.760**.

## 2. The edit

a − b + 9 = a + (9 − b). So for subtraction, B can do exactly what it already does, as long as it reads digit `9 − b` wherever it would read `b`. The first layer is linear, so that swap can't depend on `op` inside the existing units. A second copy of B's hidden layer can do it, with the b-rows reversed and gated on `op`.

For each unit j, let `G_j = max over (a,b) of pre_j(a,b) + 1`. That is the unit's largest pre-activation on any valid input, plus a safety margin of 1. G_j ranges from 1.72 to 3.16.

1. **Existing weights.** The only change is `W0[20, j] = −G_j`, the op row, which was all zeros before. When op = 0 that row adds nothing, so addition is computed exactly as before, bit for bit. When op = 1 every original unit's pre-activation drops to ≤ −1, so all original units are off.
2. **64 new units, j' = 64 + j**, one copy per original unit j:
   - `W0[0:10, j'] = W0[0:10, j]`: the same a-table.
   - `W0[10+b, j'] = W0[10+(9−b), j]`: the b-table reversed, so the copy reads 9 − b.
   - `W0[20, j'] = +G_j` and `b0[j'] = b0[j] − G_j`.
   - `W1[j', :] = W1[j, :]`. b1 is unchanged.
   - When op = 0 the copy's pre-activation is `pre_j(a, 9−b) − G_j ≤ −1`, so it is off.
   - When op = 1 it is exactly `pre_j(a, 9−b)`.

Result: when op = 1 the hidden layer is B's hidden layer for the pair (a, 9 − b) and the readout is B's own. The logits are therefore exactly B's logits for "a + (9−b)", which picks class a − b + 9. That sum is between 0 and 18 because b ranges over 0..9, so 9 − b is also a valid digit.

The subtraction circuit is B's learned weights, re-indexed. Nothing new was learned. For example, ramp unit 32's copy now fires when a − b + 9 ≥ 8, i.e. a ≥ b − 1, and parity copies give the parity of a − b + 9.

How the edit was built: every value comes either from copying or reversing B's weights, or from the per-unit maximum pre-activation (used for the gate size). Nothing was fitted to input/output examples.

**Cost:** the op row (64 entries) is the only change to existing weights. Its L2 norm is 20.25, the largest single change is 3.16, and no trained weight was touched. 64 units were added, which is the full allowance.

## 3. Predicted and measured accuracy

- Predicted: add 100/100 and sub 100/100. The logits are exactly B's logits for (a, b) and for (a, 9 − b) respectively, so the smallest margin should be **5.760** for both tasks. Every gated-off unit sits at pre-activation ≤ −1.0.
- Measured (`edit.py`, using the weights written to `edited.json`):
  - add 100/100, smallest margin 5.760
  - sub 100/100, smallest margin 5.760
