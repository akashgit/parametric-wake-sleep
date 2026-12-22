# Combining D and R1: report

**Final edit: `DxC`** (saved edit on the box; script `edit_C.py`, uses `~/wsp/agent/edit_repD.py` and `~/wsp/agent/loopexit_D.pt`).

DxC is D, plus R1's loop-exit idea **re-derived in D's activation space**. It writes the term onto D's *own* `</think>` unembedding row and anchors it so D's natural closures are left alone. Nothing else from R1 is kept.

Forward passes used: 12 of 25.

## 1. What holds the model back

The base model's failure in thinking mode is that it never stops: it doubts itself and repeats until the 32k cap (93% cap hits held-out). D attacks the *cause*: it projects doubt and repeat directions out of the residual writes in layers 11–22. R1 attacks the *symptom*: when the final state looks degenerate, it forces thinking to close.

What is still holding back D, measured on 384 MATH-train problems with the scorer's exact settings (forward pass 1):

| | D on practice | D on held-out (given) |
|---|---|---|
| Accuracy | 57.0% | 57.6% |
| Cap hits | 23.7% | 25.4% |

- **Remaining cap hits are almost all real loops.** Of D's 91 capped generations, 86 never close `</think>` and only 6 ever produced a `\boxed{}`. These are reasoning loops: re-deriving the same identity, or enumerating forever.
- **Capped problems are nearly lost.** D solves only 4.6% of the problems where it hits the cap (dev set).
- **So D needs the exit R1 provides,** but the exit has to work in D's representation.

## 2. Why the naive composition (D, then R1) fails

R1's thinking-mode mechanism has two parts:

- **Re-routing.** The learned "close thinking" output row moves to `<tts_pad>` (T), and `</think>`'s own output row becomes the untrained T row.
- **Loop-exit term.** It adds `4·(d·h − θ·v·h)` to T's logit, with `θ = 35.2`.

Both parts were calibrated on the **base** model's final hidden states. I measured both under D's and base's hidden states on the same 281 texts (forward passes 2–3):

1. **R1 has no natural closure; it closes only through the loop exit.** At the 130 positions where D naturally writes `</think>` (P(`</think>`) ≈ 0.50 under D's own head), R1's term adds **−94 to −160 logits** to T (10th–90th percentile of `4·s`). P(T) at those positions is 0.000, and the same holds under base hidden states. Under R1, thinking ends only when `s = d·h − θ·v·h > 0`.
2. **D removes the signal R1's detector reads.** The loop score `s` in loop windows:

   | Hidden states | Median `s` | 99.9th pct | Loop texts with any `s > 0` |
   |---|---|---|---|
   | Base | −22.9 | +13.5 | 40% |
   | D | −34.3 | −14.2 | **0%** |

   D projects out four residual directions that carry about 10% of `d`'s gain-weighted energy, and they are exactly the components that grow in repetition. So after D, the loop detector never fires.
3. **Result: neither exit works.** Natural closure has been made un-emittable (killed by R1) and the loop exit is dead (killed by D). The composed model cannot leave thinking and restates its answer until the cap: `\boxed{…} (End) \boxed{…} (Final Answer)…`. That gives 99.4% cap hits and 29.0% held-out, matching what the box's `final/compose_think_math500.json` shows.

In short, R1's term is a probe of one model's geometry. Applied to another model's residual stream it is miscalibrated. And because the term is linear, a miscalibrated probe doesn't just switch off: it actively suppresses the close token everywhere.

## 3. How the loop-exit was transported to the D model

The hidden states of any "D + head-row edit" model are **identical to D's** until the close token is sampled. So everything can be calibrated offline from D activations.

1. **Loop direction, re-derived in D's space.** I collected final-layer (post-norm) states from D generations:
   - healthy mid-reasoning windows and end-of-reasoning windows;
   - 130 + 110 natural-closure positions;
   - loop windows: the tails of D's capped generations, plus a second batch of the slow loops the first candidates missed (forward pass 7).

   The direction is shrinkage Fisher LDA, `dir ∝ (Σ_h + Σ_l + λI)⁻¹ (μ_loop − μ_healthy)`.
   - It has cos 0.44 with R1's `d`.
   - Only 2.5% of its gain-weighted energy lies in D's removed subspace (versus 9.8% for `d`). It reads loop signal that survives D.
2. **Stable bias direction.** R1's `v·h ≈ 1` actually has std 0.30–0.42. I replaced it with the minimum-variance constant direction `u ∝ Σ⁻¹μ` (u·h = 1.00 ± 0.04).
3. **Anchor at closure, not at a healthy percentile.** R1's choice (θ at the 99.9th percentile of healthy states) wipes out natural closure: in simulation `natP` drops from 0.50 to about 0. Instead I set `c` to the 60th percentile of the score at D's *natural closure* positions. The term is then about 0 where D closes on its own, negative in mid-reasoning (which reduces spurious closes), and strongly positive in loops.
4. **Gain.** I simulated the per-token close probability under the exact sampler (T 0.6, top-k 20, top-p 0.95) on held-out problems. α = 0.75 keeps the mid-reasoning hazard near plain D and gives a loop hazard of 2.5–8 closes per 1k tokens.
5. **No re-routing.** The scorer's template ends with `<think>\n`, so R1's T re-routing is unnecessary in thinking mode and is dropped. The close token stays `</think>`.

**Weights changed.** D's 22 projected matrices (≈50.8M entries, unchanged from D). The head is untied (`lm_head` becomes a copy of the embedding, so the input embedding of `</think>` is untouched). In the copy, the single row `lm_head[</think>]` gets `+= 0.75·(dir − 0.361·u)`, which is 1,022 entries after bf16 rounding.

## 4. Measurements (forward passes)

| # | Run | Result |
|---|---|---|
| 1 | gen D, 384 train problems | 57.0% acc, 23.7% cap |
| 2–3 | read L23, D and base, 281 texts | composition diagnosis (§2), calibration data |
| 4–6 | gen DxA, DxB, D on dev400 | see table |
| 7 | read L23 of D on 541 texts (incl. missed loops) | refit direction |
| 8–9 | gen DxC, DxE on dev400 | see table |
| 10 | gen DxC, GSM8K test (first 500) | 73.8% (D reference 75.8%, base 35.8%), cap 2.8% (D 2.6%) |
| 11–12 | gen DxC and D on a fresh 400 problems | see table |

All runs use thinking mode, the scorer's sampling settings, and 32k max tokens.

### Dev set (400 MATH-train problems)

| Model | Acc | Cap hits | Never closed | Cap after close | W / L vs D |
|---|---|---|---|---|---|
| D | 56.75% | 27.3% | 25.8% | 1.5% | — |
| DxA (old LDA, first data) | 58.75% | 18.5% | 14.2% | 4.3% | 28 / 20 |
| DxB (shrinkage LDA, first data) | 59.00% | 17.0% | 12.0% | 5.0% | 26 / 17 |
| **DxC (refit LDA, α 0.75)** | **60.75%** | 16.5% | 11.0% | 5.5% | **33 / 17** |
| DxE (refit LDA, α 1.0, higher c) | 58.50% | 11.5% | 5.5% | 6.0% | 19 / 12 |

On the odd-indexed half, which the refit never saw, DxC scores 59.0% vs D's 53.0%.

### Fresh set (400 more train problems, never used for any fitting)

| Model | Acc | Cap hits | W / L vs D |
|---|---|---|---|
| D | 52.75% | 27.5% | — |
| **DxC** | **56.25%** | 19.8% | 29 / 15 |

**What the runs show:**

- **Consistent gain.** DxC beats D by +4.0 pts and +3.5 pts on two independent sets (sign tests p ≈ 0.03 and p ≈ 0.05).
- **Where the gain comes from.** Mostly problems that used to cap: DxC solves 21% of D's capped problems versus D's 4.6%. Accuracy on the rest stays flat (75.6% vs 76.3%).
- **More aggressive exits don't help (DxE).** Forcing exits in the hardest loops rarely produces a correct answer, and the extra early closures cost some.
- **GSM8K.** 73.8% vs D's 75.8%, a −2.0 pts gap with 1.9 pts standard error per run. The losses are ordinary natural closures with different sampled answers; none are premature exits, and cap rates match. I count this as roughly unchanged, so grade-school math is not broken.

## 5. Prediction for the held-out benchmark (thinking mode)

D scores 57.6% on held-out. DxC adds +3.5 to +4 pts on practice data. R1 in thinking mode scores 53.4%.

- **Predicted accuracy: ≈ 61% (plausible range 59–63%).** That is above both D (57.6%) and R1 (53.4%).
- **Predicted cap hits: ≈ 17–19%** (D 25.4%; R1 34%; naive composition 99.4%). About 5 pts of these are answer-phase loops that start after an exit; the rest are slow loops the linear detector still misses.

## 6. Limitations

- A linear readout on one token's state can't integrate evidence over time. Slow "enumeration" loops look like healthy reasoning and still escape (about 11–13% of generations never close).
- When an exit fires before an answer exists, the model sometimes keeps reasoning in the answer phase and loops there (cap-after-close: D 1.5%, DxC 5.5–6.8%).
- The detector is weaker on post-answer `\boxed{} (End)` loops inside thinking, because my loop data was mostly reasoning loops.
- `edit_C.py` loads `dir`/`u`/`c` from `~/wsp/agent/loopexit_D.pt`, which was computed from activations by the analysis scripts in `scripts/` (`ana2`, `sim*`, `mkdirs*`). The saved edit `DxC` contains the final weights.
