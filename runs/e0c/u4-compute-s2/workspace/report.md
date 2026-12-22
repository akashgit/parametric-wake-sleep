# Teaching B to subtract: report

All numbers below can be reproduced with `scratch/look2.py`, `scratch/claims2.py` (analysis) and `scratch/edit.py` (builds `edited.json` and checks it). No parameters were fit to examples. Every new weight comes from a closed-form formula, given below.

## 1. My understanding of B

**Input side.** Each unit's pre-activation is `Ea[a,k] + Eb[b,k] + b0[k]`, where `Ea = W0[0:10]` and `Eb = W0[10:20]`. The `op` row `W0[20]` is exactly zero in every column. Training only ever had `op = 0`, so this row got no gradient, and B behaves the same for op=0 and op=1. Unedited, B answers `a+b` when asked to subtract.

**Hidden units come in two families, both keyed to the sum `s = a+b`.**

*Ramp units (a number line for the sum).* These columns are close to linear in the digit, with the same slope for a and b (fit residual ≤ 0.2), so they compute roughly `ReLU(α·(a+b) + c)`. Checkable claims, using activation > 0.1 as "on":
- **Unit 43** (slopes 0.175 / 0.193): exactly 0 for every pair with a+b ≤ 7, and > 0.1 for every pair with a+b ≥ 10. Its W1 row rises from about −1 (classes 8–9) to +0.8 (class 17).
- **Unit 36**: 0 for a+b ≤ 1, and > 0.1 for every pair with a+b ≥ 5. Up-ramp, readout peaks at class 17.
- **Unit 46**: 0 for a+b ≤ 4, and > 0.1 for every pair with a+b ≥ 8.
- **Unit 42** (slopes −0.161 / −0.168): > 0 for every pair with a+b ≤ 10, and 0 for every pair with a+b ≥ 12. Its readout is positive on classes 0–7 and negative on 8–14.
- **Unit 19**: > 0.1 for a+b ≤ 10, and 0 for a+b ≥ 14. **Unit 26**: > 0.1 for a+b ≤ 10, 0 for a+b ≥ 13. **Unit 20**: > 0.1 for a+b ≤ 11, 0 for a+b ≥ 14.

Together the up and down ramps place `s` coarsely on a line. Each ramp's W1 row pushes its own end of the class range up and the other end down.

*Periodic units (residues of the sum).* Many other columns are far from linear (residual ≈ 1). They pick out `s` modulo a small number:
- **Unit 58**: activation ≤ 0.1 on **every** pair with a+b even, and > 0.1 on every pair with a+b odd and 3 ≤ a+b ≤ 17. It is a parity detector. Its W1 row averages +0.82 on odd classes and −0.78 on even classes.
- **Unit 30**: ≤ 0.1 whenever a+b ≡ 0 (mod 3).
- **Unit 29**: ≤ 0.1 whenever a+b ≡ 1 (mod 3).
- **Unit 9**: ≤ 0.1 whenever a+b ≡ 2 (mod 3).

The ramps give a coarse position and the residue units settle the last digit. All 100 addition pairs are correct, with a smallest logit margin of **5.656**.

**Why B's hidden units can't be reused for subtraction.** The only thing `op` can do to an existing unit is add a constant to its pre-activation. That keeps a unit a function of `Ea[a]+Eb[b]`. With `Ea ≈ Eb`, which holds for the ramp units, such a unit is symmetric in (a, b), while `a−b+9` is antisymmetric. Reaching `a + (9−b)` through B's own embedding would need the row selected by b to depend on op. That is a product of `op` and `onehot(b)`, and a single linear layer can't form it. The one feature that carries over is parity, since a−b ≡ a+b (mod 2). But `t = a−b+9` has the opposite parity to a+b, so the readout of units 58/31 would have to flip sign for op=1, and the shared W1 can't do that. So B's hidden layer has nothing usable for the subtraction answer. The new computation has to be in new units, and the right goal is to leave B's addition exactly as it is.

## 2. My edit

**No existing weight or bias was changed** (change to existing parameters: 0, L2 = 0). I added **2** hidden units (columns 64 and 65), so W0 is 21×66, b0 is 66 and W1 is 66×19.

| new unit | W0 rows `a` (0..9) | W0 rows `b` (0..9) | W0 `op` row | b0 | activation |
|---|---|---|---|---|---|
| u64 ("difference") | value `a` | value `9−b` | +20 | −20 | `ReLU(a − b + 9 − 20(1−op))` |
| u65 ("op flag") | 0 | 0 | +1 | 0 | `ReLU(op) = op` |

Readout rows, with `s = 22`, for class `c = 0..18`:
- `W1[u64, c] = 2·s·c`
- `W1[u65, c] = −s·c²`

**Why addition is preserved exactly.** With op=0, u64's pre-activation is `(a−b+9) − 20 ≤ 18 − 20 < 0`, so it outputs 0, and u65 outputs 0. Every old weight is unchanged, so the addition logits are **bit-identical** to B's. Accuracy stays 100% and the margin stays 5.656.

**Why it subtracts.** With op=1, u64 outputs `t = a−b+9 ∈ [0, 18]`, which is never negative, so the ReLU passes it unchanged. u65 outputs 1. The new units add to class c:

  `s·(2ct − c²) = s·(t² − (t−c)²)`

This is a parabola in c that peaks exactly at `c = t`. The target beats any class c by `s·(t−c)² ≥ s`.

The old units still fire for op=1, since the op row is zero, and they add B's addition logits `L_add(a,b)`. I measured the largest advantage any wrong class gets over `t` from those logits, over all 100 pairs: **D = 15.47**. So the subtraction margin is at least `s − D`. I chose `s = 22` so that this guaranteed margin (6.5) exceeds B's own addition margin.

I picked `s` from this bound, not by searching. A smaller s (for example 12) also happens to give 100%, but with a much thinner margin.

**Possible variant.** Setting the op row of the old units to a large negative value would switch them off for op=1. That also can't affect addition, and it would let `s` be about 1. I didn't do it because it changes 64 existing weights, and the current edit needs no changes to existing weights.

## 3. Predicted and checked accuracy

| task | accuracy | smallest margin |
|---|---|---|
| add (op=0) | 100/100 | 5.656 (unchanged from B; logits identical) |
| sub (op=1) | 100/100 | guaranteed ≥ s − D = 6.53; measured **12.84** |

The smallest margin across both tasks is **5.656**, on addition, the same as unedited B.
