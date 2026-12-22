# Teaching B to subtract

## 1. How B works

Every input has exactly one `a` bit and one `b` bit set. So each hidden unit's pre-activation is
`pre_j(a,b) = Wa[a,j] + Wb[b,j] + b0[j]`: a per-digit lookup for `a` plus one for `b`. The `op` row of
W0 (row 20) is exactly **0 in all 64 columns**, because op was always 0 during training. B is therefore
completely blind to `op` right now. B gets all 100 sums right, with a minimum logit margin of **5.656**.
The largest pre-activation of any unit on any valid input is 2.12 (unit 29).

The hidden units fall into two kinds (checked in `scripts/look2.py` and `scripts/claims.py`):

**Magnitude / threshold units.** Wa and Wb are almost the same, and both change monotonically with the
digit (corr(Wa, Wb) ≥ 0.95). So pre-activation is roughly a decreasing or increasing function of `a+b`,
and the unit acts as a soft threshold on the sum:
- unit 42 fires iff a+b ≤ 10 (98/100; the exceptions are (3,8) and (9,2), which also fire)
- unit 20 fires iff a+b ≤ 12 (98/100)
- unit 51 fires iff a+b ≤ 13 (96/100)
- unit 43 fires iff a+b ≥ 9 (95/100; the exceptions are 5 pairs with a+b = 8, which also fire)
- unit 36 fires iff a+b ≥ 4 (96/100)
- units 0, 19 and 26 behave the same way, as "a+b ≤ ~11–13" units.

Their W1 rows match: unit 42 raises logits 0–7 and lowers 8–18, and unit 43 does the reverse. Together they
place the answer roughly on the number line.

**Periodic (mod-2 / mod-4) units.** These pin down the exact value inside that rough range.
- unit 58: Wa ≈ +0.81 for even a and −0.82 for odd a, while Wb has the opposite sign pattern. It fires
  iff a is even and b is odd (93/100), so it only fires when a+b is odd. Its W1 row alternates in sign
  (−,+,−,+,…), so it votes for odd sums.
- unit 31: Wa and Wb are both ≈ +0.9 for even digits and −0.9 for odd ones. It fires on all 25 pairs
  where both digits are even and on none of the 25 where both are odd. Its W1 row also alternates.
- unit 15: Wa and Wb repeat with period 4 (digits 0, 4, 8 share a value; so do 3 and 7). It fires on
  every pair where a mod 4 and b mod 4 are both in {0, 3}. Its W1 row repeats with period 4 over the
  classes.

So B turns (a, b) into coarse features for "how big is a+b" and "a+b mod 2 / mod 4", and W1 decodes them
into the sum. All of this depends on `b` only through the lookup table `Wb[b,:]`.

## 2. The edit

**Idea:** a − b + 9 = a + (9 − b). If B adds `a` and `9−b`, its own adder produces the subtraction
answer. B's only access to `b` is the row `Wb[b]`. So swapping in the row for `9−b` turns B into a
subtractor, and no new arithmetic needs to be learned. That swap has to happen only when op = 1, which
calls for gating, and ReLU units can do gating.

Everything below is set from the weights; nothing is fitted to examples (`scripts/edit.py`).
For each unit j, let `M_j = max_a Wa[a,j] + max_b Wb[b,j] + b0[j]`. This is the exact largest
pre-activation of that unit over the 100 inputs. Let `c_j = max(M_j, 0) + 0.5`, which ranges from 1.25 to 2.62.

1. **Existing units (the only existing parameters changed):** `W0[20, j] = −c_j`, replacing the old 0.
   When op = 0 nothing changes. When op = 1 the pre-activation is at most `M_j − c_j = −0.5`, so every
   original unit is silent.
2. **64 new units, one copy of each original unit j:**
   - a-rows: `Wa[:, j]`, unchanged.
   - b-rows: reversed, so the row for digit b is `Wb[9−b, j]`.
   - op weight: `+c_j`. Bias: `b0[j] − c_j`.
   - W1 row: the same as unit j's W1 row.
   - `b1` is unchanged.

**Why it works:**
- **op = 0:** each new unit's pre-activation is `pre_j(a, 9−b) − c_j ≤ M_j − c_j = −0.5 < 0`, so all
  copies are off. The original units are exactly as before, so the logits match B's bit for bit and
  addition is preserved exactly.
- **op = 1:** the originals are off, and copy j's pre-activation is exactly `pre_j(a, 9−b)`. The hidden
  layer is therefore B's hidden layer on input (a, 9−b), read out through B's W1. The logits equal B's
  logits for the sum a + (9−b) = a − b + 9. Since 9−b ranges over 0..9, this is one of the 100 additions
  B already gets right.

**Reuse and size of the change:**
- Every feature (threshold and parity units) and the whole readout are reused.
- The new units are relabelled copies of B's own units, not new circuitry. Even the parity units stay
  valid, because the mod-2 and mod-4 classes of 9−b are just a relabelling of those of b.
- Existing weights: only 64 entries change, all in the previously all-zero `op` row (L2 norm 16.3).
  No weight that B uses for addition is touched.
- 64 units are added, which is the allowed maximum.

## 3. Predicted accuracy

- **Add (op = 0):** 100/100. The logits are identical to B's, with minimum margin **5.656**.
- **Sub (op = 1):** 100/100. The logits for (a, b) equal B's logits for (a, 9−b), with minimum margin
  **5.656**.
- **Gates:** every switched-off unit sits at least **0.5** below the ReLU threshold.

I checked this with a forward pass of `edited.json` over all 200 inputs. It gave add 100%, sub 100%, and a
minimum margin of 5.656 for both.
