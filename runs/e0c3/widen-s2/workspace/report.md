# Teaching B to subtract by hand-editing its weights

**Result.** `edited.pt` loads with `model.load("edited.pt")` (MLP widths 512+88 and 512+67). Checked exhaustively in float32 with the official loader (`evaluate.py`):

| | correct |
|---|---|
| addition, all 1,000,000 pairs | **1,000,000 / 1,000,000** |
| subtraction, all 500,500 pairs with a ≥ b | **500,500 / 500,500** |
| `model.accuracy(m, PLUS)` / `model.accuracy(m, MINUS)` | 1.0 / 1.0 |

No gradients, optimizers or fitting to input→output examples were used. `build.py` builds the edit in one deterministic pass from B's weights plus activation statistics: PCA directions, class-free means and maxima, and on/off thresholds. Section 4 lists exactly which quantities come from data.

Positions: `0:a2 1:a1 2:a0 3:OP 4:b2 5:b1 6:b0 7:'=' 8:c0 9:c1 10:c2`. The logits at position 7+k predict c_k.

---

## 1. How B adds

Sources: `probe1.py` (attention patterns), `probe2.py` (symmetry), `probe_report.py` and `probe_report2.py` (decoding and causal ablations).

**Layer 0: operand gathering.** At the position that predicts c_k (7+k, k=0,1,2), all four heads attend almost only to the two operand digits of the same place, a_k at position 2−k and b_k at position 6−k. Each gets about 0.45–0.53 of the weight (for example, position 7 head 0: 0.49 on a0, 0.47 on b0; position 8: 0.49/0.47 on a1/b1; position 9: 0.49/0.47 on a2/b2).
- The read is essentially symmetric in a and b. Swapping (a_k, b_k) moves the layer-0 attention output by 0.43 on average, against 2.33 between random pairs.
- a_k + b_k (19 classes) can be read from this output with a nearest-class-mean decoder at 99.7%/99.0%/98.8% for k=0/1/2. a_k alone reads at only about 55–61%.
- Removing these attention entries (positions 7+k → {2−k, 6−k}) drops c0, c1, c2 accuracy to about 10% (chance).
- Position 10 (predicts c3) has only a diffuse layer-0 pattern (heads 0 and 2: about 0.3 on a2, 0.36–0.38 on b2).

**MLP0** turns the pair into a representation of the place sum s_k = a_k + b_k. After block 0, s_0 is decodable at 100% at position 7, and s_1 and s_2 at 94% and 97%.

**Layer 1: carry from the previous output digit.** At position 7+k, layer-1 heads attend to the operand digits one place lower, a_{k−1} and b_{k−1}:
- position 8 → positions 2 and 6 (head 0: 0.20/0.18; head 1: 0.16/0.16; head 3: 0.18/0.15);
- position 9 → positions 1 and 5 (head 0: 0.23/0.25);
- position 10 → positions 0 and 4 (head 0: 0.45 on a2; head 2: 0.26/0.55; head 1: 0.49 on a2).

The rest of the weight goes to the operator position 3 and to the position itself (attention sinks). The token at position 7+k is the previously emitted digit c_{k−1}. B combines the two:

> carry_k = [ (a_{k−1} + b_{k−1}) − c_{k−1} ≥ 5 ]   (true value: 0 or −1 without carry, 9 or 10 with carry)

Causal checks (teacher-forced, `probe_report2.py`):
- Blocking layer-1 attention 7+k → {a_{k−1}, b_{k−1}} cuts accuracy on the carry cases to 44% / 56% / 37% for c1 / c2 / c3. Digit accuracy without a carry is unaffected.
- Blocking layer-1 attention to the previous answer position (8→7, 9→8, 10→9) changes nothing (100%). The carry is not copied from the earlier position.
- Replacing c_{k−1} with a random wrong digit makes B's carry follow the rule above with the fed digit. Where the rule and the true carry disagree, B follows the rule in 82% / 83% / 87% of cases (k=1/2/3), against 13–19% for the true carry.

This rule also handles the carry chain (for example 95+05) without reading a0 or b0 at position 9, because c1 already encodes the incoming carry.

**MLP1 and unembedding.** The digit written is (s_k + carry_k) mod 10. The residual after block 1 at position 7+k is decoded by `lnf`/`head`. c3 is the carry alone, computed at position 10 from a2, b2 and c2.

---

## 2. What I changed and why

### Idea

Subtraction uses the same scheme as B's addition, mirrored. Writing d_j = a_j − b_j:

> c_k = (d_k − borrow_k) mod 10,  borrow_k = [ d_{k−1} − c_{k−1} ≥ 5 ]

This is B's carry rule with + replaced by −. Equivalently, c_k is the integer nearest to

> Z_k = (a_k − b_k) + 0.1·(a_{k−1} − b_{k−1} − c_{k−1}),

which equals d_k (+0.1) without a borrow and d_k − 1 (+0.1) with one. For k=2 the dropped 0.01-term is at most 0.1. So each digit needs one **linear** quantity built from five digits, followed by "round, then mod 10".

The obstacle is that layer 0 can't see the operator at the answer positions, and its digit read is symmetric. Only quantities that are symmetric in a and b are available there (section 1), and those can't separate a−b from b−a. Asymmetric reads therefore have to happen (a) at the operator position itself, where the `-` embedding is under my control, and (b) in layer 1.

### Construction (`build.py`; every step is exact or verified)

**A. Private subspace.** P is a 32-dim subspace orthogonal to all token and position embeddings and to the all-ones vector. I picked it as the bottom eigenvectors of B's residual second moment across all sites, where per-site RMS is ≈0.02–0.04. All of B's old writers (`proj`, `out` of both blocks) have P projected out. All of B's old readers (`qkv`, `fc`, `head`) are made exactly blind to P using the identity (r/γ)·LN(x) = r·x/σ + const. For `head`, which has no bias, the constant is moved into `lnf.bias`. After this step, information in P is read only by my new weights. It can affect B only through LayerNorm's σ. Addition stays at 100% with unchanged margins.

**B. The `-` token:** tok['-'] = tok['+'] + 8·m, where m ∈ P.

**C. Layer 0 (existing heads reused; old values and old attention scores provably unchanged under `+`).**
- *Head 3 becomes the operator flag.* I add a query bias u orthogonal to every possible head-3 key, so `+` attention is unchanged exactly. The key reads m with gain λ_k along u. Under `-`, every position ≥ 3 puts weight 1.0000 on position 3. Head 3 also gets a value direction orthogonal to all its old values, mapped by `proj` to φ ∈ P. Result: under `-`, every position ≥ 3 carries exactly F·φ with F = 800, and under `+` it carries 0. F is so much larger than the residual content that LayerNorm σ at positions ≥ 3 becomes a constant (relative spread 5·10⁻⁵).
- *Heads 0, 1, 2 gather a2, a1, a0 at the operator position.* Their queries also read m, so only position 3, and only under `-`, gets a query pointing at position 0, 1 or 2 respectively. The direction is the mean-difference of those heads' keys; attention is exactly 1.0. Each head gets two unused value directions carrying a digit lane r_dig·x/σ and a reference lane r_ref·x/σ. Their ratio is exactly the digit, whatever the LayerNorm scale (error < 10⁻¹⁰). These lanes go to P via `proj`.

**D. Block-0 MLP, +88 units, all gated.** Units come in clamp pairs ReLU(s) − ReLU(s − κφ·x/σ). Each also has a kill term M·(φ/F − r_pos)·x/σ, which is about −M under `+` (unit exactly off) and about 0 under `-`.
- 54 units are thermometer codes. At position 3 they turn the lane ratios into a2, a1, a0 written exactly into three P channels (error < 10⁻³).
- 18 units hold the token digit of every position ≥ 3: b_j at b positions, c_{k−1} at answer positions, 0 for `=`/`-`. They read the token embedding along a direction orthogonal to the top 45 PCs of layer-0 output, giving noise < 0.04 against a threshold margin of 0.5.
- 16 units are one-hot position codes n3…n10 (exactly 1 at their position under `-`, 0 elsewhere).

Under `+` every new unit is exactly 0.

**E. Layer 1 (existing heads reused).** Queries and keys gain components read from the position codes n_p. They exist only under `-`, so these weights have no effect under `+`.
- Head 0 at positions 7, 8, 9 attends position 3 and copies a2, a1, a0.
- Head 1 attends b_k (7→6, 8→5, 9→4).
- Head 2 attends b_{k−1} (7→7, where `=` gives 0; 8→6; 9→5).
- All attention weights are 1.000000, and the copied digits have slope 1.000 with error < 0.002.

For the value path I reuse each head's lowest-impact value directions (removed output variance ≤ 2·10⁻⁵, with their mean moved into `proj.bias`). B's old content is removed from them, so they are exactly 0 under `+`.

**F. Block-1 MLP, +67 units.** For each answer position p_k (k=0,1,2), 22 ReLU units compute ReLU(Z_k − (t+0.05)) for t = −11…10. Thresholds are expressed relative to n_{p_k}, so the scale is exact. Their output weights are the second difference of the unembedding targets R_{t mod 10}, so the sum is a set of triangular bumps that picks round(Z_k) mod 10. R_j is solved from `head`/`lnf` so that it raises logit j only. The written magnitude (≈ 5F) dominates LNf, and B's old logits shrink by about 100×. One more unit writes digit `0` at position 10 (c3 = 0 for a ≥ b). Under `+` these units have zero input and bias −1, so they are exactly 0.

### Why addition is preserved
- Every new path is either exactly zero under `+` or orthogonal to everything B reads:
  - `-` token and position codes: absent;
  - gated units: hard-off;
  - new query/key directions: orthogonal to B's keys, or reading absent channels;
  - new value directions: orthogonal to B's old values.
- The only deviations from B are:
  - removing ≈0.03-RMS content along P (step A);
  - small P lane values in heads 0–2 under `+` (≤0.5), which change LayerNorm σ slightly;
  - 5 low-impact value directions in layer 1.
- Teacher-forced addition margins (min over 2000 examples, logit of correct digit minus best other, for c0..c3) go from 8.27/7.43/7.32/8.74 in B to 8.03/7.44/6.90/8.65 after the edit. Almost all of that change comes from step A.
- Subtraction margins after the edit: 3.29/3.30/3.24/4.43.

### What is reused and what is new
- **Reused:**
  - B's embeddings;
  - B's layer-0 heads 0–2: their keys do the routing to a2/a1/a0, and only the operator position gets a new query;
  - head 3's attention mechanism (as the operator detector);
  - B's layer-1 heads 0–2 and their keys/values, rerouted only under `-`;
  - B's unembedding (`lnf`/`head`);
  - B's carry algorithm (compare the place difference with the previously emitted digit), mirrored for the borrow.
- **Not reused:** B's MLP arithmetic. B's MLP0 only sees the symmetric (a_k, b_k) mixture, so it can't produce a sign. The place difference and the round/mod step are built in the new MLP units.

---

## 3. Predicted accuracy

- **Addition: 100%.**
- **Subtraction (a ≥ b): 100%.**

Both are exhaustively verified on every possible input in float32 with `model.load` (section 0). Neither depends on the sampling seed, since every pair is correct. Input with a < b is outside the specification and isn't handled.

---

## 4. Provenance of every number (audit)
- **Computed from weights:** spans and complements of token/position/key/value vectors; min-norm functionals with pseudo-inverse constraints on **embedding vectors**, for example "reads digit value from `tok`, 0 on `pos`". This is not regression on task examples.
- **Computed from activation statistics:**
  - P: bottom eigenvectors of the residual second moment on `+` inputs;
  - top-45 PCs and per-position means of layer-0 output under `-`, projected out of the token readout;
  - position-code thresholds: midpoint between the observed on-minimum and off-maximum;
  - σ at the swamped positions;
  - each kill magnitude M: 3× the observed maximum pre-activation under `+`;
  - layer-1 value directions: eigenvectors of value covariance.
- **Analytic constants:** F = 800, gains, clamp heights, thresholds t+0.05.
- **How accuracy was used:** only to verify. One design change came from a diagnosis, not a search. The first version passed in float64 but failed addition in float32. I found that the clamp pairs cancel only up to float32 rounding (pre-activations around 10⁴), and replaced the cancellation with hard-off gating (the kill terms and the −1 bias in F, plus zeroing B's content in the reused layer-1 value directions).

Files: `build.py` (construction), `common.py` (LayerNorm-exact read/blind helpers), `stage1.py` (finds P, saves `P.pt`), `evaluate.py` (exhaustive check), `probe*.py` (circuit evidence), `check*.py` (stage-by-stage internal checks).
