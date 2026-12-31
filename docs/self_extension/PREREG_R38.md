# Pre-registration: stage 1 of the factorized-search study (written 31 Dec 2026, ~10:50 EST, before any Opus call of M1/M2)

## Why (the framing agreed with the user on 31 Dec)
The paper: **verified decomposition is a way to spend test-time compute that differs from retrying.** Opus plans; a cheap verified executor (the small prover) attempts the pieces; Opus re-plans where the executor fails. In particle-filter terms (the user's framing), retries are independent particles over whole proofs, while the loop runs particles over finer-grained lemmas, each verified exactly. "Cannot" and "can, but slowly" are the same quantity, expected cost to a proof, on one spectrum.

**The gap this stage closes.** "The loop beats retries at equal Opus tokens" was measured only on the loop's 2 solves of the 38 theorems Opus failed in 8 attempts. On t28 retries failed at 540k ≥ the loop's 265k. On t11 retries solved at attempt 9. Across the 38 it was never measured. The loop solved 2 of 38 using $175 of Opus (34.8M tokens, `adaptive3.py rmatch --dry`). If retries given each theorem's loop budget solve more than 2, the loop (as run in v2/v3) is not a better search than retries on the very hard set, whatever happened on t28.

## M1: retries at the loop's budget on ALL 38 (`adaptive3.py main rmatch`, tag `r38_rmatch`)
- **Items:** all 38 of `runs/bp/adapt2/main/definitive38.json` (md5 of sorted keys 4a3ddb5f72fdb068529c59e68de20afa).
- **Procedure:** Opus alone with the O procedure: fresh sessions of 4 attempts, Lean feedback, high effort. Both lemma lists, the library-wide list (`T.libtext`) and same-region search, as the coach had. This removes the det1 information gap for the 10 det1 theorems.
- **Budget per theorem:** a fresh budget equal to the loop's whole Opus usage on that theorem: v2 + v3 coach calls, its ladder, and the pipeline's sub-ladders at ledger means (`protocol_use`). Median ~0.9M tokens, ~$4.4.
  - The selection attempts 5–8 are not counted against it, which can only favour retries.
  - Stop at the first success or when cumulative total tokens (context read incl. cached + output) reach the budget. Safety cap 40 attempts.
- **Check:** every retry success gets the strict re-check (real file prefix, statement unchanged, `#print axioms` standard only, no banned tokens) before it counts.
- **Primary outcome:** solves within budget, retries vs the loop (2: t28, t11), paired per theorem; sign test on the discordant pairs.
- **Decision rules:**
  - **Retries solve ≤ 2 and not t28 within 265k:** the loop is at least as good a search as retries on the very hard set at equal tokens. Proceed to stage 2.
  - **Retries solve ≥ 3 with ≥ 3 theorems only retries solve:** the v2/v3 loop is a worse search than retries on this set at equal tokens. Report that plainly. Stage 2 must then beat retries, and an improved search is necessary rather than optional.
  - In between: report the counts; no claim either way on the 38.
- **Secondary:**
  - the per-attempt success rate after 8 failures (the shape of the retry curve);
  - whether the 10 det1 theorems stay unsolved once Opus has the library-wide list.
- **Expected cost:** ~$100–130. Retry tokens have cost less per token than the coach's: $3.4/M on t28 vs $5.0/M for the loop. Ceiling $180.

## M2: screen for a larger very-hard set (`vh_screen.py`, tag `vh_screen`)
- **Candidates (selected on Opus-alone outcomes only):**
  - the 94 theorems of Opus's random sample (E2: 40 per set, all failed attempts 1–2) that also failed attempts 3–4 and were not in v2's 48. 3 of them had been solved by the fixed-plan pipeline; they are kept, because selection must not depend on the loop;
  - the 11 det1 theorems of E8 that survived 8 Opus attempts without the library-wide list. 2 of these are already among the 94, so 103 unique.
- **Procedure:** one fresh session of 4 attempts (attempts 5–8), the O procedure with both lists. Very hard = fails all 4.
- **Outcomes:**
  1. The expanded very-hard set = the 38 ∪ M2 survivors, frozen with an md5 in `runs/bp/vh/veryhard.json` before stage 2 is designed in detail.
  2. For E8's 11 det1 theorems: how many fall once Opus has the list. This decides whether E8's "12 of 24 beyond 8 retries" survives the information gap.
- **Expected cost:** ~$1.2 per theorem, ~$125.

## What stage 1 cannot show
- Anything about an improved search.
- The loop's 2/38 is one run.
- Stage 2 (factorized particle search vs retries vs Opus coaching itself at equal tokens, on the expanded very-hard set, with censored time-to-solve as the primary analysis) is pre-registered separately, after stage 1.

## Deviations (recorded during the run)
- **31 Dec 18:17Z, cost estimate.** Retry tokens cost $6.3/M in the first 78 calls (mean 25k tokens and 4.5k output per call), not the $3.4/M assumed from t28. Matching the loop's 34.8M tokens will therefore cost up to ~$218 (less with early solves), above the $180 "ceiling" written above. That ceiling was an estimate, not a design parameter. The design is unchanged: the budget is in total tokens, the agreed definition. The dollar reading is logged per attempt (`solved_within_dollars`). Retries reach dollar parity with the loop ($175) before token parity, so the dollar definition gives retries less.
