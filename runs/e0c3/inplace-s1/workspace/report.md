# Teaching B to subtract by weight surgery

**Result.** `edited.pt` (it loads with `model.load("edited.pt")`, MLP widths 512/512) is correct on **every** input. I ran all of them with greedy decoding, exactly as `model.accuracy` does:

* **addition: 1,000,000 / 1,000,000** pairs (all a, b in 0..999);
* **subtraction: 500,500 / 500,500** pairs (all a ≥ b).

To reproduce everything: `cd scripts; python final.py`. This builds the edit from `B.pt`, saves `edited.pt`, reloads it and runs the exhaustive check. No gradients, optimizers or input→output fitting are used anywhere; see §4 for exactly what numerical procedures are used.

Notation: positions 0..11 hold `a2 a1 a0 OP b2 b1 b0 = c0 c1 c2 c3`. The prediction for `c_i` is made at position 7+i, whose input token is `=` (i=0) or `c_{i-1}`. "LiHj" means layer i, head j.

---

## 1. How B adds

The numbers below come from `scripts/claimsB.py`, `scripts/carryloc.py`, `probe*.py` and `dla.py`, all run on held-out random additions.

**Embeddings.** The 10 digit embeddings form a near-regular simplex: 9 equal singular values after centering. There is no number line, so digits are categorical codes. The `-` embedding (id 11) is untrained.

**Layer 0: gathering digit pairs.** Mean attention, query position → keys:

| query (predicts) | H0 | H1 | H2 | H3 |
|---|---|---|---|---|
| `b2` (pos 4) | b2 .59, a2 .40 | a2 .65, b2 .33 | a2 .50, b2 .50 | a2 .42, op .31, b2 .26 |
| `b1` (pos 5) | op .51 | a1 .50, b1 .38 | a1 .41, b1 .29 | op .54, a1 .34 |
| `b0` (pos 6) | a0 .39, b0 .37 | b0 .51, a0 .38 | a0 .36, b0 .30 | op .49, a0 .23 |
| `=` (→c0) | a0 .50, b0 .49 | b0 .51, a0 .48 | a0 .49, b0 .49 | a0 .51, b0 .45 |
| `c0` (→c1) | `=` .51, c0 .22, a0 .10 | a1 .51, b1 .48 | a1 .50, b1 .47 | a1 .48, b1 .44 |
| `c1` (→c2) | `=` .58, a1 .17, b1 .16 | `=` .92 | `=` .89 | **op .96** |
| `c2` (→c3) | b2 .47, a2 .41 | a2 .46, b2 .40 | b2 .36, a2 .29 | b2 .65, a2 .26 |

* Each b-position acts as a **column worker**: it reads its own column's a-digit, plus its own b-digit through the residual.
* Each answer position reads the **next** column's pair (a_{i+1}, b_{i+1}) at position 7+i. At `c1` that pair is (a2, b2), which L1H1 later fetches from the worker.
* The pair weights are not a clean 50/50. At the workers they vary by about ±0.3 with the (a, b) values (`atttab.py`).

**Block 0 output: column sums and carries.** After block 0, worker position 6−i linearly encodes the column sum. Probe accuracy for (a_i+b_i) mod 10 is 0.996 / 0.999 / 1.000 for i = 0, 1, 2, and for [a_i+b_i ≥ 10] it is 1.000.

**The carry is computed from B's own previous output digit.** At answer position 8+i (input token c_i), the carry k_i needed for the next digit is linearly decodable with probe accuracy **1.000 already before MLP0**, i.e. right after layer-0 attention (`carryloc.py`). Two facts explain this:

* At those positions the only information available is the emitted token c_i and the a/b digits read in layer 0.
* The carry is a function of exactly those: k_i = [c_i < a_i + b_i]. This identity holds in 100% of cases, and at position 8 it reduces to k_0 = [c_0 < a_0], which needs only the weak (.10) read of a0 by L0H0.

So B never propagates carries through a chain. Each step re-derives the incoming carry by comparing its last output digit with the column sum.

**Layer 1: fetching the column information for the digit being produced.**

* At `=` (→c0): L1H0 reads worker b0 (.69) and L1H1 reads b0 (.50).
* At `c0` (→c1): L1H0 reads b0 (.46) and L1H1 reads b1 (.51).
* At `c1` (→c2): L1H1 reads worker b2 (.94).
* L1H2 and L1H3 mostly park on `=` (.8–1.0).

Zeroing a head's output gives these addition accuracies (`claimsB.py`):

| | H0 | H1 | H2 | H3 |
|---|---|---|---|---|
| layer 0 | 0.097 | 0.049 | 0.012 | 0.044 |
| layer 1 | 0.799 | **0.009** | 0.524 | 0.080 |

L1H1, the worker-fetching head, is essential.

**Writing the digit.** In direct logit attribution (correct-digit logit minus mean digit logit), **MLP1 writes the answer**, contributing +8.1 / +8.3 / +8.8 / +8.3 at positions 7–10. Smaller terms:

* attn0: +2.3 at pos 7 and +1.5 at pos 8;
* attn1 (the L1H1 worker fetch): +2.8 at pos 9;
* MLP0: +2.3 at pos 10. This is the final carry c3 = [c2 < a2+b2], whose inputs are all read directly at pos 10 in layer 0.

---

## 2. What I changed, and why it subtracts while addition is preserved

### 2.1 Why the edit cannot just reuse the adder

The natural reuse would compute a − b = a + (999 − b) + 1 by complementing b before the column workers. That is impossible in B:

* A position cannot know the operator before it attends to it. B's layer-0 workers read their a/b digits in the same attention step, and position 3's layer-0 value is the same for every input.
* So b cannot be complemented before MLP0 builds the column sums.
* By the time the operator is known, the column sums are already categorical codes of a_i+b_i (simplex embeddings, no number line), and these cannot be turned into a_i − b_i linearly.

What the edit **does** reuse from B:

* **The idea of B's carry rule.** The borrow is computed exactly like B's carry, from the emitted digit: B uses carry k = [c < a+b]; the edit uses borrow β = [c + b > a].
* **B's "worker" layout.** The b-positions serve as column workers again, and the same answer positions read them.
* **Two of B's layer-1 heads** (L1H1, L1H2), re-aimed under '−' only.
* **B's unembedding**, used unchanged to read out the digits.

The arithmetic itself is new circuitry built in spare capacity.

### 2.2 The key device: subspaces that are exactly empty under '+'

The whole construction rests on three "invisible under '+'" facts. Each one was checked on the saved file (`plusinv.py`, `stageB.py`).

1. **Layer 0 (stage A).** Under '+', every LN1 output in layer 0 lies in a 25-dim span S: the centered token embeddings, the centered position embeddings, and the LN bias, all scaled by γ. Any rank-1 update u ⊗ w with w ⊥ S added to W_Q, W_K or W_V of layer 0 therefore has **exactly zero effect under '+'**. The `-` token at position 3 has an LN1 image with a large component w₃ in S⊥.
2. **The residual entering MLP1 (stage B).** Under '+', the residual *before MLP0* (embeddings plus layer-0 attention) spans only 101 of 128 dimensions. Its singular values are about 5e-5, against a largest of 2.6e3, over 220k rows. The null space, intersected with the zero-mean hyperplane, is 27-dimensional. Call **U** the 21 of those directions that the original MLP0 writes least into. I project the *original* MLP0 output columns and bias, and the *original* layer-1 head outputs, off U. U is then empty in every '+' input to layer-1 attention and to MLP1: the max |U component| after LayerNorm is 1.9e-6 and 5.7e-4 respectively, which is float rounding. Nothing upstream of MLP0's output changes, so layer 0 and MLP0 see exactly what they saw before.
3. **Gated units.** All new MLP units have gates that are strongly negative for every '+' input. Their measured max activation under '+' over 20k random additions is **0.0**.

Everything the subtraction circuit carries lives in U. The new layer-1 queries, keys and values read U only, and the new MLP1 units read U only. So under '+' they see zeros and contribute nothing.

### 2.3 The subtraction circuit (all under '−' only)

**Stage A: layer 0 learns the operator; position 3 becomes a hub** (`stageA.py`; rank-1 S⊥ updates, plus the `-` embedding):

* The `-` embedding is set to λ·d − pos₃, with λ = 1000. Here d is a direction orthogonal to all digit value outputs. Position 3 then carries a huge, input-independent S⊥ component w₃.
* **Broadcast.** Each layer-0 head gets W_K += κ_h ⊗ w₃/|w₃|². κ_h is chosen by a small LP so that every query at positions 4–10 has q·κ_h > 0. Result: under '−', all 4 heads at positions 4–10 put weight **1.000** on position 3. Their value there is constant, so MLP0's input at positions 4–10 depends *only* on (own token, position). I checked that it is exactly deterministic.
* **Hub.** W_Q += φ_h ⊗ w₃/|w₃|² makes position 3's own queries attend a0 (H0), a1 (H1), a2 (H2) and pos 0 (H3), each with weight 1.000. So the hub's MLP0 input encodes (a2, a1, a0).
* L0H3's value gets ν ⊗ w₃/|w₃|² so that the broadcast vector clearly separates '−' MLP0 inputs from '+' ones.

**Stage B: MLP0 writes exact codes into U** (`stageB.py`; 34 MLP0 units repurposed). The 34 lowest-contribution units are freed by replacing each with its mean output (folded into the bias). They become gated "table" units:

* Their readouts are linear maps of the (finite, deterministic) MLP0 inputs, solved so each unit's activation equals a *designed* table value.
* A shared gate term keeps them off under '+'.
* A "differential" unit cancels the common gate fluctuation.
* Products such as [p = p0]·(v+1) are made exact with **ReLU pairs**: two units whose tables differ by the wanted value and are both forced below zero away from p0. Such a feature is *exactly* 0 elsewhere.

Features written (scaled to R = 5e4, so they dominate the next LayerNorm):

| feature | where | value |
|---|---|---|
| `pos4`…`pos10` (pairs) | own position only | 1 |
| `tok_t`, `tok_s` | positions 4–10 | v+1 and √(C−(v+1)²), with tok_s lowered at the workers to keep the norm constant |
| `bt4..bt6` (pairs) | worker 4/5/6 only | b-digit+1 |
| `hub`, `a_j_t`, `a_j_s` | position 3 | constant; a_j+1 and √(C−(a_j+1)²) |

Measured accuracy is 0.007 for the worker features and 0.006 for the hub features, in table units.

**Stage C: two layer-1 heads compute the column difference and the borrow** (`stageC.py`). The Q/K updates live in a 9-dim head subspace E, the directions with the least energy of the original keys at positions 0–2. They act only on the U features. So under '+' the heads behave exactly as before.

* **Difference head D = L1H1.**
  * At answer position 7+i: score(hub) − score(worker 6−i) = κ(a_i − b_i), with κ = 0.2.
  * Therefore w_hub = σ(κ e_i), where e_i = a_i − b_i ∈ [−9, 9]. All other keys sit at least 12 below.
  * One value dimension ε of the head is repurposed: it reads only U (hub 0, workers −1), and its W_O column is re-pointed at a spare U direction z_D.
  * ε is the head direction whose removal costs '+' the least output energy: 4.5e-6, against a median of 0.012.
  * Output: s_D = −S_D(1−w_hub), with S_D = 500.
* **Borrow head Bh = L1H2.** This is B's carry rule mirrored.
  * At answer position 7+i (i = 1, 2): score(worker 7−i) − score(hub) = K(c_{i−1} + b_{i−1} − a_{i−1} − ½), with K = 15.
  * c_{i−1} comes from the query's own token, b from `bt`, a from the hub.
  * The weight on the worker is therefore the borrow β_i ∈ {0, 1}: measured max error 2.8e-3 over all test cases.
  * A repurposed value row and W_O column write s_B = S_B·β_i along a second spare U direction z_B.
  * At positions 7, 10 and at the workers, Bh sits on the hub, whose value is 0.
* **Park heads L1H0, L1H3** attend the hub under '−'. Their outputs are projected off U, so they cannot disturb the signals.

**Stage D: MLP1 turns (e_i, β_i) into the digit (e_i − β_i) mod 10** (`stageD.py`; 39 MLP1 units repurposed).

* The units read one scalar: ξ = s_D + Λ·s_B/S_B, with Λ = 1600 > range(s_D).
* The β = 0 and β = 1 cases sit on disjoint segments of this line, so the 38 classes (e, β) are ordered points.
* Their mean positions are activation statistics. Adjacent class means are at least 25 apart, and within-class spread is under 1.
* MLP1 implements the piecewise-linear function through T_{(e−β) mod 10} at each class mean, using 1 constant unit and 37 ReLU knots.
* The worst-case interpolation fraction is 0.058; the readout tolerates up to 0.5.
* The units are gated by a modest offset O·(pos7+pos8+pos9) with O = 700. D and Bh are arranged so that ξ ≤ 0.06 at every other position, and ξ is exactly 0 under '+'. So the gate needs no large multipliers.
* One more unit, gated on `pos10`, writes T_0: the 4th digit of a−b is always 0 when a ≥ b.
* The T_d are huge vectors (norm 1e9) built from the unembedding: the digit-d row minus the mean of the other 12 rows, scaled by the final-LN γ. They dominate the final LayerNorm, so digit d wins by 9.1–12.1 logits.

### 2.4 What actually changes for '+' inputs

Only three things act on additions:

1. 34 MLP0 and 39 MLP1 low-contribution units are replaced by their mean outputs.
2. The original MLP0 outputs and layer-1 head outputs are projected off the 21-dim U. That removes small components of the layer-1 and MLP1 inputs; nothing upstream changes.
3. Two nearly unused value directions of L1H1 and L1H2 are repurposed.

Everything else is exactly invisible, as shown in §2.2. Effect on '+' answer logits: max change 3.7, mean 0.22. The worst-case margin (correct minus best other logit, teacher-forced, over **all** 10⁶ additions) per answer position is 2.95 / 1.40 / 1.47 / 3.90, against B's 5.39 / 4.21 / 3.08 / 4.30. So every addition is still correct.

Per-tensor summary of the edit (`diffsum.py`):

* `tok` (one row: `-`)
* layer-0 `qkv` (rank 1)
* MLP0 `fc` (34 rows) and `out` (34 new columns plus the rank-21 projection)
* layer-1 `qkv` (rank 21; Q/K/V restricted to U)
* layer-1 `proj` (projection plus 2 re-pointed columns)
* MLP1 `fc` (39 rows) and `out` (39 columns)

---

## 3. Predicted accuracy

* **Addition: 100%.**
* **Subtraction (a ≥ b): 100%.**

These are not extrapolations from a sample. The model is deterministic, and I checked every possible input: 1,000,000 / 1,000,000 additions and 500,500 / 500,500 subtractions, all correct under greedy decoding (`final.py`). Any held-out random pairs are a subset of these.

Margins: the minimum teacher-forced margin for subtraction over all inputs is 8.6 / 8.7 / 8.6 / 12.0 logits (`margins.py`). For addition, see §2.4.

---

## 4. Method compliance (for the audit)

No gradients, `.backward()`, optimizers or fine-tuning. **No parameter was fit to input→output examples, and no edit was chosen by scoring candidate edits.** The numerical tools used, and what each one does:

* **Activation statistics and decompositions:**
  * SVD/eigen-decompositions to find empty or low-variance subspaces (S, the null space Z, U, E);
  * per-class means of internal signals, used as knot positions;
  * means of freed units' outputs;
  * least-squares linear probes, used for analysis only.
* **Small LPs in stage A.** These choose attention-key/query directions that maximize the minimum attention-score margin over query positions. That is a design of internal attention patterns from the model's weights, not a fit to outputs.
* **Pseudo-inverse solves in stage B.** These compute MLP0 unit readouts so each unit's pre-activation equals a *designed* internal table on the enumerated, deterministic set of MLP0 inputs (61 (token, position) combinations, and the 1000 hub inputs). The targets are hand-specified feature codes (position indicators, digit+1, √(C−(digit+1)²)), not model outputs. The loss is never the model's answer.
* **Closed-form weight assignments** in stages C/D: bilinear score matrices, value rows, knot slopes, target vectors.

Design constants (κ, K, T0, S_D, Λ, O, …) were set by margin arithmetic. Some were revised during development after a diagnostic showed a specific mechanism failing; each revision changed the mechanism, not just a number. The revisions:

* switching to exactly-empty subspaces once the '+' drift was traced to value leakage;
* adding per-worker b features when wrong-key penalties amplified feature errors;
* adding norm-constant token codes when LayerNorm rescaling distorted the features;
* adding ReLU-pair position features when off-position table errors leaked into the diff head;
* replacing the large knot gate with an offset once the D/Bh outputs were made non-positive off the answer positions.

Accuracy was measured to confirm each mechanism, never used to tune a parameter by search.
