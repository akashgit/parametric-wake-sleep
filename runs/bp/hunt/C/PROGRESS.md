# Track C progress (does the protocol's breakdown depend on the prover?)
- 00:09 pre-registration written: docs/self_extension/PREREG_SELFCOACH.md (before any Opus call). Code: scripts/analysis/hunt_C_selfcoach.py.
- 00:09 Step 0 launched (7 pieces: t28 3, t35 4; opus_task 8 attempts, early stop). Log: runs/bp/hunt/C/step0.log
- 00:13 Step 0 partial: t28 r1_2_r2_2 PROVED at attempt 1; t35 step4, step4_r1_2, step4_r1_3 PROVED at attempt 1; t28 step2, t28 step2_r1_2, t35 step1 still running.
- 00:13 Step 1 launched: 3 self-coach repeats in parallel (logs runs/bp/hunt/C/rep{1,2,3}.log, state rep{1,2,3}/). Step 2 (replay) launched alongside (independent of Step 1; log replay.log).
- 00:18 Step 0: t28 step2_r1_2 PROVED at attempt 2 (strict ok). Step 2 (replay) DONE: Opus, given only the winning tree's 10 statements + theorem, wrote a full proof at attempt 1; strict audit (real prefix, axioms) passes; 81.5k tokens, 18.3k output, $0.43. Self-coach: all 3 repeats split step2 in coach round 1; practice r1 in progress.
- 00:29 Step 0 DONE: all 7 split pieces fall to Opus directly (t28 step2 at attempt 6, 353k tokens; t28 r1_2 at 2; t28 r1_2_r2_2 at 1; t35: 1, 1, 1, 3). Strict re-check 7/7.
- 00:29 Step 1 DONE: self-coach SOLVES t28 in 3/3 repeats (rounds 1, 2, 2), strict audit 3/3. Opus tokens 437k / 809k / 847k ($1.25 / $2.24 / $2.55) vs protocol 265k ($1.38); winning trees depth 1 (ladder + first split) vs protocol depth 3.
- 00:29 Post-hoc (Lean only): Opus + initial ladder (Step 0's step2 + round-0 steps 1, 3) passes the strict audit, 410k tokens. Winning r1_2/step2 proofs close with 'apply (Φ 1).injective; simp' (rep1, rep2, step0); rep3 uses the purely-imaginary argument inline.
- 00:29 ALL DONE. Track C spend $11.65. Final numbers and interpretation: runs/bp/hunt/C/RESULTS.md. Outcome A (pre-registered): on t28 the prover was not needed for capability, only for cost (n = 1 theorem).
