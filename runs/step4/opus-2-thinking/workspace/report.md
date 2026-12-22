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
