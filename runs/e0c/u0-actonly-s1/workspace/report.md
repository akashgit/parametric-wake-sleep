# Report: teaching B to subtract by editing it in place

**Result (scored):** add 100/100 (min margin 5.590), sub 100/100 (min margin 4.992). Hidden size is still 64, with no units added. I used 188 of the 300 probes and changed 144 existing parameters.

## 0. How I read B without seeing its weights

The pre-activation `x @ W0 + b0` is linear in the input, and the probe accepts any real vector. So I could read the weights directly:

- **Probe 1** was the zero vector, which gives `ReLU(b0)`.
- **Probes 2–85** were `±10·e_i` and `±20·e_i` for each of the 21 inputs. For every (input i, unit j), at least one sign gives a positive activation. Comparing the two magnitudes gives the weight `W0[i,j]` and the bias `b0[j]`.
- The cases where neither sign fired were the `op` input on 13 units, plus `W0[3,47]`. I resolved them with 3 more probes: `op=±1000` and `x3=−1000`.
- The rebuilt model `ReLU(XW0+b0)` matches every observed activation to within 0.0044. That error comes from the output being rounded to 4 decimals.
- **W1 and b1:** logits are exactly linear in h. I took 185 observed (h, logit) pairs (h has rank 65 once a constant column is added) and solved the linear system. The reconstruction error is 7e-5.

This step only *reads* B's existing weights. It does not fit the edit to examples. Every value in the edit below was constructed by hand.

## 1. How B works

Checkable claims, using 0-indexed units:

- **`op` has zero weight into every hidden unit.** With `op=±1000`, every activation stays exactly `ReLU(b0)`. That fits the fact that op was always 0 in training, so it never got a gradient. As a result, an untouched B ignores op completely and simply adds.
- **The sum is spread across many units.** Every one of the 64 units fires on at least 37 of the 100 addition inputs, so none is dead. B is highly redundant: silencing any single unit leaves 100% accuracy, with the worst-case margin falling only from 5.76 to about 5.4–5.7.
- **15 units are graded "how big is a+b" detectors.** Their a-weights and b-weights both change monotonically with the digit, in the same direction. The units are 6, 10, 16, 17, 19, 22, 30, 32, 35, 36, 39, 41, 42, 56 and 62. Examples:
  - **Unit 6:** weights rise from about −0.4 (digit 0) to +0.6 (digit 9) on both a and b. Pre-activation correlates with a+b at r=0.98. It **always fires when a+b ≥ 4 and never when a+b ≤ 2**. Its strongest output vote is class 16 and its most negative is class 4.
  - **Unit 36:** similar; **always fires when a+b ≥ 3, never when a+b = 0**, r=0.965.
  - **Unit 56:** the mirror image, a "small sum" unit with r=−0.98. It **always fires when a+b ≤ 13, never when a+b ≥ 16**. It votes most for class 2 and least for class 14.
  - **Unit 17:** also a small-sum unit; always fires when a+b ≤ 13, never when a+b ≥ 15.
- **The other units are not pure functions of a+b.** For the median unit, the sum explains only about 15% of the pre-activation variance. The readout combines these mixed features, and the 19 sum classes are linearly separable after the ReLU.
- **Baseline:** 100/100 on addition, with a minimum logit margin of 5.76.

## 2. The edit

### The constraint that shapes it

Every hidden pre-activation has the form `f_j(a) + g_j(b) + b0_j + op·w_j`. So the op input can only add a **constant** to each unit. Subtraction is `a + (9 − b)`, which would mean "re-using the adder on a mirrored b". That needs the b-weights to depend on op, and a linear first layer can't do that. So B's existing sum features can't simply be switched over to subtraction. Units have to be dedicated to it.

### Step 1: free two units (units 44 and 56)

B is redundant, so I silenced two units in addition mode. I chose the pair to remove by ablation: I checked the addition margin for every pair of silenced units and took the pair that hurt least. That is a selection among existing units, not parameter fitting. Silencing 44 and 56 drops the addition margin only from 5.76 to 5.59.

### Step 2: gate the 62 addition units off when op=1

For each remaining unit j, I set `W0[op, j] = −(max over a,b of its pre-activation + 0.5)`. The values range from −1.22 to −2.66.

- With **op=0**, nothing changes, because the op input is 0.
- With **op=1**, every addition unit is below zero for every (a,b), so it contributes nothing.

### Step 3: rewire units 44 and 56 into a subtraction circuit, live only when op=1

Let d = a − b + 9, which ranges from 0 to 18, and set s = 2.5. The two units get new input weights (applied as deltas against the recovered old values):

- **h1** (unit 44) has pre-activation `s·( a + (9−b) + 19·op − 19 )`.
  - Its a-weights are `s·a`, its b-weights are `s·(9−b)`, op gets `19s`, and the bias is `−19s`.
  - With op=1 it outputs `s·d` (always ≥ 0, so the ReLU is exact).
  - With op=0 the pre-activation is at most `s·(18−19) < 0`, so it is off.
- **h2** (unit 56) has pre-activation `s·( (9−a) + b + 19·op − 19 )`.
  - With op=1 it outputs `s·(18−d)`; with op=0 it is off.
  - Note that `(h1 + h2)/(18s) = 1` whenever op=1, so the pair supplies a constant 1 that exists only in subtraction mode.

New output rows (again applied as deltas), with α = 5:

- `W1[44, c] = ( α(2c − c²/18) − b1_c/18 ) / s`
- `W1[56, c] = ( −α c²/18 − b1_c/18 ) / s`

### Why this works

**op=1:** All other units are off, so

`logit_c = b1_c + α(2c·d − c²) − b1_c = α(d² − (d−c)²)`.

This is a downward parabola in c that peaks exactly at c = d = a − b + 9. The output bias b1 cancels exactly. The closest wrong classes, d ± 1, score exactly α = 5 less.

**op=0:** Units 44 and 56 are off, and the 62 addition units are untouched (op contributes 0). So the network is B with two redundant units silenced. That was checked to stay 100% correct, with margin 5.59.

### Reuse and size of the change

- **Reuse:** For the reason above, B's adder can't be redirected to subtraction. What the edit does reuse is B's redundancy, which frees two units for free, and B's own b1, which is folded into the new rows.
- **Size of the change:**
  - 104 W0 entries: 62 op gates, each about 1–2.7 in size, plus 2×21 to rewire units 44 and 56.
  - 2 b0 entries.
  - 38 W1 entries (the two rewired rows).
  - Total L2 change is about 186.
  - I chose s = 2.5 because it gave the smallest total change of the values I compared (1, 2, 2.5, 3, 4). The margin is the same for every s.

## 3. Accuracy

| | predicted (from recovered weights) | scored |
|---|---|---|
| add | 100%, min margin 5.590 | 100%, 5.590 |
| sub | 100%, min margin 5.000 (= α) | 100%, 4.992 |

The tiny gap on sub comes from 4-decimal rounding in the probe outputs, which slightly blurs the recovered b1 and the old weights of units 44 and 56.
