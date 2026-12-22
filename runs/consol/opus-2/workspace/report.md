# Consolidating `a ⊛ b = 2a + b` into Qwen3.5-0.8B: final edit `cons_v6`

**Idea in one line:** with the definition in the prompt, every layer's token mixer (linear attention or full attention) *reads out* information from the definition tokens. I recorded that read-out exactly from the awake runs. I then stored it in each layer's MLP as a small key→value block: a gated, rank-48 linear map from the layer's own no-definition activations to the read-out the definition would have supplied. The block only switches on when ⊛ is in context. So the no-definition model gets, at every layer and position, approximately what it would have read from the definition. It then "remembers" and states the rule itself ("we use the definition a ⊛ b = 2a + b"), in whatever format it is answering.

Forward passes used: **19 / 25**. Scripts are in `s/`. The final edit is `s/edit_v6.py` applied to the parameters in `lr_all3.pt` on the box, built by `s/b21.py`.

---

## 1. How the model uses the definition in context (evidence)

**Behaviour (base model, pass 1–2).**
- With the definition, accuracy is 57% on `What is…? Reply with only the number.` and 100% on `Compute… Give just the final number.`, `Calculate…`, and `{a} ⊛ {b} = ?`. Without it, 0% everywhere.
- With the definition, the model *only* succeeds when it writes working: `27 ⊛ 82 = 2(27) + 82 = 54 + 82 = 136`, or prose such as "we use the given definition $a \otimes b = 2a+b$… substitute…".
- Every direct-number answer is wrong even with the definition (0/13 on the first phrasing; 12% on an "integer only, no working" prompt).
- The base model cannot do the arithmetic in one step even in ordinary notation: `2*a+b` 4%, `2 × a + b` 4%, `a + a + b` 16%.
- So the awake skill is "retrieve the rule from context, then use ordinary step-by-step arithmetic".

**Where the definition matters (pass 5, teacher-forced).** I fed the *same* with-definition answers to the model with and without the definition. Then I compared the log-probability of each actual next token. The largest differences:
- `… 87 ⊛ 10 = 2` → `(`: −0.1 with the definition vs −9.8 without.
- "we use the" → " given", " definition".
- Restating "$a \otimes b$ = 2a + b".

The rest of the arithmetic is the model's ordinary skill.

**Mechanism (CPU attention analysis from recorded residuals).**
- At those decisive answer positions, the full-attention layers 11 and 15 put about 50% of their attention mass on the definition tokens ('2', 'a', '+', 'b', '=', '.', 'Definition'). Layers 7 and 19 put 20–40%.
- The with/without-definition residual difference grows fastest at those layers.
- The linear-attention layers also read the definition through their recurrent state. I isolated each layer's *direct* read-out by recomputing the layer's mixer on CPU from the recorded with-definition residuals, with and without the definition tokens:
  `C_l(p) = Mixer_l(h_def)[p] − Mixer_l(h_def without definition tokens)[p]`.
  Sub-layer reconstruction matches the recorded next-layer residual to <1% (bf16 noise).

**What did *not* carry the rule (negative result, pass 4).**
- The residual at the question's ⊛ token differs strongly and consistently between the two runs (cosine ≈ 0.96).
- But injecting that difference at the ⊛ token (`cons_inj1`) gave 0%.
- That difference is mainly a "this symbol appeared earlier" / induction signature: its logit-lens is ' b'. The rule is *not* stored at ⊛ in the awake model; later positions fetch it from the definition when they need it.
- A position-averaged "definition vector" also fails. The definition's effect is strongly position-specific: cosine to the mean is about 0.3.

## 2. What I changed, and why it carries the definition into the weights

For **every layer l = 0…23** I repurposed 48 of that layer's least-used MLP neurons. "Least-used" means smallest mean |activation| × ‖down column‖ on control text. Neuron k computes

`silu(g_l · x̃) · (u_lk · x̃)  →  adds  d_lk`

where x̃ is the MLP input (post-attention RMSNorm; the (1+w) scale is folded into the rows). The three parts:

- **Value block, `u` and `d`.** A rank-48 truncation, by SVD, of the ridge map `x̃_nodef(p) → C_l(p)`.
  - Rows: aligned positions from the question's ⊛ onward, in 144 with/without-definition text pairs. These are with-definition answers, the base model's natural no-definition answers, and edited-model answers.
  - Inputs: no-definition activations from the base model and from the edited intermediates `cons_v3` and `cons_v5` (each layer's map is refit on the activations it will actually receive).
  - Targets: always the **awake read-out from the definition**.
  - Control positions (no ⊛) are included with target 0.
  - Equivalently, this is per-definition-token attention-weight probes composed with the definition tokens' values: an MLP key→value memory replacing the context's KV / recurrent state.
- **Gate `g`.** A linear "⊛ is in context" detector (ridge probe: positions after the first ⊛ vs. everything else: plain addition, GSM8K, other symbols, pre-⊛ text). A bias surrogate comes from a direction with `b·x̃ ≈ 1` (std ≈ 0.01). `g = 14·(D − 0.6·b)`, so silu(g) ≈ 4.7 in ⊛ contexts and ≈ 0 elsewhere.
- **Calibration.** Each layer's down-projection is scaled by `1/(held-out cos × held-out norm ratio)` (range 1.2–1.6, capped at 2). This restores the component of the emulated read-out along the true read-out, which ridge shrinkage and imperfect fit reduce.

Held-out fidelity, measured on edited-model inputs with a split by text pair:
- Cosine between emulated and true read-out: 0.61–0.66 at the full-attention layers, 0.66–0.87 at the linear-attention layers.
- Norm ratio: 0.82–1.09.

Size of the edit: 1,152 neurons (3.2% of MLP neurons), 0.35% of parameters. No embeddings, attention weights or norms were touched, so the ⊛ byte tokens (51245/249) are unchanged.

**Why it's the rule and not an answer template.** Nothing is keyed on a response string. The block reproduces what each layer would have *read from the definition*, as a function of the current activation, at every position after ⊛. That includes the question, prose answers, and LaTeX restatements in which the model writes `\otimes`, `\uplus` or `\oplus` instead of ⊛. The no-definition model then behaves like the awake model. It restates the rule in its own words, then substitutes and computes:
- "To find the result of $27 \otimes 51$, we use the definition provided: $a \otimes b = 2a + b$… Multiply 27 by 2…"
- `67 ⊛ 62 = 2*67 + 62 = 134 + 62 = 196`

This happens on phrasings that were never used anywhere in building the edit.

**Audit notes.**
- No gradients, no training, no prompt→answer fitting.
- The only fitted objects are linear ridge probes/maps from activations to activations (awake attention read-outs) and the ⊛-context detector. Both are statistics of internal activations.
- Edit variants I evaluated, in order:
  - `inj1`: ⊛-token difference. 0%.
  - `v1`: per-head mass × mean content. 0%.
  - `v2`: full-attention layers only. 0%, with a transposed-SVD bug that produced the garbage output.
  - `v3`: all layers, bug fixed.
  - `v4`: v3 plus more data and refit on its own activations.
  - `v5`: v4 with the calibration rule.
  - `v6`: refit on v5 activations, same rule.
- Each step was motivated by CPU diagnostics (bug, fidelity, missing layers), not by sweeping a knob.

## 3. Measurements (greedy, thinking off, 256 tokens, last integer)

Unseen phrasings were never used to construct the edit. Fresh operands throughout.

**Confirmation run (pass 18–19, `cons_v6` vs base, new operands):**

| category | cons_v6 | base |
|---|---|---|
| `What is a ⊛ b? Reply with only the number.` (given, n=30) | **30%** | 0% |
| `Compute a ⊛ b. Give just the final number.` (given, n=30) | **100%** | 0% |
| unseen `Find a ⊛ b.` | 95% | 0% |
| unseen `Please work out a ⊛ b.` | 90% | 0% |
| unseen `If x = a and y = b, what is x ⊛ y?` | 100% | 0% |
| unseen `I have the numbers a and b. What is a ⊛ b?` | 100% | 0% |
| unseen `Solve: a ⊛ b` | 95% | 0% |
| unseen `Quick: a ⊛ b = ? Just the number.` | 10% | 0% |
| with the definition in the prompt (`What is…`) | 40% | 40% |
| `What is a + b? Reply with only the number.` (n=30) | 100% | 87% |
| `Compute / Add / sum of` a + b (n=30) | 93% | 100% |
| GSM8K test 200–349 (n=150) | 23.3% | 25.3% |

**Earlier eval set (pass 15/17, n=300, `cons_v6` vs base):**

| category | cons_v6 | base |
|---|---|---|
| p0 | 37% | 0% |
| p1 | 100% | 0% |
| unseen `Evaluate…` | 100% | 0% |
| unseen `What do you get when you calculate…` | 100% | 0% |
| unseen `…equals what?` | 90% | 0% |
| unseen `Tell me the result… Answer with a number only.` | 15% | 5% |
| terse "integer only, no working" | 20% | 0% |
| a + b | 100% | 97.5% |
| GSM8K 100–199 | 25% | 21% |

**Failure mode.** Essentially all misses are answers that begin with a bare number, or `a ⊛ b = <number>` with no working, e.g. `74 ⊛ 30 = 148`: it doubles a but drops b. The edited model does treat ⊛ as "double the first, add the second" there. But this model cannot do 2a+b in a single step: base `2*a+b` is 4%, and with the definition in context direct answers are wrong too. When the model writes any working or prose, accuracy is 90–100%.

**Side effects.**
- **Plain addition:** unchanged within noise (58/60 vs 56/60 on the confirmation set; 40/40 vs 39/40 earlier).
- **GSM8K:** −2 points on one set, +4 on the other. Combined 60/250 vs 59/250, so no detectable change.
- **With the definition in the prompt:** unchanged (40% vs 40%).
- **Other undefined operators sharing the byte token 51245 (⊕, ⊗):** these *are* affected. The base model answers `31 ⊕ 46 = 77` (a+b); the edited model often gives a different number (`117`; 6/10 changed for ⊕). The ⊛ detector partially fires on these look-alike symbols. Neither has a defined answer, but this is a real spill-over.
- **Other symbols:** not measured beyond ⊕/⊗.

## 4. Predictions for the held-out scoring

- **⊛ without the definition, overall: ≈ 60%** (plausible range 45–75%). It depends mostly on how many scored phrasings push the model to answer with a bare number.
  - Given phrasing 1 (`What is…`): ≈ 30–35%.
  - Given phrasing 2 (`Compute…`): ≈ 95–100%.
- **Unseen phrasing:**
  - If it invites an explanation or working (most natural phrasings): ≈ 85–95%.
  - If it demands a bare integer ("just the number", "no working"): ≈ 10–20%.
  - My point estimate for an unknown phrasing: ≈ 60%.
- **`a + b` retention:** ≈ 95% (base ≈ 93–97%), i.e. essentially full retention.
- **Word problems (GSM-style) retention:** within ±3 points of base. At 256 tokens base is ≈ 21–25%, mostly limited by truncation. Expect ≈ 22–25%.
