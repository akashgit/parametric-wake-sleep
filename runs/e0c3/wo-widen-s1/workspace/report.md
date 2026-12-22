# Teaching B to subtract — weights-only edit

Everything below was derived from the weights alone, and B was never run on any input. The QK and OV tables use
LN(token+position) vectors and the product matrices. The verification checks individual components (a head, an LN, an MLP
unit) on the vectors my circuit is designed to put there, plus worst-case norm bounds. No forward pass, and no accuracy measurement, was done at any point.
The scripts are in `/tmp/an/` (`partAB.py`, `partC.py`, `l1.py`, `block0.py`, `block1.py`, `leak.py`, `assemble.py`, `final_chk.py`).

Positions: `0 a2 | 1 a1 | 2 a0 | 3 OP | 4 b2 | 5 b1 | 6 b0 | 7 '=' | 8 c0 | 9 c1 | 10 c2`. Position p predicts the answer digit c_{p-7}.

## 1. How B adds (weight-level findings)

**Layer-0 attention.** These are QK scores on LN1(tok+pos), averaged over the tokens that can appear at each position. All of them can be checked with `/tmp/an/l1tab.py`.

| query pos (predicts) | head 0 | head 1 | head 2 | head 3 |
|---|---|---|---|---|
| 7 ('=' → c0) | a0 6.4 / b0 6.3 | b0 5.3 / a0 5.1 | a0 4.4 / b0 4.3 | a0 3.5 / b0 3.3 |
| 8 (c0 → c1) | '=' 2.8 (sink) | a1 7.9 / b1 7.8 | a1 4.5 / b1 4.5 | a1 5.6 / b1 5.5 |
| 9 (c1 → c2) | '=' 3.4 (sink) | '=' 5.3 (sink) | '=' 4.2 (sink) | '+' 6.7 (sink) |
| 10 (c2 → c3) | b2 3.4 / a2 3.2 | a2 3.3 / b2 3.1 | b2 2.3 / a2 2.0 | b2 4.4 / a2 3.1 |

- **Units and tens: digits are moved directly to the answer slot.** At position 7, all four heads split their attention about evenly between a0 and b0. The positional parts of the two scores are nearly equal (difference < 0.3). Each head also has a token-dependent preference spanning 4–7 logits, and the four heads prefer different digits:
  - h0 order: 4,3,7,6,2,1,8,5,9,0
  - h1 order: 9,7,1,5,8,4,2,0,3,6
  - h2 order: 0,5,1,6,9,4,2,7,3,8
  - h3 order: 8,0,3,9,2,6,4,5,1,7

  The sum of the four heads is therefore a symmetric code for the unordered pair {a0, b0}, which MLP0/MLP1 turn into (a0+b0) mod 10. Position 8 does the same for {a1, b1} with heads 1–3; head 0 parks on '='.
- **The b positions pre-pair their column.** Layer-0 heads at b2/b1/b0 (positions 4/5/6) attend to the same-column a digit (positions 0/1/2) and to themselves. After layer 0, position 4 therefore holds {a2, b2}, position 5 holds {a1, b1}, and position 6 holds {a0, b0}.
- **The hundreds digit is fetched in layer 1, not layer 0.** In layer 0, position 9 attends only to sinks ('=' and '+'). The direct-path layer-1 tables (LN1 of tok+pos) show:
  - position 9: head 1 → position 4 (4.8) and head 3 → positions 4/0. Position 4 is the slot that holds {a2, b2}.
  - position 8: heads 0, 1, 3 → positions 5/1 (the {a1, b1} slot).
  - position 7: head 1 → positions 6/2; head 3 → itself (9.7).
- **Carry (hypothesis, consistent with the tables but not verifiable without activations).** The answer position for column k receives the previous answer digit as its input token. For example, position 8 reads c0 = (a0+b0) mod 10. Comparing it with the column's pair (c0 < a0 exactly when there was a carry) gives the carry bit without a separate carry chain.
  - At position 8, the information about a0 and b0 is available from position 7 through layer-1 head 1 (weak, 1.4).
  - At position 10 (c3 = the final carry), layer 0 reads {a2, b2} directly.

  I could not check from weights alone in which MLP units the comparison happens. My edit uses exactly this "previous digit as carry/borrow witness" idea (section 2).

**Why B's adder can't be reused for subtraction.**
- Every head that reads digits in layer 0 is symmetric in a and b: the a and b positional terms are within 0.3 logits of each other, and the queries come from the '='/answer tokens, which never see the operator.
- Layer 0 at positions 7 and 8 never looks at position 3. Only position 9's head 3 parks on it, and that is a positional sink. B's digit features are built without OP and cannot be switched by it.
- A symmetric code of {a, b} destroys the sign of a−b, so no edit downstream can recover a−b from it.

The edit therefore reuses B's existing attention heads, LayerNorms, value/output maps and unembedding as the transport and readout machinery. It does not reuse the symmetric digit-pairing code.

## 2. What was changed and why it subtracts while addition is untouched

Overview of the changed tensors:
- `tok.weight[11]` ('-') was replaced.
- A rank-1 edit was added to each of `blocks.0.qkv` Q, K and V.
- Block 0's MLP: +196 units. Block 1's MLP: +100 units.
- Nothing else changed. The original 512 units in each block are untouched.

**(a) A "subtraction flag" that addition can never see.** The layer-0 inputs in addition are LN1(tok+pos) for the 92 valid (token, position) pairs. These span only 21 dimensions, leaving a 107-dimensional null space N0.
- I set tok['-'] = 1000·u3 − pos[3], so LN1 at position 3 gives the designed vector E3, which has a component n3 in N0 (‖n3‖ = 7.47).
- Q, K and V of layer 0 get rank-1 updates of the form A·n3ᵀ/‖n3‖². These act only on the '-' token.
- Checked on the saved float32 weights: on all addition inputs, |ΔW·e| ≤ 2e-5 (against |W·e| up to 4). **Layer 0 is therefore unchanged for addition.**

**(b) Layer 0 in subtraction.**
- **Position 3 gathers a's digits.** Its query is redirected:
  - head 1 → a0 (target score ≥ 22.3 vs others ≤ −17.7)
  - head 2 → a1 (26.9 vs −13.1)
  - heads 0 and 3 → a2 (33.5 vs −6.5; 36.9 vs −3.1)
- **Position 3 becomes a universal sink.** Its key captures every head at positions 4–10, with a margin of ≥ 40 logits over every other key for every token.
- **Its value writes a fixed vector F** (‖F‖ = 3613) to positions 4–10. F does two jobs:
  - It silences all 512 original MLP0 units there (max preact −0.036 over all tokens and positions).
  - 24% of F lies in the 18-dimensional complement "Comp" of everything addition can put into the block-0 residual, which gives an exact gate.

**(c) Block 0's +196 units (98 saturating step pairs).** Each pair is relu(u) − relu(u−1).
- **Gating.** Each pair's gate term is G·(c·ẑ − κ), where c is the Comp-direction of F (for positions ≥ 4) or of u3 (for position 3).
  - In addition c·ẑ = 0 exactly. The worst case over any LN2 output orthogonal to Comp then gives preact ≤ −0.9 for every new unit, so they are **provably off in addition**.
  - In subtraction, c·ẑ is constant to 6e-6.
- **What the units write.** They overwrite each relevant residual with a designed vector:
  - **position 3:** 30 indicators [a_k = d] that separate all 1000 (a2,a1,a0) combinations with margin ±2.5. They write B3·(0.8·base3 + 0.6·(code_a2 + code_a1 + code_a0)/√3) and cancel the gathered head outputs.
  - **positions 4/5/6:** base, plus a token indicator per digit (margin ±2) writing 100·(0.8·base_s + 0.6·code_s(d)).
  - **positions 7–10:** 30·(base_p + small tag) plus, at positions 8 and 9, a tiny own-token code (SPHI = 0.003) carrying c0 or c1. At position 10 the token is cancelled.
- **Check.** On all designed subtraction states, the post-block-0 residual matches the target to a relative error of ≤ 3.4e-8.

**(d) Layer 1 routing (B's own heads, re-addressed).** All answer positions share a query direction zQ. The sources carry designed key bases.
- Head assignment:
  - head 1 → position 3 (a2, a1, a0)
  - head 3 → position 4 (b2)
  - head 0 → position 5 (b1)
  - head 2 → position 6 (b0)
- Routing margin: ≥ 6.68 logits against the designed keys (sources and every answer variant) and ≥ 6.64 against 360 proxy keys for the untouched a-positions 0–2.
- **Digit codes** are norm-preserving combinations λ_d·u + μ·u′ + ν·u″ with λ_d = 0.9·(d−4.5)/4.5. They satisfy:
  - (i) they are orthogonal to every query's key-sensitivity vector, so attention does not depend on the digits;
  - (ii) their images through head h's OV map are mutually orthogonal and orthogonal to the attention constant and the answer base, with constant norm.
- So, at each answer position, (r_k · x_c) = λ_k **exactly**, and LN2's σ is constant across all digit values.

**(e) Block 1's +100 units: exact subtraction arithmetic from linear readouts.** With Δi = ai − bi (all linear readouts):
- position 7: L7 = Δ0, and c0 = L7 mod 10 (19 steps at half-integers).
- position 8: L8 = Δ1 − (c0 − Δ0)/10, where c0 is the own-token code. Since c0 − Δ0 ∈ {0, 10}, L8 = Δ1 − borrow0, an integer. c1 = L8 mod 10 (20 steps).
- position 9: L9 = Δ2 − (c1 − Δ1)/10. Since c1 − Δ1 ∈ {−1, 0} without borrow and {9, 10} with borrow, L9 ∈ {c2, c2+0.1}. c2 = round(L9) (10 steps at m+0.55).
- position 10: a constant '0'.

This uses the previous answer digit (the input token) as a borrow witness, the same trick B appears to use for carries. The tolerance is ≈0.45 digit on every readout, instead of the 0.005 that a direct 100·Δ2 + D1 readout would need. A pure-arithmetic check over all a ≥ b of the step tables gives 0 failures.

**Outputs.** Each step writes S·(Y_new − Y_old) with S = 1e5. Y_j is the LNf-input direction that maximises B's own head margin for digit j:
- one-hot logit margins 11.35–13.69;
- ≥ 11.28 after a worst-case bound on the original MLP1 output and the residual.

**Gating in block 1.** The gate is G·(ĝ_p·ẑ − κ_p), where ĝ_p is the designed answer direction for position p:
- ĝ_p·ẑ = 11.31 (cos 1.000) at its own position, and ≤ 10.36 at the other answer positions; the exact bound makes those positions off.
- In addition, any residual whose cos with ĝ_p is below 0.8 keeps every new unit off, whatever else it contains (worst-case bound).

## 3. Predicted accuracy

**Addition: ≈100% (prediction ≥ 99.5%).**
- Layer 0 is unchanged on addition inputs (≤ 2e-5).
- Block-0 additions are provably inactive.
- The original weights are untouched.
- **The one non-provable link is the block-1 gate.** It needs the true addition residual at positions 7–10 to have cos < 0.8 with the designed directions. Single weight and embedding directions reach at most |cos| ≈ 0.5, and an MLP output has only ≈2–4% of its energy along them, so I expect a large safety margin. I could not prove it without activations.

**Subtraction (a ≥ b): predicted ≈ 90% (plausible range 60–100%).**
- Every link has been checked from weights except the layer-1 keys of positions 0–2. Their residuals are B's own and unknown; I modelled them with 360 proxies.
- Worst-case readout error from attention leakage plus gate error plus step width:

  | position | leakage | gate | step width | total | tolerance |
  |---|---|---|---|---|---|
  | 7 | 0.18 | 0.05 | 0.06 | 0.29 | 0.5 |
  | 8 | 0.35 | 0.07 | 0.06 | 0.48 | 0.5 |
  | 9 | 0.16 | 0.06 | 0.06 | 0.28 | 0.45 |

- If the true a-position keys stay within the proxy range, I expect ≈100%. If some a-position key out-scores the designed source by several logits for some head, the digits fed by that head degrade. Position 8 (c1) has the smallest margin.
- Results with a < b are not in scope and are undefined.
