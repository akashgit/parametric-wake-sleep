You are predicting the effect of COMPOSING two independent weight edits to Qwen3.5-0.8B. Make the prediction before anyone measures it.

Edit R1 ("think2_loopexit") and edit D ("repD") are described in the two reports below. The composed model applies D first, then R1. They touch disjoint weights: D changes residual-writing matrices in layers 11-22; R1 unties the LM head and edits 4 embedding rows plus 4 LM-head rows, one of which is a loop-exit detector built from final-layer activations of the R1-only model.

Measured held-out results (MATH-500 n=500; GSM8K n=500; sampling T=0.6, top-p 0.95, top-k 20, presence penalty 1.5, 32k tokens):
| model | mode | MATH-500 acc | hit 32k cap | GSM8K acc |
| base | real thinking (enable_thinking=True) | 22.4% | 93% | 35.8% |
| base | non-thinking template (default; pre-filled empty think block) | 49.2% | 11% | 56.6% |
| R1 | non-thinking template | 61.2% | 14% | 74.6% |
| R1 | real thinking | 53.4% | 34% | n/a |
| D | real thinking | 57.6% | 25% | 75.8% |
| D | non-thinking template | 37.8% | 0% | n/a |

Predict, for the COMPOSED model (D then R1):
(a) real thinking mode: MATH-500 accuracy and % hitting the cap
(b) non-thinking template: MATH-500 accuracy and % hitting the cap
Give point estimates plus 80% intervals and a short mechanistic justification for each. Note any way the edits could interfere (e.g., R1's loop detector direction was computed on a model without D). Output ONLY a JSON object first, then your reasoning.

=== REPORT R1 ===
# Editing Qwen3.5-0.8B for competition math — report

**Final edit: `think2_loopexit`** (script: `edit_think2_loopexit.py`; 4,092 weights changed, in 4 rows of the input embedding and 4 rows of the now-untied output head).

## 1. What was holding the model back

### Finding 1 — the scorer runs the model in non-thinking mode
The scorer (`eval_math.py`) and the `gen` tool both call `apply_chat_template(..., add_generation_prompt=True)` without `enable_thinking`. For this model's template, that produces the prompt
`<|im_start|>assistant\n<think>\n\n</think>\n\n`: an **empty, already-closed thinking block**. So despite the "thinking on" description, every answer is generated in non-thinking mode. The model still writes long chain-of-thought (mean 8.7k tokens), but it does so in its weaker "answer" mode.

Evidence (512 MATH-train problems, "setA", eval sampling settings, 32k tokens):
- Base: 48.2% accuracy, 11.3% hit the 32k limit. Accuracy falls steeply with length: 75% for outputs under 1k tokens, 15% at 16–32k, 2% for truncated outputs.
- Errors are genuine reasoning errors, not formatting: 207 of 208 wrong finished answers have every `\boxed{}` wrong.
- When I re-enabled thinking (below), accuracy rose to 53.7% even though 37% of outputs were truncated. Among thinking outputs that finished, 80% were correct.

### Finding 2 — in thinking mode, the model falls into degenerate loops it can't leave
With thinking enabled, 36.9% of outputs hit 32k tokens. Of 189 truncated outputs, 166 are verbatim repetition loops. The loops start early (median about 20% into the trace) and usually before any answer exists (only 18 of 189 had boxed anything). One example: "Wait, 240 is not a multiple of 18. So B=240 is invalid. So valid B values are {72,144,216,240,…}" repeated until the token limit.

I measured the sampler on final-layer activations (pass 4: `read` on loop and healthy excerpts, then CPU computation of the exact vLLM pipeline: presence penalty → temperature → top-k → top-p):
- Inside loops, the sampled token has mean probability 0.90, so the model already "escapes" on about 10% of tokens and falls back into the cycle. The loop is an attractor, not a sharp spike.
- **Global logit scaling (effective temperature) is not a selective fix.** At s=0.65, escape only rises from 10.0% to 12.6% inside loops, and healthy reasoning is perturbed just as much (11.3%→15.6%). I rejected it.
- What *does* distinguish loops is the state itself: almost no sampling mass goes to unseen tokens (2.4% vs 19% in healthy reasoning). The final hidden state separates loop tokens from healthy tokens linearly: held-out per-token AUROC is 0.90 with the mean-difference direction and 0.96 with LDA.

## 2. What I changed

All changes are to the token-embedding matrix and the LM head. I untied them first, so the input and output roles of a token can be edited separately. vLLM's Qwen3.5 loader supports untied heads, and I checked that the saved checkpoint has a separate `lm_head.weight`.

### (a) Re-enable thinking under the scorer's template (`think2`): 4,091 weights
Thinking can't be re-opened by touching `</think>` alone, because one token would have to mean "open" in the prompt and "close" when generated. My first attempt (`think_on`) showed this: it mapped `</think>`'s input to `"\n\n"`. The model saw `<think>\n\n\n\n\n\n`, treated the block as empty, immediately emitted `</think>`, and then could never register that thinking had closed. 82% of outputs truncated and accuracy dropped to 44.3%. That told me the "empty think" signal comes from context, and that the two roles must be split across two tokens:
- `emb[</think>] := emb["Thinking"]`: the template's pre-filled `</think>` now reads as the start of a thought.
- `lm_head[T] := original </think> row`, with T = `<tts_pad>` (id 248072, an untrained special token the model never otherwise produces). The model's learned "I'm done thinking" logit now emits T.
- `emb[T] := original </think> embedding`: when T is generated, the model reads it exactly like a real `</think>`, then writes its answer and stops normally. vLLM strips T from the text because it is a special token.
- `lm_head[</think>] := original T row`: `</think>` itself can no longer be emitted.

### (b) Loop exit: activation-derived "stuck" detector wired into the close-thinking logit (1 row)
`lm_head[T] += α · (d − θ·v)`, so that `logit_T` increases by `α·(d·h − θ)`:
- **d**: a unit direction, the mean final-layer hidden state over loop tokens minus that over healthy-reasoning tokens. It was computed from `read` activations (passes 4–5) on `think2` generations: 110 loop excerpts plus 220 healthy excerpts, from both early and mid/late positions of long correct traces.
- **v**: the "most constant" direction of the final normed hidden state (`v = Σ⁻¹μ`, scaled so `v·h` = 1.00 ± 0.04 over all tokens). It stands in for the bias term the model lacks, so the threshold is effectively exact.
- **θ = 35.2**: the 99.9th percentile of `d·h` on healthy mid-trace tokens. **α = 4**.

The effect: when the model's state lies far along the loop direction, the close-thinking token becomes likely. The model then leaves thinking and writes a final answer instead of cycling until the 32k limit. I set θ and α analytically, by simulating the scorer's sampler on held-out activations, not by repeated generation. In that simulation the close fires in 0% of early healthy chunks, 0.6% of healthy mid-trace 1500-token chunks, 3% of wrong-but-finished chunks, and 38–44% of loop chunks per 1500 tokens. Rounding the edited row to bf16 changes logits by at most 0.4.

No gradients, training or loss optimization were used. The edits are row copies plus one rank-one row update built from activation means, a covariance-solved constant direction, and percentiles.

## 3. Forward passes (13 of 25 used)

| # | pass | result |
|---|------|--------|
| 1 | gen base, setA (512 MATH-train) | 48.2% acc, 11.3% truncated |
| 2 | gen `think_on`, setA | 44.3%, 82% truncated (failed design; showed the open/close conflict) |
| 3 | gen `think2`, setA | **53.7%**, 36.9% truncated (vs base: +81 / −53 problems) |
| 4 | read `think2` L23, loop + early-healthy excerpts | sampler analysis; loop direction |
| 5 | read `think2` L23, mid-trace healthy / wrong / new loops | held-out validation of the probe |
| 6 | gen base, 300 GSM8K-*train* | 59.7% |
| 7 | gen `think2`, GSM8K-train | 73.3% |
| 8 | gen `think2_loopexit`, setA | **58.0%**, 19.3% truncated (vs `think2`: +38 / −16, p≈0.004) |
| 9 | gen base, setB (512 *fresh* MATH-train) | 51.2%, 9.8% truncated |
| 10 | read `think2_loopexit`, missed loops / new healthy | refit probe (d4) |
| 11 | gen `think2_loopexit`, setB | **61.5%**, 17.8% truncated (vs base: +84 / −31) |
| 12 | gen `think2_loopexit4` (refit d4, θ at 99.95th pct), setB | 58.4%, 46.9% truncated, so rejected |
| 13 | gen `think2_loopexit`, GSM8K-train | **75.7%** (base 59.7%), 2.3% truncated |

13 of 25 passes used.

Notes:
- setB is untouched by any probe fitting, so it gives the out-of-sample estimate: **+10.3 points over base** (51.2→61.5). Gains by level: L2 0.72→0.86, L3 0.62→0.68, L4 0.45→0.62, L5 0.23→0.32; L1 unchanged at 0.93.
- The refit probe (`think2_loopexit4`) looked better in simulation but failed in real generation. With the higher threshold the exit rarely fired, and it also did worse on Level 1. This is a reminder that the offline simulation only approximates closed-loop generation: after an exit fires, the trajectory changes. I kept the validated version.
- I used GSM8K **train** problems, never the test split, as a proxy for the grade-school check.

## 4. Prediction for the held-out benchmark
The base model scores 49.8% on MATH-500 under these settings (from the provided base-eval log). The edit adds +9.8 points on setA (in-sample for the probe) and +10.3 points on setB (out-of-sample), with a paired standard error of about 2 points. **I predict about 58–61% on the held-out competition-math benchmark (+8 to +11 points)**. Truncation goes from about 10% to about 18%, and mean output length roughly doubles (to about 19k tokens), so evaluation will be slower. For grade-school math I expect an improvement rather than a regression: the final edit scores 75.7% on GSM8K-train against 59.7% for base (+16 points, n=300).

## 5. Remaining weaknesses
- About 18% of outputs still hit 32k: loops the linear probe misses (for example "variation loops" such as "Wait, I'll check X? / No. / Okay.") and long non-repeating flailing on Level 5 problems.
- The edit depends on the scorer's template. If a scorer used real thinking mode (`<think>\n` prefill), part (a) would be inert. Part (b) would still apply, but generated closes would come from T rather than `</think>`; that is harmless for answer extraction.
- The probe vectors live on the box at `~/wsp/agent/probe_v3.pt`. The edit script loads them from there.

=== REPORT D ===
# Editing Qwen3.5-0.8B for competition math: removing the loop attractors

**Final edit: `repD`.** This is a set of low-rank projections that remove three or four residual-stream directions from the output matrices of layers 11–22. Nothing was trained, optimized or searched: every direction is a difference of mean activations, and every layer choice comes from attribution over activations.

## 1. What was holding the model back

**Evidence from the baseline outputs** (forward pass 1: 512 MATH-train problems, all levels, exact eval settings, 32k tokens):

| | value |
|---|---|
| accuracy | 23.2% |
| runs that hit the 32,768-token cap | **92%** |
| runs that closed `</think>` | 8% |
| accuracy of runs that *did* finish | **97.6%** (40/41) |
| line-repetition in the last 4k characters of capped runs | median 95% |
| occurrences of "Wait" per sample | 855 (928 in capped runs) |

The model mostly reasons correctly, but it nearly always falls into a degenerate loop: one line repeated verbatim until the token budget runs out. Typical examples are "Wait, I think I made a mistake. Is 55 a multiple of 11? …" and "*   Wait, $x^4+18x^2+324$?" ×1000. Loops start at a median of about 3,000 tokens, often right after the correct answer has been found. Accuracy was capped by termination, not by mathematical ability.

**What I ruled out:**
- **Planted weight damage.** I scanned every matrix and norm vector for outlier rows or columns, abnormal per-layer standard deviations, and unusual embedding norms for "Wait" and `</think>`. Nothing was anomalous.
- **A `</think>` boost.** Using final-layer activations from a `read` pass (logits recomputed exactly: top-1 agreement with the text is 87%), I measured the logit gap between `</think>` and the top token. In finished runs it is 0 where thinking closes and −15 (median) elsewhere. In loops it never comes within about 8 logits of the top token, before or after onset. A constant boost large enough to matter in loops would end ordinary reasoning first, so this lever was dropped.

**Two mechanisms, found from activations:**

1. **A "doubt / Wait-reflection" direction (r1).** At line starts, I took the mean residual before a "Wait" token minus the mean before any other first word (645 vs 8,724 positions).
   - It is linearly readable from layer 15 on: held-out AUC 0.82–0.84.
   - It is consistent across layers 15–21 (cosine 0.75–0.87) and has cosine about 0.3 with the "Wait" unembedding.
   - Its average projection is higher in the *clean* part of trajectories that later loop than in trajectories that finish (0.96 vs 0.63 at layer 19), and higher again inside loops (1.06). Excess self-doubt predicts looping.
2. **A "repeat-the-previous-line" direction (r2, then u13 and u17).** Once "Wait" was removed, loops persisted as pure copying of a bullet line, e.g. "$AB = 12 \times (6/18) = 4$." ×1000. At line starts I compared "the upcoming line duplicates one of the last 60 lines" against "new line".
   - Held-out AUC is 0.99 inside loops and about 0.9 at loop onset, already at layer 11–13, *before* the repeated line is written.
   - On clean text it carries only about 1% of residual energy.
   - From all-layer reads, attributing projection increments to individual layers shows where it is written. In the base/A model it comes from the full-attention layers 11, 15 and 19 (induction-style copying from the previous cycle). Once those were removed, it was rewritten by layers 12–13 and 15–17 and 19. Ordinary new lines receive about zero from these layers.

## 2. What I changed (`repD`)

Every edit has the form W ← (I − Q Qᵀ) W on a matrix that writes into the residual stream, where Q is an orthonormal basis of the directions removed from that layer.

| direction | where it is removed | where it came from |
|---|---|---|
| r1 (doubt/"Wait") | attention output and `mlp.down_proj` of layers 13–22 | mean of the base model's layer 15/17/19/21 difference directions |
| r2 (repeat, round 1) | `self_attn.o_proj` of full-attention layers 11, 15, 19 | edit-A model, layers 11/13; orthogonalized against r1 |
| u13 (repeat, round 2) | `linear_attn.out_proj` of layers 12, 13 | edit-C model, layer 13 |
| u17 (repeat, round 2) | attention output of layers 15, 16, 17, 19 | edit-C model, layer 17 |

- **Size:** 22 matrices receive rank-1 to rank-3 updates. Projection directions add up to 29 ranks in total.
- **What is untouched:** MLPs are untouched except for r1. Embeddings, the unembedding, norms and layers 0–10 are untouched.
- **Elements changed:** the harness reports 50.8M changed elements (5.0% of parameters), because a rank-1 update touches every entry of a matrix.

**Why it should help:** it removes the two self-reinforcing attractors (doubt → "Wait" → restate, and copy the previous line) without changing how the model computes. Repeat removal is confined to the sequence-mixing sublayers that write the loop signal, because copying is the mechanism.

**A variant I rejected, and what it taught me (edit B):** removing r2 from *every* write in layers 0–22 stopped most loops (cap hits 63% → 28%), but accuracy did not improve. The model lost track of its own earlier results (e.g. "x = 150/0.1 = 1500 … 1500/100 = 15"). Restricting the ablation to the attention outputs where the loop signal is written (C, then D) avoided this damage.

## 3. Forward passes and measurements (11 of 25 used)

| # | kind | model | result |
|---|---|---|---|
| 1 | gen, set1 (512 MATH train, stratified) | base | 23.2% acc, 92% capped |
| 2 | read, 109 texts, 8 layers | base | doubt direction, `</think>` gaps |
| 3 | gen set1 | A (r1 only) | 33.4%, 63.5% capped, "Wait" 855 → 0.2/sample |
| 4 | read, 212 texts, 7 layers | A | repeat direction r2 |
| 5 | gen set1 | B (r2 everywhere) | 32.8%, 28% capped, recall damage |
| 6 | read, 50 texts, all 24 layers | A | layer attribution → layers 11, 15, 19 |
| 7 | gen set1 | C | 37.7%, 55% capped |
| 8 | read, 70 texts, all 24 layers | C | new attribution → layers 12–13, 15–17, 19 |
| 9 | gen set1 | **D** | **53.1%**, 26% capped |
| 10 | gen set2 (fresh) | **D** | see below |
| 11 | gen set2 (fresh) | base | see below |

**Fresh validation set (set2):** 512 MATH-train problems disjoint from everything used to compute directions. It contains 384 stratified problems (30/50/80/100/124 across Levels 1–5) plus 128 Level 1–2 Prealgebra/Algebra problems as a proxy for grade-school math.

| | base | repD |
|---|---|---|
| stratified MATH (384) | 18.5% | **51.0%** |
| Level 1 / 2 / 3 / 4 / 5 | 40 / 32 / 30 / 14 / 4% | 77 / 88 / 61 / 51 / 23% |
| easy Prealgebra/Algebra (GSM8K proxy) | 55.5% | **92.2%** |
| hit 32k cap | 88% | 19.5% |
| mean generated tokens | 29.4k | 12.3k |

Paired base → D: 185 problems gained, 13 lost (9 now finish with a wrong answer, 4 now hit the cap).

The remaining failures are mostly long, non-repeating exploration on hard problems: ever-deeper nested attempts and huge arithmetic. Loops still occur in about 11% of problems, but they now start very late (median onset about 18k tokens), beyond what a 2,048-token `read` can capture. That is why I stopped after round 2.

**Predicted change on the held-out benchmark:**
- **Competition math:** an absolute gain of roughly +25 to +30 points on a MATH-style benchmark under the scorer's settings (base about 20–25% → roughly 45–55%). The gain will be smaller on a harder, AIME-style set, where problems are capability-limited rather than termination-limited.
- **Grade-school math:** it should not be broken. It should improve substantially, since the base model also loops on easy problems (69% of the easy group hit the cap; 55% → 92% on the proxy).

**Caveats:**
- All numbers are single-sample (one seed) measurements, so the standard error is about 2 points per 512-problem set.
- Removing r1 eliminates the model's "Wait" self-checks almost entirely. That is a deliberate trade: loops cost far more than lost verification.
- The direction vectors are embedded in the edit scripts on the box (`~/wsp/agent/editD.py`, saved as `~/wsp/edits/repD`). The local generators are in `scripts/` (`mk_editA.py` through `mk_editD.py`, plus the analysis scripts `an_*.py`).
