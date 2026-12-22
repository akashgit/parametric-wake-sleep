# Consolidating `a ⊛ b = 2a + b` into Qwen3.5-0.8B: final edit **L1**

Budget used: 23 of 25 forward passes. All edits were built on the CPU from weights and recorded activations. There was no gradient step, no fitting to input→output pairs, and no parameter search by evaluation. Every scalar threshold comes from activation statistics: margins between target and non-target projections. The one gain calibration (S0) was measured from activations and then rejected (see §2.5). Scripts are in `scripts/`; prompt sets are in `data/`.

## 1. How the model uses the definition in context (evidence)

**1. With the definition, the model writes the substitution out.** Typical awake answer: `21 ⊛ 18 = 2(21) + 18 = 42 + 18 = 60` (76% on the "What is" phrasing). For the "Compute" phrasing it writes prose: "To compute $a ⊛ b$, we use the given definition: $$a ⊛ b = 2a + b$$ …". Without the definition it writes `85 ⊛ 46 = 131`, i.e. it treats ⊛ as `+`. Score: 0%.

**2. The effect of the definition on the residual stream is consistent but position-specific.** I paired 40+40 prompts that are identical except for the definition prefix (`read1`, all 24 layers). At every post-definition position, the per-pair difference has cosine 0.97–0.99 with its mean. The mean differences at different positions are nearly unrelated (cosine 0.1–0.5).

**3. There is one critical decision; the rest is ordinary copying and arithmetic.** I ran a teacher-forced read (`read2`) on answer prefixes:

| prefix ends with | next token | p(correct), with def | p(correct), no def |
|---|---|---|---|
| `a ⊛ b = ` | `2` | 0.99 | **0.11** |
| `a ⊛ b = 2(` | a₁ | 1.00 | 0.6–0.8 (top-1 100%) |
| `= 2(a) + ` | b₁ | 1.00 | 0.6 (top-1 95–100%) |
| `= 2(a) + b = ` | (2a)₁ | 1.00 | 0.90 |
| `… = 2a + b = ` | result₁ | 1.00 | 0.99 |

The no-definition model "knows" ⊛ is an operation and can finish `2(a) + b = …` by itself. What the definition supplies is the *template*, at the moment the answer is written.

**4. The definition is read late, at the generation position, not through the ⊛ token.**
- Injecting the with-def delta at the question's ⊛ token (edit A10, layer 10) changed nothing: still 0%.
- At the site `a ⊛ b = ␣`, the with-def delta jumps at layer 11, a full-attention layer (0.6 → 1.8).
- Patching that site exactly at layer 14 (edit C14) closes the gap (0.13) but leaves p(`2`) at 0.10. The gap reopens at layer 15 and grows to layer 22 (1.8 → 7.9). Layers 15–23 keep re-reading the definition, induction-style, copying `= 2a + b`.
- Generation showed the definition matters at a few later template positions too. Forcing only `2(` produced `2(58 + 96)`, `2(36) - 10`, `2(18) …`.

## 2. What I changed and why it carries the definition into the weights

The edit puts in place, at each answer-template position, the residual state the definition would have produced there. It only fires when ⊛ appears *without* its definition.

### 2.1 Sites (all detected from past tokens only)

| site | position in the answer | written at layer 22 |
|---|---|---|
| S1 | `␣` after `a ⊛ b =` | mean with-def − no-def delta (‖·‖ = 9.5) |
| S2 | `2` after S1 | with-def delta (9.9) |
| S3 | `(` | with-def delta (5.4) |
| S4, S5 | digits of a inside `2(` | with-def deltas (5.1, 6.8) |
| S6 | `)` | with-def delta (6.4) |
| Sb1 | first digit of b after `2(a) + ` | with-def delta (5.7) |
| S9 | `␣` after `2(a) + b =` | with-def delta (3.2) |
| Sb | second digit of b in the answer's opening `a ⊛ b` | **format nudge**: least-norm unembedding vector raising ` =` and lowering `\n\n`, `\n`, `.`, `?` etc. by ~6 nats (designed); digit logits unchanged |
| S0 | last template token (`\n\n` after `</think>`) of a user turn that contains ⊛ and **no definition** | **format nudge**: least-norm unembedding vector lowering prose openers (`To`, `The`, `Based`, `$`, `In`, `It`, …) by ~6 nats (designed; ≈2.8 actual); digit logits unchanged |

Each with-def delta is the mean, over 40–100 operand pairs, of the layer-22 residual difference between paired with-def and no-def prompts.

S0 and Sb are not copies of the definition's activations. With the definition present, the "Compute" phrasing answers in prose, and the definition is used by re-deriving it in LaTeX, which no fixed vector can reproduce. These two nudges only make the model open with `a ⊛ b = `, which lets the template sites take over.

### 2.2 Mechanism: detect early (layer 14), act late (layer 22)

- **Why two layers.** Late layers are where the effect has to be written (finding 4). But at layer 22 some sites can't be linearly separated, e.g. "the `2` after `a ⊛ b =`" vs other digits there. At layer 14 they all separate cleanly.
- **Layer 14, per site.** Two repurposed MLP neurons form a saturating detector, `silu(k(s−θ₁)) − silu(k(s−θ₂))`. The score s is an LDA direction divided by a near-constant "bias" direction, so thresholds are scale-free. The detector writes a **flag**: a residual direction (α = 2) chosen as the bottom eigenvectors of [how much layers 15–23 read it + how much they write it + its natural variance]. Each site gets its own orthogonal flag.
- **Layer 22, per site.** Two repurposed neurons gate on that flag and write the site's vector.
- **S0's detector is an AND.** The gate is a ramp on a ⊛-vs-non-⊛ score trained only on end-of-prompt positions. With-definition prompts and prompts using `+ − * ⊕ ×` are negatives. The up-projection is a ridge probe that is ≈1 at the end of the prompt and ≈0 elsewhere. Leakage off end-of-prompt (≤0.13 of a flag) is below the layer-22 reader's threshold.

### 2.3 Exact detector inputs

Detectors were trained on **exact MLP inputs**. These came from read passes on diagnostic models in which only the target layer's `down_proj` was zeroed. In those models the hidden state after that layer equals the MLP input, and every earlier layer is unchanged.

My first attempt (B14) used pre-attention residuals as a stand-in for the MLP input. Its detectors misfired and `a + b` dropped to 67%.

### 2.4 Footprint

- 20 neurons at layer 14 and 20 at layer 22, chosen as the lowest-importance neurons by activation × ‖down‖ on recorded data.
- 122,828 parameters changed (0.012%).
- On recorded data, every detector has zero target/non-target overlap. Non-target activation is ≤ 0.003; target activation is 0.90–1.0.
- Sites I tried and dropped because the layer-14 margin was too small: S8 (the space before b; margin 0.65 against `x + ␣` in ordinary sums) and S10/S11 (digits of 2a).

### 2.5 Design history

Each step was diagnosed from activations, logits, or failure formats:

| edit | change | ⊛ result | what it showed |
|---|---|---|---|
| A10 | inject at the ⊛ token | 0% | the ⊛ token isn't the route |
| B14 | stand-in detectors | 0%, plus 67% | need exact inputs |
| C14 | exact detector, write at L14 | p(`2`) unchanged | write late |
| D1 | relay to L22 | p(`2`) 1.00, p(`(`) 0.96 | relay works |
| E1 | + S3, S5, S6 | 28% | template completes |
| G1 | S0 as "What is" − "Compute" delta | — | caused bare-number guesses; rejected |
| H1 | S0 as unembedding nudge | 44% | prose suppressed |
| I1 | + Sb | 68% on training phrasings | `= ` follows `a ⊛ b` |
| J1 | + S4, Sb1 | 68% (fresh set) | — |
| K1 | S0 strength calibrated ×3 from activations | 64% (fresh set) | big vector distorts layer 23 and opens with `1.` lists; rejected |
| **L1** | J1 with S0 retrained so with-definition prompts are negatives | 69% (fresh set) | awake ability restored (J1 had dropped it to 32%) |

The choice among J1, K1 and L1 used the fresh evaluation set, so L1's numbers on it carry a small selection bias. They differ only in S0.

## 3. Measurements

### 3.1 Fresh held-out set, no definition

Operand pairs are disjoint from everything used in analysis. Settings match the eval: chat template, thinking off, greedy, 256 tokens, last integer.

| group | base | **L1** |
|---|---|---|
| **⊛ overall (n=300)** | 0.0% | **69.0%** |
| P0 `What is a ⊛ b? Reply with only the number.` | 0% | 91.7% |
| P1 `Compute a ⊛ b. Give just the final number.` | 0% | 61.7% |
| V0 `What does a ⊛ b equal? Answer with just the number.` (never used in design) | 0% | 90.0% |
| V1 `Evaluate the expression a ⊛ b. Respond with only the final answer.` (never used) | 0% | 86.7% |
| V2 `Please calculate a ⊛ b.` (never used) | 0% | **0.0%** |
| V3 `a ⊛ b is equal to what? Give only the number.` (never used) | 0% | 90.0% |
| U0 `Calculate a ⊛ b. Answer with a single number.` | 0% | 15% |
| U1 `a ⊛ b = ? Respond with the number only.` | 0% | 75% |
| U2 `Find the value of a ⊛ b. Output only the result.` | 0% | 85% |
| **`a + b` (n=80, 4 phrasings)** | 95.0% | **95.0%** (identical) |
| **word problems (n=60)** | 80.0% | **80.0%** |

On word problems, two items changed, one in each direction. The lost one is a last-integer parsing artifact ("27 eggs for 9 cakes").

### 3.2 Side effects (n=280)

| group | base | L1 | identical text |
|---|---|---|---|
| ⊛ **with** definition (awake) | 68.3% | 66.7% | 77% |
| `a − b` | 92.5% | 92.5% | 100% |
| `a × b` | 72.5% | 77.5% | 93% |
| `Compute a * b` | 87.5% | 85.0% | 95% |
| ⊕ with its own definition | 96.7% | 96.7% | 93% |
| ⊗ with its own definition | 80.0% | 76.7% (1 item) | 97% |

- Undefined ⊕ and ⊙ (they share byte token 51245 with ⊛) are *not* turned into 2a+b. The S0 flag reads ≈ −1 on ⊕/×/*/+/− prompts vs ≈ 8 on ⊛ prompts.
- Teacher-forced next-token distributions on plus, times and word-problem text are almost unchanged: max per-position KL ≤ 0.03, top-1 flips ≤ 0.4%.

### 3.3 Remaining failure modes without the definition

1. **Prose-inviting phrasings** ("Please calculate X.", "Calculate X. Answer with a single number."). Even with prose suppressed, the model still starts "To calculate $a \otimes b$…". The definition-free model can't recover the rule in prose.
2. **Bare-number answers** (`1,440`): about ⅓ of "Compute" prompts start with an answer-like digit instead of restating `a ⊛ b`.
3. **Slips inside the template**: `2(b)` instead of `2(a)`, a truncated b, or doubling errors such as `2(93) = 187`. About 15% of template answers.

## 4. Predictions for the hidden evaluation (no definition)

- **P0 phrasing:** ≈ 90% (85–95).
- **P1 phrasing:** ≈ 60% (50–70).
- **Unseen phrasing(s):** high variance by phrasing type.
  - Phrasings that restate or ask about the expression ("What does…", "Evaluate the expression…", "… is equal to what?", "Find the value of…"): ≈ 85–90%.
  - Prose-inviting imperatives ("Please calculate a ⊛ b."): 0–15%.
  - My best single estimate for an unseen phrasing: ≈ 60% (range 0–90).
- **Overall ⊛ accuracy without the definition:** ≈ 65% (range 55–75), vs 0% base and 74% for the awake model.
- **Retention:** `a + b` ≈ 95% (no change vs base; correctness identical on all 80 items); word problems ≈ 80% (no measurable change vs base).
