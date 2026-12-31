# Track C results: does the protocol's breakdown depend on the small prover? (31 Dec 2026, 00:05–00:30 EST)

Pre-registration: `docs/self_extension/PREREG_SELFCOACH.md` (written before any Opus call; deviations listed there).
Code: `scripts/analysis/hunt_C_selfcoach.py` (modes `step0`, `selfcoach --rep K`, `replay`, `report`); post-hoc Lean-only checks `hunt_C_whichalt.py` and `hunt_C_ladderonly.py`.
Data: `runs/bp/hunt/C/` (`step0.jsonl`; `rep1..3/` with `tree.json`, `res.jsonl` (Opus practice), `coach.jsonl`, `prompts/`, `answers/`, `solved.jsonl`, `audit.jsonl`, `log.txt`; `replay.jsonl`; `whichalt.jsonl`; `ladderonly.json`). Regenerate the numbers with `python3 scripts/analysis/hunt_C_selfcoach.py report`.

## Answer in one paragraph
On t28 `star_sqrtNegDInE`, the only protocol solve beyond Opus alone at equal tokens, **the breakdown did not need the small prover.** When Opus's own attempts replace the prover in the same loop, the loop solves t28 in **3 of 3 independent repeats** (at coach rounds 1, 2 and 2; the protocol needed round 4). Every proof passes the strict audit. **So on t28 the prover only saved Opus tokens.** The protocol used 265k Opus tokens, against 437k, 809k and 847k for the three Opus-only repeats (1.65–3.2×). The prover's failures also sent the protocol's tree deeper than Opus needed. Opus proves each of the three pieces the protocol split, directly (Step 0). The self-coach's winning trees have depth 1, against depth 3 for the protocol. A fresh Opus, given only the statements of the protocol's final tree, writes a complete audited proof at its first attempt (Step 2; 81.5k tokens). This is one theorem.

## Step 0: Opus attempts the split pieces directly (8 attempts with Lean feedback, stop at first success)
Each piece gets the context the prover had for it just before the coach split it: the file prefix, the earlier ladder steps, and the pieces already proved at that time. Every success also passes a strict re-check after the real file prefix, with standard axioms.

| theorem | piece (coach round that split it; the prover's record before the split) | Opus | Opus tokens (output) | $ |
|---|---|---|---|---|
| t28 | `step2` (round 1; prover 0/160) | **proved at attempt 6** | 352.8k (58.0k) | 1.69 |
| t28 | `step2_r1_2` (round 2; prover 0/64) | proved at attempt 2 | 135.4k (22.7k) | 0.78 |
| t28 | `step2_r1_2_r2_2` (round 3; prover 0/64) | proved at attempt 1 | 31.0k (3.4k) | 0.21 |
| t35 | `step4` (round 1; prover 0/160) | proved at attempt 1 | 35.7k (8.9k) | 0.31 |
| t35 | `step4_r1_2` (round 2) | proved at attempt 1 | 36.1k (1.9k) | 0.21 |
| t35 | `step4_r1_3` (round 2) | proved at attempt 1 | 41.3k (7.2k) | 0.31 |
| t35 | `step1` (round 3) | proved at attempt 3 | 212.2k (66.4k) | 1.68 |

- **7 of 7 pieces fell to Opus directly.** So at every split point of both winning trees, the prover's failure sent the tree deeper than Opus needed. Given enough attempts, an Opus-only loop would have stopped earlier.
- t28's `step2` is the core of the theorem. Earlier, Opus failed it at 2 attempts (E7). In the self-coach it also failed 0/2 in every 2-attempt session (8 sessions over the 3 repeats). In one 8-attempt conversation it fell at attempt 6.
- **Post-hoc check, not pre-registered.** I assembled Opus's step-2 proof with Opus's round-0 proofs of steps 1 and 3 (rep1) and the initial ladder's assembly. The result passes the strict audit (`ladderonly.json`). **So Opus plus the initial, non-adaptive ladder also proves t28, with no coaching and no prover**, at 410k tokens ($1.79). Opus alone failed at 540k. This is a single sample (attempt 6 of 8).
- Which argument the proofs used (Lean-only probe, `whichalt.jsonl`): Opus's step-2 proof closes with `apply (Φ 1).injective; simp [coe_sqrtNegDInE]`. This moves to ℂ through the injective embedding `Φ 1`, and `simp` finishes. Its first alternative (`algebraMap_star_comm` + `star √-d = -√-d` in the quadratic field) does not compile.

## Step 1: the Opus self-coach (the same loop, prompts and moves as the protocol; no prover anywhere)
**Setup.**
- Starting point: the same initial ladder as the protocol (steps 1–3 plus the assembly). All 3 steps start open, including the 2 the prover had proved before the protocol.
- Round 0 (in place of the clean rounds): Opus practice on the ladder steps.
- Each round after that: the coach (adaptive3's text verbatim, `{n}` = 2), then Opus practice, then a whole-file solve.
  - **Opus practice:** each open piece (up to 10) gets one `opus_task(..., 2)`, in the prover's context.
  - **Coach exploration:** it shows Opus's attempts and errors in the protocol's format, still labelled "prover attempts".
- Up to 8 rounds. 3 independent repeats, run in parallel.

| repeat | solved | winning tree | coach moves | Opus practice (passes/attempts) | Opus tokens (output) | $ | + same ladder estimate |
|---|---|---|---|---|---|---|---|
| 1 | **round 1**, audit ok | ladder + `r1_1`, `r1_2` (depth 1) | r1: split step2 → `r1_1` (`star` commutes with the coercion), `r1_2` (`star (algebraMap √-d) = -algebraMap √-d`) | r0: step1 1/1, step3 1/1, step2 0/2. r1: r1_1 1/1, **r1_2 1/2**, step2 0/2 | 436.6k (41.4k) | 1.25 | 471.2k, $1.58 |
| 2 | **round 2**, audit ok | ladder + `r1_1`, `r1_2` (depth 1) | r1: the same split. r2: split r1_2 → embedding `f` with `f (star x) = conj (f x)`, `(algebraMap √-d)^2 = -d`, `z^2 = -d → z.re = 0` (the purely-imaginary split) | r0 as rep1. r1: r1_1 1/1, r1_2 0/2, step2 0/2. r2: all 3 new lemmas 1/1, **r1_2 1/1**, step2 0/2 | 808.5k (74.3k) | 2.24 | 843.1k, $2.57 |
| 3 | **round 2**, audit ok | ladder + `r1_1`, `r1_2` (depth 1) | r1: the same split. r2: split r1_2 → `star √-d = -√-d` in the quadratic field, `star` commutes with `algebraMap` | r0 as rep1. r1: r1_1 1/1, r1_2 0/2, step2 0/2. r2: r2_1 1/1, r2_2 0/2, step2 0/2, **r1_2 1/2** | 846.6k (85.3k) | 2.55 | 881.2k, $2.87 |

**Comparisons on t28** (Opus tokens = context read including cache + output, over all calls):

| arm | outcome | Opus tokens | output | $ |
|---|---|---|---|---|
| Protocol (prover + coach; round 4) | solved, audited | 265k (coach alone 173k) | 49k (coach 23k) | 1.38 (coach 0.67) |
| Opus alone, 12 attempts (equal-token control, #31) | **failed** | 540k | 52k | 1.86 |
| Self-coach rep1 / rep2 / rep3 | **solved 3/3**, audited | 437k / 809k / 847k | 41k / 74k / 85k | 1.25 / 2.24 / 2.55 |
| Self-coach + the same ladder estimate (like for like with the protocol's 265k) | — | 471k / 843k / 881k | 55k / 88k / 99k | 1.58 / 2.57 / 2.87 |
| Opus + initial ladder, no coaching (post hoc, from Step 0) | solved, audited | 410k | — | 1.79 |
| Replay from the final tree's statements (Step 2) | solved at attempt 1, audited | 81.5k | 18.3k | 0.43 |

Notes on the self-coach:
- **First split.** In all 3 repeats it was the protocol's round-1 split (`r1_2` identical; `r1_1` generalised to any element), made after Opus's own 0/2 on step 2. This split was also in Opus's clean-round sub-ladder (REPORT §1).
- **Second split.** In 2 of 3 repeats Opus's practice failed `r1_2` in round 1 (0/2), so the coach split it in round 2, as the protocol did after the prover's 0/64. In rep2 that split is the protocol's purely-imaginary split. In rep3 it is a different idea. In both, Opus's practice then proved `r1_2` directly in the same round, so the winning trees stop at depth 1.
- **Which argument proved `r1_2`.** rep1 and rep2: `apply (Φ 1).injective; simp` (`whichalt.jsonl`). rep3: the purely-imaginary argument written out inline. The coach never needed a repair call, a route, or its own proof of a piece.
- **Against Opus alone.** Opus alone failed with 540k tokens. Measured against that, the self-coach solved within that budget in 1 of 3 repeats (rep1, 437k); the other two needed 1.5–1.6× more. At the protocol's own 265k tokens, no Opus-only variant tested had solved t28. That is the cost channel.

## Step 2: replay from the final tree's statements only
- **Setup.** A fresh Opus got the file prefix, the lemma lists Opus alone had, and the 10 statements of the protocol's audited round-4 tree in file order, each `:= by sorry`, then the theorem. It got no proofs and no history.
- **Result.** At **attempt 1** it wrote all 10 lemmas and the theorem, with no extra helpers. The answer compiles and passes the strict audit: real file prefix, unchanged statements, standard axioms only. Cost: 81.5k tokens (18.3k output), $0.43.
- **Reading.** The final tree's statements are enough for Opus without the loop's history. Its proof of `r1_2` is the coach's round-2 proof, word for word, which the statements nearly force.

## Strict audits
- Self-coach solves: 3 of 3 pass. Checks: real file prefix, theorem and piece statements unchanged, `#print axioms` lists only `propext`, `Classical.choice`, `Quot.sound`, no banned tokens.
- Replay: passes.
- Opus + initial ladder (post hoc): passes.
- Step 0: 7 of 7 pieces pass the per-piece strict re-check.
- Some proofs are `first | … | exact?` cascades. `#print axioms` rules out any `sorryAx`, and the probe shows which alternative actually closes the goal.
- Infrastructure failures: 0.

## Interpretation (pre-registered outcome A; one theorem)
- **What is shown on t28.** The self-coach solves t28 in 3 of 3 repeats. Opus's own failures steer the same loop to a proof, so **the prover was not needed for capability on t28, either for its pieces (bar B, #31) or for finding the breakdown.** What it contributed was cost: the protocol used 265k Opus tokens, the Opus-only loop 437k–847k.
- **The prover's selection effect was real, but it made the tree deeper, not better.**
  - Each of the protocol's 3 splits on t28 followed a prover failure (0/160, 0/64, 0/64).
  - Opus proves each of those 3 pieces directly (Step 0). The Opus-only loop stops at depth 1.
  - The protocol's 10-piece tree is not needed. The 5-piece tree (ladder + first split) suffices, and so does the initial ladder alone, if Opus gets 6 attempts on step 2 in one conversation.
- **Correction to #31 / #33.**
  - "Beyond Opus by the single definition (equal tokens): yes" stays true as a measurement. The protocol solved t28 at 265k tokens; Opus alone failed at 540k.
  - But "the capability came from the adaptive decomposition" is too strong. Opus with the initial ladder and no coaching also proves it (410k, single sample).
  - The protocol's advantage on t28 is Opus-token efficiency, which comes from the prover doing the easy pieces and attempts for free. It is not a capability Opus lacks.
- **Not shown.** Anything about other theorems. t28 is the only protocol solve beyond Opus at equal tokens, so n = 1.
  - t35 (Step 0 only): all 4 split pieces also fall to Opus directly, within 3 attempts. That is consistent with Opus alone solving t35 at attempt 2.

## Opus spend (Track C, ledger tags `hunt_C_*`)
| step | calls | context tokens | output tokens | $ |
|---|---|---|---|---|
| Step 0 (7 pieces) | 15 | 675k | 168k | 5.19 |
| Step 1 rep1 / rep2 / rep3 | 10 / 17 / 18 | 395k / 734k / 761k | 41k / 74k / 85k | 1.25 / 2.24 / 2.55 |
| Step 2 replay | 1 | 63k | 18k | 0.43 |
| **total** | 61 | 2.63M | 387k | **11.65** (of the $50 Track C budget) |
