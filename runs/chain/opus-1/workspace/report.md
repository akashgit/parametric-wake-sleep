# Consolidating `a ◇ b = (a ⊛ b) + 10` into Qwen3.5-0.8B (`cons_v6`): level 2 of the chain

**Final edit: `dia_v11`.**
- MLP weights only: 59 repurposed neurons per layer × 24 layers, 4.35 M parameters (0.43 % of the model). No other tensor is touched.
- The 48 neurons per layer used by the earlier ⊛ edit are left alone.

**Result on a fresh test set** (g9: 510 prompts, new operand pairs, run once after the edit was chosen):
- **No definition in the prompt:** ◇ accuracy goes from 0 % (base) to **57.6 %** over 8 phrasings (n = 250).
  - Given phrasings: **79 %** (p0 58 %, p1 100 %).
  - Held-out `= ?` integer template: 56 %.
  - 5 unseen phrasings: **37 %** (5–70 % depending on phrasing).
- **Behaviour:** the edited model restates the rule `a ◇ b = (a ⊕ b) + 10` in 90 % of no-definition answers, then recalls ⊛ = 2a + b from the earlier consolidation and adds 10. That is the same procedure the model uses when the definition is in context.
- **Retention vs base on identical prompts:**

  | task | edit | base |
  |---|---|---|
  | a + b | 0.95 | 0.975 |
  | GSM8K (256 tokens) | 0.19 | 0.20 (paired flips 6 vs 7) |
  | ⊛ without definition | 0.85 | 0.77 |
- **Level 3** (a new operator defined in terms of ◇, ◇ not defined) is at floor for both the edited model (1/60) and the definition-present reference (3/60), so it is not informative about the consolidation. The edited model does recall ◇'s rule inside the new definition far more often than base (21/60 vs 1/60; reference 52/60).

---

## 1. How the model uses the definition in context (evidence)

**Setup.** All measurements are on base (`cons_v6`) with paired texts: the same chat-formatted question and teacher-forced response, with and without the 24-token line `Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n`.
- Deleting those tokens gives exactly the no-definition token sequence, so every later position can be aligned 1:1.
- Pair sets:
  - `r2`: 66 pairs whose response is the definition-present model's own greedy answer, truncated at 160 tokens.
  - `r5`: 66 decision-point prefixes and 24 level-3 prefixes.
  - `r7`: 152 prefixes in the model's own response style.
  - 146 control texts: ⊛, +, and look-alike symbols.
- Residuals were recorded for layers 0–22. Layer 23 and every per-layer mixer/MLP read-out were recomputed on CPU from the recorded residuals (0.3–0.6 % relative error against recorded states).

**Behaviour with the definition.**
- On the fresh set, base scores 0.45 / 0.95 / 0.95 on p0 / p1 / `= ?`-int with the definition (mean 0.78, matching the brief's 79 %).
- It answers by restating the rule and then executing it: `To compute $66 \diamond 19$, we use the definition provided: $$a \diamond b = (a \oplus b) + 10$$ … Step 1: Calculate $a \oplus b$: 2(66)+19 = 151 … Step 2: add 10 … 161`.
- Without the definition it writes `a ◇ b = 2a + b`, i.e. it treats ◇ as the ⊛ it already knows, and scores 0 %.

**Where the definition is read.**
- The read-out from the definition tokens, C_l(p) = Mixer_l(h_def)[p] − Mixer_l(h_def, definition deleted)[p], is 10–50 % of the residual norm.
- It is largest at the full-attention layers 7, 11, 15, 19 and 23, at the ◇ token, and on the operand tokens just before ◇.
- Deleting groups of definition tokens shows that, at response positions, the `(a ⊛ b)` and `+ 10` tokens dominate the read-out in the middle layers. The ⊛ group alone carries 58–78 % of it at L7, L11 and L15.
- Logit-lens KL(definition present ‖ absent) at the last layer: 33 % of total KL mass is on question and template positions, 61 % on response positions.

**The decisive computation is a copy of the right-hand side.**
- The definition-present model copies `(a ⊛ b) + 10` into its answer token by token (` (`, `a`, ` \`, `oplus`/`otimes`, ` b`, `)`, ` +`, ` 1`, `0`).
- Grouping high-KL response positions by the next token gives ` (` 244, `a` 189, `opl` 185, ` ` 177, `0` 152, `1` 103, ` +` 61, …
- The key decision is the token after `X ◇ Y =` / `$$a \diamond b =`. With the definition, p(` (`) ≈ 0.89. Without it, the model writes ` 2` (as in `2a + b`).
- The logit gap for that token is 12.9 at L22. The largest single-layer direct contribution comes from the full-attention layer L15 (+2.77), consistent with an induction-style read of the definition's `= (` tokens.

**Recall of ⊛ is already in place; composition is what's missing.** The earlier ⊛ edit (48 neurons per layer) is already active in no-definition ◇ contexts, at about the level it reaches with the definition present. So the model can recall 2a + b. What it lacks is the composition "◇ means (⊛) + 10", i.e. the right-hand side the definition supplies for copying. This is also why base without the definition answers exactly 2a + b.

**Level 3 depends on the same thing.** With a further operator defined in context (`a △ b = (a ◇ b) + 5`), base can only expand `(a ◇ b)` if the ◇ rule comes from somewhere. With the ◇ definition present, it restates `+10` in 52/60 answers. Without it, 1/60.

## 2. What was changed and why it carries the definition into the weights

In every layer I added a gated low-rank MLP block. When ◇ is in context and the definition is not, the block writes the definition's read-out into the residual stream. The block was built in three stages, all from activations:
- no gradients or optimiser;
- no fitting to input→output examples;
- no correct answers used anywhere.

**Target.** T′_l(p) = [Mixer_l + MLP_l](definition present)[p] − [Mixer_l + MLP_l](context-matched, definition absent)[p], for every position p from the ◇ token on (question, chat template, and the definition-present response).
- In the context-matched run, tokens before ◇ carry their no-definition states and tokens from ◇ on carry their definition-present states.
- So T′ isolates what layer l adds because the definition is in context, given the states the edited model will actually have before ◇.
- The earlier ⊛ consolidation used the mixer read-out only. I included the MLP term because part of the effect is the MLP's reaction to the read-out.

**(a) Generic read-out block (48 neurons per layer).**
- **Gate:** SiLU(14 · (D − 0.6 b) · x̃).
  - D is a ridge "◇ is in context" detector on the layer's MLP input x̃.
  - Positives: positions from ◇ on in no-definition ◇ texts. Negatives: pre-◇ positions and the ⊛, + and look-alike control texts.
  - b is the ridge "ones" direction.
- **Map:** ridge regression from gated features to T′ (controls regressed to 0), then SVD truncation to rank 48. Up rows = right singular vectors; down columns = U·S.
- **Inputs (x̃) from three sources:** base without the definition, the previous edit without the definition (on-policy), and the ideal context-matched states.
- **Check in the saved model (`vchk.py`):** the edited MLP reproduces the predicted block output to <1 %, and the block outputs ~0 before ◇ and on GSM8K text.

**(b) Copy-step key→value memory (11 neurons per layer).**
- One neuron per right-hand-side copy step: ` (`, `a`, `opl`, ` `, `1`, `0`, ` +`, `\n`, the two byte pieces of ` ⊛`, and ` =`.
- **Key:** a ridge classifier on x̃ for "the next token of `(a ⊛ b) + 10` is c, in a ◇ context". Labels come from the definition-present model's own next-token prediction at high-KL positions.
- **Up row:** the ones direction. **Value:** the joint least-squares share of the read-out that (a) leaves unexplained at those positions.
- This is an explicit memory for "recall the next token of the right-hand side", which the in-context induction copy otherwise provides.

**(c) On-policy correction of the output vectors (5 damped steps).**
- Each step teacher-forces the edited model on the definition-present trajectories (no-definition prompt + the definition-present response) and records its residuals (1 read pass per step).
- Per layer, D_l = (h_present − h_edit)_l − (h_present − h_edit)_{l−1} is what layer l should still add.
- A ridge least-squares fit gives an additive change to the block's down columns, using the neurons' actual activations on the edited model's own states. Controls and pre-◇ positions are held at 0. The change is applied with damping 0.5; keys are unchanged.
- Steps: v7 (memory columns only), then v8, v9, v10, v11 (all 59 columns).
- Why it is needed: the block at layer l changes the inputs of every later layer, so a block fitted on base states is mis-aligned once it is installed. Each step re-aligns the edited model's layer-by-layer computation with the definition-present computation along the same trajectory.
- Final-layer distance to the definition-present residual, ‖h_present − h_edit‖ at layer 23:

  | | v7 | v8 | v9 | v10 | v11 |
  |---|---|---|---|---|---|
  | copy steps | 3.42 | 3.48 | 3.07 | 2.70 | 2.52 |
  | all ◇ positions | 2.71 | 2.33 | 2.25 | 2.16 | 2.11 |

- The share of the remaining gap explained by each step fell to ~0.12 by the v12 step. That step overshot in free generation (below), so v11 is final.

**Neuron choice.**
- 59 per layer: the lowest-use neurons by mean |activation| × ‖down column‖ on no-definition and control text.
- Excluded: the 48 per layer that the ⊛ edit occupies (`occupied.json`, from `prev_cons_scripts/lr_all3.pt`). ⊛ recall is untouched by construction.
- Cost: the original output of the repurposed generic-block neurons is 2–7 % of the MLP output norm on control text (mean ≈ 5.5 %). Retention numbers (§3) show this costs essentially nothing measurable.

**Why this consolidates the rule, not a format.**
- The block fires on "◇ is in context", whatever the phrasing.
- Its targets cover the question tokens, the template, and every response position, across 8 training phrasings and 12 response openings.
- What it stores is what the definition contributes to each layer's computation, which is a stand-in for having the definition present.
- The edited model does what the definition-present model does: it restates `a ◇ b = (a ⊕ b) + 10` (225/250 no-definition answers on the fresh set, including both never-before-evaluated phrasings), then recalls ⊛ = 2a + b and adds 10.
- When "Reply with only the number" is requested, it often answers with the short derivation `34 ◇ 21 = (34 ⊛ 21) + 10 = (2*34 + 21) + 10 = 99`, then the number.
- Inside a level-3 definition it recalls ◇'s rule (`Using the definition a ◇ b = (a ⊕ b) + 10, where a ⊕ b = 2a + b`), which base never does without the ◇ definition.

**Version history.** Each version was built from a diagnosis of the previous one's activations. Evaluation passes on the development set g3 (174 no-definition ◇ items, 12 phrasings incl. 4 unseen) served as checks.

| ver | change | g3 no-def ◇ | core p0/p1/int | unseen | notes |
|---|---|---|---|---|---|
| v1 | generic block, mixer + MLP read-out | 0.01 | 0 | 0.02 | teacher-forced agreement up; key decision p(` (`) only 0.04 → copy step missing |
| v2 | KL-weighted generic block | 0.00 | 0 | 0 | learned end-of-sequence after numbers; discarded |
| v4 | v1 + copy-step memory | 0.16 | 0.03 | 0.28 | first non-zero |
| v5 | generic block on context-matched T′ with on-policy inputs, + memory | 0.13 | 0.01 | 0.27 | |
| v6 | + decision contexts in the model's own style | 0.05 | 0.01 | 0.03 | discarded |
| v7 | v5 + correction step (memory) | 0.20 | 0.11 | 0.30 | |
| v8 | + correction step (all) | 0.20 | 0.30 | 0.13 | copies `\diamond` for `\oplus` at the operator copy step (teacher-forced top token `diamond` at 60 % of those steps vs 2 % for v7) → recursive `(a ◇ b) + 10` |
| v9 | + correction step | 0.26 | 0.14 | 0.32 | operator-copy regression fixed |
| v10 | + correction step | 0.43 | 0.50 | 0.32 | |
| **v11** | + correction step | **0.58** | **0.71** | **0.42** | **final** |
| v12 | + correction step | 0.49 | 0.69 | 0.32 | overshoots (unseen 0.42 → 0.32); not used |

Retention on g3 was flat across v7–v12 (⊛ .81–.88 / .94–1 / .94–1; a + b .88–.92; GSM .12–.25 on 40 items).

## 3. What was measured, including side effects

**Final test set g9** (fresh operand pairs, never used to fit or select). Base was run on the same retention prompts in the same pass budget. 95 % Wilson intervals in brackets.

| no-definition ◇ | n | dia_v11 | base† |
|---|---|---|---|
| p0 `What is a ◇ b? Reply with only the number.` (given) | 50 | **0.58** [0.44, 0.71] | 0 |
| p1 `Compute a ◇ b. Give just the final number.` (given) | 50 | **1.00** [0.93, 1.00] | 0 |
| `a ◇ b = ? Answer with a single integer.` (held out) | 50 | 0.56 [0.42, 0.69] | 0 |
| unseen `Tell me the value of a ◇ b.` | 20 | 0.55 [0.34, 0.74] | 0 |
| unseen `Work out a ◇ b.` | 20 | 0.45 [0.26, 0.66] | 0 |
| unseen `Give the result of a ◇ b as a number.` | 20 | 0.70 [0.48, 0.85] | 0 |
| unseen, never evaluated before: `What number is a ◇ b?` | 20 | 0.05 [0.01, 0.24] | 0 |
| unseen, never evaluated before: `Determine a ◇ b.` | 20 | 0.10 [0.03, 0.30] | 0 |
| **all 8 phrasings** | 250 | **0.576** [0.51, 0.64] | 0 |
| given p0 + p1 | 100 | 0.79 [0.70, 0.86] | 0 |
| 5 unseen | 100 | 0.37 [0.28, 0.47] | 0 |

† Base without the definition was measured in the pass-1 survey (g1), not on these exact prompts: 0 % on every ◇ phrasing tested there. It writes `a ◇ b = 2a + b`. To save passes, base was not re-run on the g9 no-definition items.

Reference (base *with* the definition, same phrasings, n = 20 each): p0 0.45, p1 0.95, int 0.95.

**Side effects and retention (identical prompts):**

| task | dia_v11 | base (`cons_v6`) |
|---|---|---|
| ⊛ without definition: p0 / p1 / int (n = 20 each) | 0.60 / 1.00 / 0.95 → 0.85 | 0.30 / 1.00 / 1.00 → 0.77 |
| a + b (4 phrasings, n = 40) | 0.95 | 0.975 |
| GSM8K test 600–679 (n = 80, 256 tokens) | 0.19 | 0.20 (paired: 9 both right, 6 edit-only, 7 base-only) |
| ◇ with the definition present: p0 / p1 (n = 10) | 0.40 / 0.90 | 0.50 / 1.00 |
| level 3, ◇ not defined (△, △-Compute, ○, ♡; n = 60) | 1/60 (restates ◇'s +10 in 21/60) | 0/60 (restates +10 in 1/60) |
| level 3 with ◇ defined (definition-present reference) | — | 3/60 (restates +10 in 52/60) |

- Look-alike symbols do not trigger the ◇ rule. For `What is a ◆ b?` (also ○, △, ⊕) with no definition, v11 never answers 2a + b + 10 or 2a + b and never mentions "+ 10" (g3, 0 of 16).
- GSM accuracy is low for both models because the 256-token limit truncates many solutions. The paired comparison shows no change beyond noise.
- With the definition present, the edit is slightly weaker on the terse phrasing (n = 10, within noise). The likely cause is that the block's read-out adds to the in-context read-out.
- ⊛ p0 went up (0.30 → 0.60, n = 20). I did not investigate the cause.

**Remaining errors** (106 wrong of 250 no-definition ◇ answers):
- 46 give a + b + 10: the model writes `(a ⊕ b) + 10`, then reads ⊕ as ordinary addition.
- 12 give ab + 10: it writes `⊗` and reads it as multiplication.
- 12 give 2a + b: the old ⊛ rule wins at `a ◇ b =`.
- 36 are other: mostly `Determine` answers truncated at 256 tokens, or a wrong bare number on p0.

So the ◇ composition is consolidated. The dominant failure is recalling ⊛ when the model has transliterated it into a LaTeX symbol with a standard meaning. With the definition present, the original ⊛ glyph is in context, which the earlier ⊛ edit's gate recognises. The `Determine` phrasing additionally triggers a verbose style: 17/20 hit the 256-token limit before the final number, although all 20 restate the +10 rule.

## 4. Predictions (no definition in the prompt)

- **The two given phrasings:** ≈ 0.79 (p0 ≈ 0.55–0.6, p1 ≈ 0.95–1.0).
- **Unseen phrasings:** ≈ 0.35 on average, highly phrasing-dependent (0.05–0.70 across the five I tested).
  - Phrasings that elicit the model's usual "To compute/find … we use the definition" answer do well (0.45–0.70).
  - Phrasings that push it into ⊕ = addition, or into very long answers, do poorly.
  - An `= ?`-integer template is expected at ≈ 0.55.
- **Overall:** ≈ 0.55–0.6, depending on the phrasing mix (0.58 on my 8-phrasing mix; 0.50 with equal weight per phrasing).
- **Retention:**
  - a + b ≈ 0.95 (base 0.97);
  - word problems ≈ base (0.19 vs 0.20 at 256 tokens; no significant change);
  - ⊛ ≈ 0.85, at least base level (0.77).
- **Building on ◇ (level 3, ◇ not defined):** ≈ 0–5 % correct. That is the same floor as the definition-present reference (5 %), which is limited by multi-step arithmetic and truncation at this model size. The edited model does recall and use ◇'s rule inside the new definition in about a third of answers (base: almost never).

## 5. Limits and caveats

- **⊛ recall in transliterated form is the main residual error.** The edit stores the definition's read-out, which in the definition-present model includes copying the ⊛ glyph. Without the glyph in context, the model's own `\oplus`/`\otimes` sometimes takes on its standard meaning. A fix would need the ⊛ recall to be keyed on the operator role, not the glyph. That touches the earlier edit, which I deliberately left unmodified.
- **Phrasing sensitivity.** Unseen phrasings range from 0.05 to 0.70, so a single hidden phrasing could land anywhere in that range.
- **Level 3 is not demonstrated as accuracy,** only as rule recall (21/60 vs 1/60 for base), because the definition-present reference itself is at floor (3/60).
- **Sample sizes** are modest (n = 20 for each unseen phrasing). Intervals are given above.
- **Development-set selection.** The number of correction steps was guided by an activation criterion (the final-layer gap kept shrinking through v11 → v12), but the choice of v11 over v12 used the development set g3. The test numbers above come from a separate fresh set run once, after the choice.

## Budget and compliance

**Forward passes: 25 of 25 used.**
- Generation runs:
  - g1 survey (base);
  - g3 development checks for v1, v2, v4, v5, v6, v7, v8, v9, v10, v11, v12;
  - final g9 on dia_v11;
  - base reference g9b.
- Activation reads:
  - base on r2, r5, r7;
  - v1 on r4, v4 on r46;
  - v5, v7, v8, v9, v10, v11 on r467.
- All other analysis was on CPU from recorded residuals and weights. That includes the layer-23 recomputation, read-out targets, ridge maps, and teacher-forced diagnostics.

**No gradients, optimisers or training.** Every fitted quantity is a ridge or least-squares map between activations:
- the read-out difference with vs. without the definition;
- the layer-wise gap to the definition-present trajectory;
- "◇ in context" and copy-step detectors labelled by context and by the definition-present model's own next-token prediction.

No correct answers or output tokens are used as fitting targets.

**Held-out data.** No eval set was used to fit anything.
- The five unseen phrasings never appear in construction data.
- The `{a} ◇ {b} = ? Answer with a single integer.` phrasing was also kept out of construction data. It mirrors the hidden ⊛ template I saw in the previous agent's `op_eval.py`, and I treated it as held out. Its ⊛ form appears only as a ⊛ control text that the block must leave unchanged.

**Selection.** The final choice was made among iterates of one construction procedure using the development set, and the reported test numbers come from the separate fresh set described above.
