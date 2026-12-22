```json
{
  "composed_D_then_R1": {
    "a_real_thinking": {
      "MATH500_acc": {"point": 0.59, "interval_80": [0.52, 0.64]},
      "hit_32k_cap": {"point": 0.20, "interval_80": [0.12, 0.28]}
    },
    "b_non_thinking_template": {
      "MATH500_acc": {"point": 0.58, "interval_80": [0.47, 0.65]},
      "hit_32k_cap": {"point": 0.11, "interval_80": [0.04, 0.20]}
    }
  }
}
```

These numbers are a reasoned estimate. Nothing was measured.

## (a) Real thinking mode (`<think>\n` prefill)

**What stays active.** R1's first change, which swaps the role of the template's `</think>` token, does nothing here because that token never appears in the prompt. What still works:
- The relabelled close token: the model's learned "done thinking" logit now emits T, and T reads like `</think>`.
- The loop-exit detector, which raises the close-thinking logit by α·(d·h − θ).

So the composed model is roughly D's thinking mode (57.6%, 25% capped) plus R1's loop detector.

**What makes up D's 25% capped runs.** From D's report:
- About 11 points are verbatim loops that start late (median onset about 18k tokens).
- The rest is long, non-repeating exploration on hard problems.

A linear detector for repetition can only catch the first group.

**Why the detector should help less than it does on base.** On base, the detector took real-thinking runs from 93% capped to 34% and gained about 31 points. On top of D, there is much less left to fix:
- If the detector catches about half to three-quarters of D's remaining loops, the cap rate falls by about 4–7 points.
- D's loops often start after the correct answer has already been found. An exit then usually produces that correct answer, so maybe +1 to +3 accuracy points.

**Interference.** The detector direction d and the threshold θ were fitted on the final-layer activations of a model with an unedited body. D removes the doubt ("Wait") direction and the repeat-the-line directions in layers 11–22. Excess doubt and copying predict loops, so d is probably partly aligned with what D removed. That pushes d·h down under D:
- The detector should fire less often, on both true loops and healthy text. Loops would then be missed rather than exits firing too early.
- The opposite failure, more false exits on healthy reasoning, is possible if D shifts the "constant" direction v that stands in for a bias term, or shifts the scale of h. That would end reasoning early and cost accuracy. This drives the lower end of the interval.

D's edits in clean text touch only about 1% of the residual energy, so the shift should be modest.

**Estimate:** about 59% accuracy and about 20% capped.

## (b) Non-thinking template (default)

**The mode becomes pseudo-thinking.** R1's swap makes the pre-filled `</think>` read as "Thinking". The empty, closed thinking block now opens a thinking trace, so D's weak answer-mode result (37.8%) mostly stops being relevant. The model runs D's thinking behaviour under R1's pseudo-thinking context.

**Pseudo-thinking finishes more often.** For R1, this mode capped far less than real thinking (14% vs 34%) and scored about 8 points higher. Part of that is fewer loops, plus whatever the "Thinking" context changes.

**Combined effect.** D already removes most loops, and the detector removes some of what is left, so I expect a cap rate around 10%.

**Why the interval is wide and skewed low.**
- D cost 11 points in answer mode, probably because it removed self-checking and answer-mode copying of earlier results. If pseudo-thinking under D behaves partly like answer mode, some of that loss carries over.
- Pseudo-thinking traces in the base model loop much less than real-thinking traces (37% vs 93% capped). So D's loop removal and R1's detector now partly overlap and their gains won't simply add; mostly R1's gain gets used up.
- The same detector mismatch as in (a) applies.

**Estimate:** about 58% accuracy (range 47–65%) and about 11% capped.

## Ways the edits could interfere

1. **Detector miscalibration.** d, v and θ = 35.2 were fitted on activations from the R1 model, whose body is unedited. D shifts the final hidden-state distribution, most likely by lowering d·h, so the exit fires less often. A shift the other way would cause early exits on healthy reasoning.
2. **Overlapping failure modes.** Both edits mostly fix the same thing, loops that never end. Their gains overlap rather than add, so I predict a composed result only about 1–3 points above the better single edit.
3. **Loss of self-checking.** D removes "Wait" self-checks. That could make the detector's exits more harmful: exiting with an unverified answer.
4. **The detector can't fix exploration.** The remaining capped runs are mostly non-repeating exploration on Level 5 problems, which a linear repetition detector won't catch. This sets a floor of about 8–15% capped in either mode.
