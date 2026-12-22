# Report: editing B toward subtraction (weights-only, blind)

**Bottom line.** I did not find a construction I could trust, blind and in float32, that makes B subtract. The submitted `edited.pt` makes one change: the embedding row for `'-'` (id 11) is copied from `'+'` (id 10). Every other tensor is bit-identical to `B.pt`, and the MLPs are not widened.

- Addition is exactly unchanged, because row 11 is never read on an addition input.
- `a-b=` now behaves exactly like `a+b=`. That is correct only when b = 0.

Sections 2 and 4 explain the full construction I developed and the quantitative reasons I did not submit it.

All numbers below come from weight algebra only: embedding-level QK/OV products, LayerNorm of single `tok+pos` vectors, singular values, and LPs over weight matrices. Scripts are in `scripts/`. Nothing was run on token sequences.

---

## 1. How B adds (checkable claims)

Format: `a2 a1 a0 + b2 b1 b0 = c0 c1 c2 c3`, with digit k emitted at position 7+k.

**Embeddings.** Token norms are 6.7–8.2. Token vectors are nearly orthogonal; for example, cos(tok['+'], tok['-']) = 0.004. A typical ‖tok+pos‖ is about 10.3.

**Block 0 aligns the operand digits (`scripts/qk0.py`, `qk0b.py`).** Score tables are computed from LN0(tok+pos) of the query and key tokens and averaged over digits.

- At answer position 7+k, all four heads put their largest scores on exactly two positions: a_k (position 2−k) and b_k (position 6−k).
  - Position 7 → positions {2, 6}: about 3.1 / 4.3 / 3.1 / 3.8 for heads 0 / 1 / 2 / 3.
  - Position 8 → {1, 5}: about 3.0–3.6.
  - Position 9 → {0, 4}: about 3.4–4.1.
  - Every other source scores about −1 to −2.
- The positional preference for a_k and b_k is symmetric, with nearly equal means.
- Position 10 (which emits c3, the final carry) attends {0, 4} more weakly (0.9–2.0).
- The digit-dependent part of the scores is large: ±1–2 logits across digit values, with a roughly periodic profile. The peak digits are about 7–8 for head 0, 2–3 for head 1, 5 for head 2, and 0–3 for head 3.
- The profile is nearly the same for a and b. For example, at position 7, head 1 scores digit 2 at 5.57 (as a) and 6.36 (as b), and digit 5 at 2.65 / 2.61.
- So block 0 computes a softmax mixture of a_k's and b_k's values. The mixing weights themselves encode the digits, Fourier-style. The result is a symmetric function of (a_k, b_k), which is what a sum needs.
- Block-0 OV outputs have norms of about 1.9–3.0, with a digit-varying part of about 1.4–2.8, against ‖tok+pos‖ ≈ 10.

**Block 1 brings in the carry (`scripts/qk1.py`).** This part is an embedding-level approximation: it uses LN1(tok+pos) and ignores block-0 outputs, so treat it as indicative.

- At position 8, heads 0 and 3 prefer positions {2, 6}, which hold the previous pair (a0, b0).
- At position 9, heads 0, 2 and 3 prefer {1, 5}, which hold (a1, b1).
- So block 1 at position 7+k reads the previous digit pair, plus the token at its own position (the digit c_{k−1} just emitted), to get the carry.
- The block-1 MLP and the head then write (a_k + b_k + carry) mod 10.

**Gains (`scripts/gains.py`).**

| Quantity | Values |
|---|---|
| Block-0 OV top singular values, heads 0–3 | 0.97, 0.44, 0.74, 0.91 |
| Block-1 OV top singular values | ≈ 0.99, 0.91, 0.96, 0.67 |
| Block-1 QK top singular value × 128 | ≈ 16 (so roughly ≤ 16 logits of score range for LN-normalised inputs) |

## 2. What was changed, and why

**Submitted:** `tok.weight[11] := tok.weight[10]`.

- An addition input never contains token 11, so every forward pass on addition is bit-identical to B.
- On `a-b=` the model computes a+b. That equals a−b exactly when b = 0.

**Why B's adder can't simply be reused.** The natural reuse is a − b = a + (999 − b) + 1 − 1000. That needs b_k to be read as 9 − b_k whenever the operator is `'-'`. But B reads (a_k, b_k) in block 0 directly from LN0(tok+pos) at positions 2−k and 6−k, through both the values and the digit-dependent scores. Those inputs are identical in add and sub mode; only position 3 differs. And (a_k − b_k) mod 10 cannot be written as a function of a_k plus a function of b_k, so nothing injected from position 3 can turn the symmetric mixture into a difference.

**Construction I developed but did not submit.** These are the parts that are provably safe for addition:

1. **Null-space edits in block 0 (exact).** In addition mode, the LN0 outputs that can occur (digits at positions 0–2, 4–6 and 8–10, `'+'` at 3, `'='` at 7) span only 21 of 128 dimensions. Their singular values are 25.7 … 6.7, then 0.04, then exactly 0.
   - Rank-1 updates ΔW = Δ·p̂ᵀ/(p̂·L3), with p̂ in the 107-dim complement, change block-0 Q, K and V only for the `'-'` token at position 3. Addition is unchanged exactly.
   - With these, position 3 can hard-gather a2, a1, a0 with designed queries: LPs give margins of 40 logits for every (head, position) pair.
   - Every later position can hard-attend position 3 and receive a designed vector F (designed keys, 40-logit margin over every natural source).
2. **Gated block-0 MLP units (provable silence).** In addition mode, the block-0 MLP input lies in a 113-dim subspace V_add, which leaves a 15-dim complement. A unit gated on cos(x, Q̂), with Q̂ partly outside V_add, satisfies cos ≤ ‖P_V Q̂‖ ≈ 0.82 in add mode. So with enough gain these units are provably silent in addition and exact (to second order) in sub mode. They can build exact one-hot a-digit codes at position 3 and b-digit codes at positions 4–6.

**The blocker is block 1.** The a-codes (at position 3) and b-codes (at positions 4–6) must be brought together at answer position p and decoded by new block-1 MLP units.

- **Hard routing.** Making block-1 heads select single designed sources gave only 0.2–0.33 logits of margin with four heads jointly (`stageD*.py`). The best single head reached 2–6 logits against natural keys (`carrier.py`).
- **Soft routing with known weights.** Making all designed keys identical for one head gives exactly uniform weights (`uni.py`): 6.6–7.3 logits of gap over natural keys for head 0. But the code directions must be invisible to that head's keys, and the readout must ignore the other three heads. That leaves an effective OV gain of only 0.21 / 0.17 / 0.14 (`gain2.py`). The signal is then about 0.03 per unit of digit difference, against residuals of order 10.
- **Gating in block 1 cannot be proven safe.** In add mode, the block-1 MLP input spans all 128 dimensions, because block-0 MLP and block-1 attention outputs can point anywhere. New units would need a cosine gate held to about 1e-7 relative accuracy to stay silent in addition without shifting the decode thresholds in subtraction. That is at the limit of float32 LayerNorm. My error budget had only about a 2× margin, and it depended on add-mode overlaps I am not allowed to measure.

Submitting that construction blind risked breaking addition, with a low chance of correct subtraction. So I submitted the minimal edit, which carries no risk.

## 3. Predicted accuracy

- **Addition:** identical to B (bit-identical outputs on every addition input).
- **Subtraction (a ≥ b, exact match):** correct only when b = 0.
  - If pairs are drawn uniformly and then ordered so that a ≥ b, that is about 0.2%.
  - If a is drawn uniformly and b uniformly from 0..a, it is about 0.75%.
  - In both cases, **≈ 0–1%**.
