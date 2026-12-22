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
