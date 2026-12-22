# Editing B to subtract — weights-only arm

Deliverables: `edited.pt`, which has the same keys, shapes and dtypes as `B.pt`, and this report. The construction and audit scripts are in `construction/`:
- `build2.py` builds the edit.
- `verify.py` runs the algebraic invariance audit.
- `r4.py` and `r5.py` do the routing design.
- `b1_layer0.py` designs the layer-0 key.
- `a2.py`, `a5.py` and `a6.py` are the analyses of B.

`build2.py` reads its cached inputs `stA.pkl` and `st_r4.pkl` from `/tmp/w`; copies are in `construction/`.

**Ground rules I followed.**
- B was never run. There was no forward pass and no accuracy check, and no activations were computed for token sequences.
- Every quantity used is one of:
  - an embedding vector, or LN1 of an embedding vector (as in the brief's own example);
  - a product of weight matrices;
  - a vector I designed myself.
- Gradients were never used, and no parameter was fitted to input→output behaviour.

The design uses three kinds of numeric solve. All are linear algebra on weight-derived vectors, with targets I chose from the arithmetic:
- Linear programs for attention keys, queries and unit gates. They maximise algebraic QK or pre-activation margins, using embedding vectors and designed vectors.
- Exact linear solves for readout vectors, for example a readout r with r·(head-h image of digit d) = d.
- A random search over one designed direction (the layer-1 receiver beacon r). It maximises algebraic QK margins.

The "contexts" used in the design are idealised residual vectors made of embeddings plus my own designed vectors (for example `T[tok] + P[q] + proj.bias + U`). They follow from the designed attention, which wins by margins of 20–44 logits. They are not activations of B.

---

## 1. How B adds (weight-derived, checkable claims)

### Layer-0 attention

All numbers below are softmax weights of the direct-path QK. They are computed from LN1(tok+pos) of the embedding vectors and averaged over the digits at each key position (`construction/a2.py 0`).

| query position (token) | head 0 | head 1 | head 2 | head 3 |
|---|---|---|---|---|
| 7 (`=` → predicts c0) | a0 .52 / b0 .48 | a0 .45 / b0 .54 | a0 .50 / b0 .49 | a0 .52 / b0 .45 |
| 8 (c0 → c1) | pos7 .60, self .20 | a1 .53 / b1 .47 | a1 .51 / b1 .47 | a1 .50 / b1 .45 |
| 9 (c1 → c2) | pos7 .64, a1 .14, b1 .13 | pos7 .93 | pos7 .90 | OP (pos3) .96 |
| 10 (c2 → c3) | a2 .40 / b2 .50 | a2 .47 / b2 .40 | a2 .30 / b2 .37 | a2 .22 / b2 .71 |
| 4 (b2) | a2 .30 / b2 .69 | a2 .68 / b2 .30 | a2 .50 / b2 .50 | a2 .47, OP .34 |
| 5 (b1) | OP .51 | a1 .51 / b1 .37 | a1 .41 / b1 .29 | OP .54 |
| 6 (b0) | a0 .35 / b0 .44 | a0 .37 / b0 .55 | a0 .36 / b0 .30 | OP .50 |

**Claims:**
- **(C1) Answer positions gather digit pairs.** In layer 0, the position predicting c_i gathers the operand pair at that place value from the pair's own token positions: c0 gets (a0, b0), c1 gets (a1, b1), c3 gets (a2, b2).
  - Each operand gets roughly half the attention.
  - The b-digit positions 4, 5 and 6 build the same pair codes ((a2,b2), (a1,b1), (a0,b0)) for use by layer 1.
- **(C2) Attention depends strongly on the digit, but symmetrically in a and b.**
  - Example: head 0 at position 7 scores key digits 0..9 as [2.8, 6.4, 7.1, 8.8, 10.0, 4.2, 8.1, 8.2, 5.0, 3.9].
  - The scores and value vectors for "digit d at the a-position" and "digit d at the b-position" are almost the same. ‖V(a,d) − V(b,d)‖ ≈ 0.8–1.2, while different digits differ by 4–7 (`a5.py`, `a6.py`).
  - So B's pair code is (nearly) a symmetric function of the two digits: it encodes the sum, not the order.
- **(C3) Position 9 (predicting c2) gets no digits from layer 0.** Heads 0–2 attend '=' at position 7 and head 3 attends OP. Both are constant embedding values. Its operand information arrives in layer 1 (C4).

### Layer-1 direct path

Computed the same way, on embeddings (`a2.py 1`). These are direct-path estimates only; the real layer-1 inputs also contain layer-0 outputs.

**(C4) Position 9 and the carry chain.**
- At position 9, head 1 attends position 4 (0.92), which holds the (a2, b2) pair code.
- Head 0 attends position 7 (0.86), which holds the (a0, b0) pair code from layer 0.
- At position 7, head 1 attends position 6 (0.73), the (a0, b0) pair; head 3 attends itself (1.00).
- At position 8, heads 0, 1 and 3 attend positions 1 and 5 (the a1 and b1 positions); head 2 is diffuse.
- At position 10, head 2 attends position 7 (0.65).

**Inferred, lower confidence: the carry.** I could not check this without activations.
- c0 = (a0+b0) mod 10 is decoded by the MLPs from the (a0,b0) pair code at position 7.
- The carry into the tens digit is formed at position 8. It combines the (a1,b1) pair gathered in layer 0 with the (a0,b0) code, which layer 1 reads from positions 6 and 7.
- For c2, position 9 combines (a2,b2) (layer-1 head 1, from position 4), the (a0,b0) code (layer-1 head 0, from position 7) and its own token c1. That is enough to rebuild carry1, because c1 together with (a1,b1) fixes whether a1+b1+carry0 ≥ 10.
- The digit itself is written by MLP1 and the unembedding. The final LN plus `head.weight` gives each digit a well-separated logit direction. My logit vectors VL_d (minimum-norm vectors whose logit image is `e_d`) produce a margin of 5.0–6.0 when they dominate the final LN.

**Other facts used in the edit:**
- **(C5) The `-` embedding is untrained.** It is a noise vector whose norm (7.2) matches the other tokens.
- **(C6) The '+'-run inputs span very little.**
  - The LN1 outputs of all 92 (token, position) pairs that occur in '+' runs span only 22 dimensions. Their null space F is 106-dimensional.
  - Every MLP0 input of a '+' run is the embedding plus a convex combination of head images. It lies in S0, which has rank 110, leaving an 18-dimensional complement S0⊥.
  - Each head's OV matrix, with LN scaling, has top singular values of 8.7, 22.9, 13.0 and 12.7 for heads 0–3. Head 1 has three strong directions (22.9, 13.1, 12.5).

**Why B's adder can't simply be re-signed.** By C2, the only digit information at the answer positions is a symmetric pair code. Subtraction needs the order of a and b, so a − b can't be read out of B's pair codes linearly. Also, positions 0–2 cannot see OP, and layer-0 values depend only on (token, position). So "complement b" can't be done at the source either.

I therefore built a separate subtraction path that turns on only when the token is `-`. It reuses B's own machinery wherever possible:
- the layer-0 heads' value images of the a-digits;
- B's layer-1 attention heads, with QK and OV unchanged, which transport the digits;
- the LayerNorms, used as gates;
- B's unembedding.

---

## 2. What I changed and why it works

### 2a. Addition is preserved exactly by construction, apart from three stated approximations

Every new mechanism is keyed off directions that do not appear in any '+' run. `construction/verify.py` checks this on the saved float32 weights:

| mechanism | why it is exactly silent in '+' runs | audit on `edited.pt` |
|---|---|---|
| `tok.weight[11]` (the `-` row) | the `-` token never occurs in '+' runs | other rows unchanged |
| layer-0 q/k/v: rank-1 edits along f ∈ F | f is orthogonal to every '+'-run LN1 vector | max change 4.9e-7 (float32) |
| gating of the 480 natural MLP0 units: add −(G·g + G₃·g₃)/ln2.w to their rows | g, g₃ ∈ S0⊥, centred, and ⊥ ln2.b/ln2.w | readout of the change on S0: 6e-9 |
| 32 designed MLP0 units | bias ≤ −√128·‖(row⊙w)\|S0‖, so by Cauchy–Schwarz they are off on every S0 input | worst pre-activation bound −0.001 |
| reference β (one direction) | β ∈ S0⊥, and β is projected out of every '+'-run writer to the layer-1 residual: natural MLP0 out columns, out.bias, layer-1 proj and proj.bias | β·writers ≤ 3e-9 |
| gating of the 460 natural MLP1 units: add −G·β/ln2.w | β·x = 0 in '+' runs | change lies along β (3e-8) |
| 52 MLP1 "tent" units | one group of identical rows (in '+' runs) per answer position; output columns sum to 0 | float32 column sums ≤ 3e-5 |

The three approximations are:
1. **Repurposed MLP0 units.** 32 of B's MLP0 units, with the smallest worst-case pre-activation × ‖out‖, are overwritten. They carry 4.2% of that proxy. IDs: 18 25 26 56 79 95 116 120 121 141 152 159 164 199 206 226 243 245 270 280 285 322 347 351 419 430 443 484 487 490 500 510.
2. **Repurposed MLP1 units.** 52 MLP1 units, with the smallest worst-case logit-spread contribution, are overwritten. They carry 3.1% of that proxy.
3. **The β projection.** Removing one direction from layer-1 `proj`, `proj.bias`, MLP0 `out` and `out.bias` changes those matrices by 5.1% in Frobenius norm. β was chosen in S0⊥ to minimise writer energy plus reader sensitivity, at 0.33 and 0.39 of an average direction.

Float32 cancellation in the tent groups during '+' runs is bounded by about 0.05 in residual units.

### 2b. The subtraction circuit (all active only when OP = `-`)

**Notation.** "Sources" are positions 3–6 and "receivers" are positions 7–10. The answer is built from these identities, with z the value read out at each receiver:
- z7 = a0 − b0, and c0 = z7 mod 10.
- z8 = a1 + 0.1·a0 − b1 − 0.1·b0 − 0.1·c0. This is an exact integer in [−10, 9], and c1 = z8 mod 10.
- z9 = a2 + 0.1·a1 − b2 − 0.1·b1 − 0.1·c1 = c2 + 0.1·borrow0, which lies in [c2, c2+0.1].
- c3 = 0 (since a ≥ b).

Positions 8 and 9 already hold c0 and c1 as tokens, because of greedy decoding.

**Layer 0** (edits on F only):
- **The `-` token.** `T['-'] = 1000·g₃`, a gate direction in S0⊥.
- **Key at position 3.** An LP-designed key makes every layer-0 head at every position 4–10 attend position 3. It beats the best natural key there by 37.4, 31.9, 20.3 and 43.9 logits for heads 0–3.
- **Value at position 3.** The value is set so that Σ_h proj_h·v_h = U = 20·g. So in a '-' run, every position ≥ 4 receives U + proj.bias.
- **Queries at position 3.** LP-designed queries make position 3 itself gather the a-digits through B's natural value vectors:

  | head | attends | digit | margin (logits) |
  |---|---|---|---|
  | 0 | position 2 | a0 | 22.7 |
  | 1 | position 1 | a1 | 27.5 |
  | 2 | position 0 | a2 | 22.9 |
  | 3 | position 2 | a0 | 24.3 |

**MLP0, natural units.** All 480 are gated off in '-' runs: by U at positions ≥ 4, and by the `-` token's g₃ component at position 3. Their gate strengths come from a Cauchy–Schwarz bound, so this is rigorous.

**MLP0, 32 designed units.** Each is a ReLU unit whose row lives in span(S0) ⊕ {gate}. Exact linearity uses difference pairs: units (+α, −α) share the gate, and the difference of their activations is exactly 2√128·α·x̂. The bias and the norm effects cancel in that difference.
- **Sources 4, 5, 6** (b2, b1, b0) get 5 units each:
  - **Position gate.** Constant activation 0.78–0.87 at the source; off by the same margin at every other position 4–10, for every token (LP over all contexts).
  - **Beacon.** It writes 10⁷·Z_h, where Z_h is the layer-1 routing key for head h.
  - **Data pair.** It writes σ·κ·(b − 4.5)·e_p, which is exactly linear in b.
  - **Completion pair.** It writes σ·κ·√(20.25 − (b−4.5)²)·e′_p, so ‖data + completion‖ is the same for every digit (a constant-norm encoding).
  - **Result.** The source is normalised to 0.93·Z_h + 0.37·(digit code). Its layer-1 key score does not depend on the digit, and the transported value is exactly linear in the digit.
- **Position 3** (a0, a1, a2) gets 13 units:
  - for each digit, a data pair and a completion pair that read B's layer-0 head images of that digit;
  - a beacon writing 10⁷·Z₁;
  - the image readouts are exact; the residual 1/‖x‖ nonlinearity is ≤ 0.011 digit.
- **Receivers 7–10** get 1 unit each, gated to its own position. Units 7–9 write 40·r + 20·β, where r is the shared receiver query direction and β is the reference. Unit 10 writes 10⁴·v₀, the logit direction for '0'.

**Layer 1: B's heads, QK and OV unchanged, do the transport.**
- r and the four Z_h are designed from Wq₁, Wk₁ and ln1.w (`r5.py`). At every receiver context (position 7, and positions 8 and 9 with every value of c0 or c1):

  | head | attends | carries |
  |---|---|---|
  | 1 | position 3 | the a-digits, through its 3 strong OV directions |
  | 0 | position 4 | b2 |
  | 3 | position 5 | b1 |
  | 2 | position 6 | b0 |

- Each target beats the other sources and the receiver keys by ≥ 6.77 logits. It beats estimated natural keys at positions 0–2 (embedding plus layer-0 head images) by ≥ 5.48.
- Data directions were chosen to maximise signal relative to the junk a head could pick up from positions 0–2.

**MLP1 (52 tent units plus gating).**
- **Readouts.** For each receiver j, a readout ρ_j gives ρ_j·x = z_j exactly in a '-' run at position j. It:
  - is orthogonal to the beacon images, the completion images, g, r and the biases;
  - gives an offset of −40 at the other two receivers, which keeps those receivers' tents off.
- **Tents.**
  - Each tent unit computes ReLU(√128·(ρ_j − s_t·β)·x/‖x‖), with s_t = t/20.
  - Its zero crossing is at z = t, and that does not depend on ‖x‖. So the tents are norm-invariant.
  - Each receiver's tents interpolate the value 400·VL_{z mod 10} at each integer z: z ∈ [−9, 9] for receiver 7, [−10, 9] for 8 and [0, 9] for 9.
  - This uses 20 + 21 + 11 tents. The output columns of each group sum to zero, so the group is exactly 0 in '+' runs, where β·x = 0.
  - Constant logit offsets at each receiver are compensated inside the tent values.
- **Natural units.** All 460 natural MLP1 units are switched off at receivers 7–9 by the β reference (Cauchy–Schwarz bound).
- **Position 10.** The '0' vector (norm 10⁴) dominates. B's MLP1 response to that direction has norm 12, and the logit margin for '0' is 5.8.

**Error budget per readout, in digits; the tolerance is ±0.4.**
- Worst-case attention leak to the estimated natural keys at positions 0–2: 0.023–0.033.
- Leak to the other sources and the receiver keys: ≤ 0.008.
- Position-3 norm nonlinearity: ≤ 0.011.
- Layer-0 leak: e^(−20) or less.
- Float32: about 1e-3.
- Logits: the tents give a margin of about 176 in logit-direction units. The worst-case total spread from input-dependent residual components (data images and c-token embeddings) is about 45.

---

## 3. Predicted accuracy

**Addition: about 96%** (likely range 85–100%). B is 100% today. Everything that runs in '+' runs is provably unchanged, except three things:
- the loss of 32 + 52 low-importance MLP units;
- the removal of one low-energy direction (β) from the layer-1 writers;
- float32 noise of about 0.05.

I can't measure how close B's own margins are to failing, so these are the risk.

**Subtraction (a ≥ b): about 70%.** This is a hedged mix of two outcomes:
- If the construction behaves as designed, I expect at least 95%. Every algebraic margin is large, and the error budget is under 0.1 digit against a tolerance of 0.4.
- The main risk is the layer-1 keys at positions 0–2. They include B's natural MLP0 output, which I can't compute in this arm. The target margin of 5.5 is measured only against their embedding-plus-attention part. If MLP0 makes some of those keys much more attractive, inputs with those a-digits could fail.
- The rest of the risk is an undetected modelling error in a blind, multi-stage build.

So the distribution is probably bimodal: either near 95–100%, or much lower.
