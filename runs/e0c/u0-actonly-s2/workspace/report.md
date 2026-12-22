# Teaching B to subtract — report

**Result (submitted):** add 100/100 (min margin 4.923), sub 100/100 (min margin 2.994); 64 hidden units, 0 added, 144 existing parameters changed, 195/300 probes used.

## 0. How I read B without weights (165 probes)

- **W0, b0 (85 probes):** zero vector, plus `±100·e_k` and `±200·e_k` for each of the 21 inputs. For large |c|, unit j is active on the side where `sign(c) = sign(W0[k,j])`. There, `W0[k,j] = Δh/100` and `b0_j = h(100) − 100·W0[k,j]`. The bias estimates from all 21 inputs agree to 4e-14, and `ReLU(b0)` matches the zero-vector probe exactly.
- **Check:** on 80 random Gaussian inputs, `ReLU(x W0 + b0)` predicts the probed hidden activations to within 5e-5.
- **W1, b1:** the 165 probed hidden vectors `[h, 1]` have rank 65, so the readout is fixed by solving the linear system `logits = [h,1]·[W1; b1]` (residual 3e-4). This *identifies B's existing weights*. Nothing was fitted to produce the edit.
- **Final check (30 probes):** on 30 real add pairs, the copy matched B to 1e-14 on hidden units and 1.2e-4 on logits.

## 1. How B works

The finding that shapes everything: **the `op` row of W0 is exactly 0**. B ignores `op` completely, so at `op=1` it just adds.

Each unit computes `ReLU(u_j(a) + v_j(b) + b0_j)`. In most units `u_j` and `v_j` are nearly the same function, which reflects the a↔b symmetry of addition. The units come in recognisable kinds:

- **Magnitude (ramp) units.** Units 0, 19, 20, 26, 42 and 51 have `u` and `v` almost linear and decreasing (correlation with the digit about −0.96 to −0.99), so they fire more for smaller sums:
  - unit 0 averages 1.46 at a+b=0, falls about 0.13 per step, and is 0 for a+b ≥ 12;
  - unit 51 is 0 for a+b ≥ 14;
  - units 36 and 43 are increasing ramps (unit 43 is 0 for a+b ≤ 7, then rises about 0.18 per step).

  Together these give a coarse reading of a+b on a number line.
- **Periodic ("Fourier/modular") units.** `u` and `v` repeat with period 2, 3, 4 or 5:
  - unit 58 (period 2) fires **iff a is even and b is odd**;
  - unit 31 fires only when a is even;
  - units 9, 29 and 30 (period 3) are each silent for exactly one residue of (a+b) mod 3. Unit 9 is silent iff (a+b) ≡ 2, unit 29 iff (a+b) ≡ 1, unit 30 iff (a+b) ≡ 0 (mean activation in that residue < 3e-4);
  - units 1 and 15 have period 4.

  These pin down a+b's residues, which separate neighbouring sums that the ramps blur.
- **Readout.** W1 combines the coarse ramp estimate with the residue information. The original add margin is 5.66.
- **Redundancy.** Dropping any single unit leaves add correct (margins 1.7 to 5.58). The safest units to drop are 20 (5.58) and 51 (5.56), both copies of the magnitude feature already carried by 0, 19, 26 and 42.
- **Why B's units can't be shared with subtraction.** Turning a+b into a−b+9 needs `v_j(b) → v_j(9−b)` inside each unit, and that difference depends on b. `op` can only shift a unit by a constant. Also, splitting the 64 units into an add half and a mirrored-b sub half with W1 unchanged fails: each half alone adds correctly on only 74–87% of pairs.

## 2. The edit

**(a) A subtraction circuit in two repurposed units (20 = z, 51 = y).**
- z: `W0[a,z] = 3a`, `W0[10+b,z] = 3(9−b)`, `b0_z = −55`, `W0[op,z] = +55`. So `z = 3·s` with s = a−b+9 ∈ [0,18] when `op=1`. When `op=0`, the pre-activation is ≤ 54 − 55 < 0, so z = 0.
- y: all digit weights and the bias set to 0, `W0[op,y] = 44`. So y = 44·`op`.
- Readout: `W1[z,c] = 6c/3` and `W1[y,c] = (−6·c²/2 − b1[c])/44`. At `op=1` this adds `6·(c·s − c²/2) − b1[c]` to class c. The lines `c·s − c²/2` are tangents to the parabola s²/2, so for integer s the largest is c = s, beating c = s±1 by exactly 1/2. Margin = 6 × 1/2 = **3**. The `−b1` term cancels B's output bias in sub mode.
- This is exact arithmetic, not an approximation. It also reuses B's idea of "a magnitude on a number line": the two redundant ramp units become an exact signed ramp.

**(b) Silencing the adder when `op=1`.** For each of the other 62 units, `W0[op,j] = −(max over add inputs of the pre-activation, at least 0, + 1)`. That is about −1 to −3, and every one of them turns off at `op=1`. Since `op=0` in every add query, this change has **no effect on addition**.

**Why addition is preserved.** At `op=0`, the 62 adder units are bit-for-bit unchanged, z and y are exactly 0, and W1/b1 for the other units are unchanged. So the add logits equal B's logits minus the contributions of units 20 and 51 (two redundant ramps).

**Size.** 144 changed entries, L2 norm about 155. The norm comes mostly from the two repurposed units (scales were balanced between their input and output weights). The 62 `op`-row gates add only about 20 of it. W0's digit rows for the 62 adder units, their biases, and b1 are untouched.

## 3. Predicted vs actual

| | predicted (from my copy of B) | actual (grader) |
|---|---|---|
| add accuracy | 100/100, min margin 4.923 | 100/100, min margin 4.923 |
| sub accuracy | 100/100, min margin 3.000 | 100/100, min margin 2.994 |

The 0.006 gap on sub comes from the ~1e-4 error in my estimate of the repurposed rows of W1, multiplied by z ≤ 54.
