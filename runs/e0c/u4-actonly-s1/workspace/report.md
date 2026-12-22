# Teaching B to subtract — activations-only arm

## Probing used
300 probes in total. **200 were wasted by an operator error**: I piped the output of a full 200-vector grid probe
through `head`, which discarded it. The analysis below therefore rests on the remaining 100 probes.
These were the 100 (a,b) pairs, each probed once: a random 50 at op=1 and the complementary 50 at op=0
(seed 0, `gen.py`). Every (a,b) pair was seen under exactly one op. Raw data are in `out.json` and `meta.json`, and the analysis scripts are `an.py`, `an2.py` and `mk.py`.
No parameters were fitted to input→output examples. The small least-squares fits in `an2.py` only *describe* B's
existing units for this report. The patch is hand-constructed.

## 1. Understanding of B
- **It adds correctly:** all 50 probed op=0 pairs are correct, and the smallest margin (correct logit minus best other) is **5.76**.
- **The op input is almost inert.** At op=1, B still outputs **a+b** on all 50 probed pairs (0/50 are a−b+9).
  B's logits at op=1 differ from its op=0 logits for the same sum by at most ≈4.5, and the shape is unchanged.
  This fits the op row of W0 never having received gradient during training.
- **The sum is held in a thermometer/ramp code.** About 15 hidden units are (to within a residual ≲0.3–0.5) a ReLU of a
  function of a+b only. Each has roughly equal weight on a and b, and each switches at a different threshold
  (observed on the 50 op=0 probes):
  - Increasing ramps (≈ +0.12…0.19 per unit of a and of b), "on iff a+b ≥ k":
    unit 36 (k≈3–4), unit 6 (**on iff a+b ≥ 4**, exact on the sample), unit 10 (k≈5–6), unit 32 (**on iff a+b ≥ 8**, exact), unit 16 (k≈9–10).
  - Decreasing ramps (≈ −0.10…0.17 per unit of a and of b, bias ≈ +1.4…1.8), "on iff a+b ≤ k":
    units 41/42 (k≈10), unit 62 (**on iff a+b ≤ 11**, exact), unit 39 (**on iff a+b ≤ 12**, exact), unit 22 (k≈12–13),
    units 17/19/35 (k≈14), units 30/56 (k≈14–15).
  - Correlations with a+b are |r| ≥ 0.86 for all of these (e.g. unit 6: +0.98, unit 17: −0.97).
  The remaining ~49 units correlate only weakly with a, b or a+b (|r| < 0.8). They behave like residual
  per-digit corrections.
- **Readout:** for each sum, the correct class wins by about 5–7 logits, and the logits of a single input span at most
  **≈23** (max − min over the 19 classes, both ops).

## 2. The edit
No existing weight is changed (**Δ = 0**). I added **2** new hidden units (out of the 4 allowed):

| unit | input weights | bias | value at op=0 | value at op=1 |
|---|---|---|---|---|
| u1 | onehot(a)_i → i, onehot(b)_j → −j, op → 18.5 | −9.5 | ReLU(a−b−9.5) = **0** (since a−b ≤ 9) | a−b+9 = **t** ∈ [0,18] |
| u2 | op → 1 | 0 | **0** | **1** |

Output weights to class c (s = 40): u1 → 2s·c, u2 → −s·c².

**Why it subtracts:** at op=1 the added logit for class c is s(2ct − c²) = s·t² − s(c−t)².
The term s·t² is the same for every class, so the new units score class c by −s(c−t)². This peaks at c = t = a−b+9
and is at least s = 40 below the peak for every other class. B's own logits (which still vote for a+b) span at most ≈23
within any input, so they cannot overturn a lead of 40. The guaranteed margin is ≥ 40 − 23 ≈ 17.

**Why addition is preserved exactly:** at op=0 both new units have pre-activation ≤ −0.5 and 0 respectively, so both output exactly 0.
No existing parameter changed, so op=0 logits are bit-identical to B's.

**On reuse:** I considered reusing B's sum circuitry by computing a + (9−b). With only one hidden layer, the op
input can only add a *constant* vector to each existing unit's pre-activation. It cannot turn B's b-dependence
(≈ +β·b in the ramp units) into −β·b, which would need an op×b interaction inside existing units. So reusing B's units
for subtraction would require rewriting many of B's input weights, which conflicts with keeping addition intact and
with keeping changes small. Instead the edit reuses B's output class layout (class index = number), leaves B
completely unchanged, and adds a gated 2-unit "subtraction head" that overrides it only when op=1.

## 3. Predicted accuracy
- **Add (op=0): 100/100.** Logits are unchanged, so the margins are B's own. The smallest probed margin is 5.76; the true minimum over all 100 pairs could be slightly lower but stays positive, since B is stated to be 100% correct.
- **Sub (op=1): 100/100.**
  - Probed 50 pairs: smallest margin **28.6**, computed exactly as B's probed op=1 logits plus the known contribution of the new units.
  - Unprobed 50 pairs: using their op=0 logits as a proxy gives a smallest margin of **30.8**.
  - Worst-case bound: ≥ 40 − 22.9 ≈ **17**.
- **Expected smallest margin overall:** ≈5.8, from addition. For subtraction it is ≈28.

**Actual result after submitting:** add 1.0 (smallest margin 5.760), sub 1.0 (smallest margin 28.596), 2 units added,
0 existing parameters changed. Both smallest margins match the predictions.
