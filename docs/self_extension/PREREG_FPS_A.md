# Pre-registration: stage 2a, the improved factorized search on the 38 (written 31 Dec 2026, ~15:30 EST, before any stage-2a Opus call)

## Why
Stage 1 (`PREREG_R38.md`; 23 of 38 done when this was written) shows the problem the user pointed to ("there's room for improvement in searching").
- On the 38 theorems Opus failed in 8 attempts, **retries at the old loop's per-theorem token budget solve the same 2 theorems the old loop solved**, and for fewer tokens: t28 at 168k vs 265k, t11 at 23k vs 1.16M. Both retry proofs pass the strict audit.
- After 8 failures, retries succeed on ~0.3% of attempts. So the set is genuinely very hard, and neither search makes much progress.
- **The question of stage 2a:** does the improved factorized search (`scripts/analysis/fps.py`, built and piloted on development items only) reach more of the 38 than retries and the old loop, at equal or lower Opus tokens?

## Design
- **Items:** all 38 of `runs/bp/adapt2/main/definitive38.json` (md5 of sorted keys 4a3ddb5f72fdb068529c59e68de20afa). The search was never tuned on them; the pilot used medium theorems that Opus solved at attempts 5–8.
- **Arm:** `fps.py loop` with budget **B = 500,000 total Opus tokens per theorem** (context read incl. cached + output, all calls). The theorem stops at B or at its first audited solve.
  - Plans: Opus's clean-round ladder (charged at its ledger mean) + 2 new Opus plans asked for a different route.
  - Coach: lean progress-report coach (prove / split / re-route).
  - Executor mixture: base : practised : practised-other-seed = 2 : 2 : 1, 64 samples per open piece at baseline. More samples go to plans with verified progress; sampling stops once a piece is proved. No training during the run.
  - Up to 10 rounds, so that the budget, not the round cap, binds.
  - Both lemma lists, as in every arm. Strict audit of every solve (built in).
- **Comparators at equal tokens** (read off existing logs, no new spend):
  - **Retries:** `runs/bp/adapt3/main/rmatch.jsonl`. A theorem counts as solved within 500k if its first success came at ≤ 500k cumulative tokens. For the 2 theorems whose retry budget was below 500k (t28 265k: solved at 168k; t5 395k: unsolved at 431k), state the censoring.
  - **The old loop (v2/v3):** per-theorem cumulative coach tokens by round. t28 was solved at 265k; t11 at 1.16M is not within 500k.
- **Opus coaching itself:** on every theorem the improved loop solves, `fps.py self` with the same B, to test whether the small prover was needed at equal tokens. At most $40.

## Analysis (fixed now)
- **Primary:** solves within 500k, improved loop vs retries, paired per theorem; exact sign test on discordant pairs. Also improved loop vs old loop.
- **Secondary:**
  1. Tokens-to-solve, censored at B, for every arm.
  2. For each theorem the loop fails: no valid plan, a piece nobody proved, or budget.
  3. Pieces proved by the small prover vs by Opus in winning trees.
  4. Self-coaching vs the loop on the loop's solves, tokens at solve.

## Decision rules
- **Improved loop solves ≥ 5 of the 38 within 500k, and its discordant pairs against retries are ≥ 4 : ≤ 1:** the improved search is a better search than retries on the very-hard set. Proceed to stage 2b, the ~80 new very-hard theorems from the screen with loop + retries at equal tokens. That needs the user's budget.
- **≤ 2 solves:** the improvement does not help on very hard items. Report that. The paper's claim narrows to cost on hard-but-reachable items, plus offloading and the practice mechanism. Rethink the search (plan diversity, refutation of false lemmas) before spending more.
- **In between:** report; extend to stage 2b only with the user.

## Cost and resources
- At most $4.4 per theorem at B = 500k (fixed ~86k + ~46k per coach round), so at most ~$170, plus ≤ $40 for self-coaching. Tag `fps_A`.
- Lean on wsp5 and rhbuild (split by item), executor on the 12 running prover servers. An expected 8–10 hours.
