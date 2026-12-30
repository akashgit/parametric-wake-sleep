# Pre-registration: adaptive practice protocol v3, ONLY on theorems Opus definitively cannot prove (30 Dec 2026, written before launch)

Code: `scripts/analysis/adaptive3.py` (modes in its docstring). Driver: `scripts/adaptive3_run.sh main 5 8`. State: `runs/bp/adapt3/main/`.

## Why this run
- **v2 used the wrong test set** (`PREREG_ADAPT2.md`): 48 theorems that had survived 4 Opus attempts. Opus alone then solved 10 of them with 4 more attempts. All 3 of the protocol's solves were among those 10, so they show nothing about going beyond Opus.
- **The user's instruction (30 Dec, 18:00):** run the protocol ONLY on theorems we know conclusively that Opus cannot prove even after 8 attempts. Make every comparison fair.

## Test set (fixed)
- **The 38 theorems Opus failed in 8 attempts with Lean's feedback, and no others:** `runs/bp/adapt2/main/definitive38.json`, md5 of the sorted keys `4a3ddb5f72fdb068529c59e68de20afa`. Sets: det1 10, det2 10, der1 8, con1 10.
- **How we know Opus fails them:** 2 baseline attempts, then 2 more (E2), then 4 more in fresh sessions with Lean's feedback (v2's Opus-alone arm). Every one failed all 8.
- The fixed-plan pipeline (clean rounds 1–3 with three prover arms) never solved them either.
- No theorem is added or removed for any reason.

## Starting point
v3 continues from v2's state at the end of v2's round 4, restricted to the 38: plan trees, prover proofs, coach records with Opus usage, and solves. Rounds 1–4 are therefore v2's protocol and rounds 5–8 are v3's, and the report shows every round. `init` copies this state, then a union solve at round 4 records what v2's pieces already give (see "Solve" below).

## Changes from v2 (all decided before launch)
1. **Re-route.** For each blocking piece the coach can still (a) prove it itself or (b) split it into ≤ 4 easier lemmas. In addition, once per round it may write a ROUTE: a new proof of the theorem that avoids stuck pieces. A route is built from at most 4 new lemmas plus any ladder steps and plan pieces, and is checked by Lean. The theorem is proved if its ladder OR any route has all its pieces proved. Reason: in v2 a ladder step could never be replaced, so a false or wrong-route step blocked a theorem forever. In v2 3 of the 38 never got a valid split.
2. **Dependency fix.** A use of a piece written with its namespace (`Ns.name`) now counts as a use. v2 missed these, stored such proofs with no dependencies, and lost them in the whole-file check. This could only lose solves, never fake them. Prover proofs now also record which earlier pieces they use.
3. **Fair provers.** Both provers practise the same items with the same prompts. A piece proved by either prover counts as an available fact for both. So the two provers differ only in their weights.
4. **Coach answers are saved** (`answers/`), so failures can be diagnosed.

## Method (per round R = 5..8)
- **Coach (Opus, high effort):**
  - It works on every theorem not yet solved, on up to 3 blocking pieces: the deepest unproved pieces, alternating between the newest route, the ladder and older routes.
  - It sees the plan with PROVED / NOT PROVED marks and the provers' exploration: pass counts, the 2 latest failed attempts with Lean's errors, and nearby proofs.
  - Its options are (a), (b), skip, and one route.
  - One repair call is allowed if Lean rejects the answer.
- **Practice:**
  - The provers work on every theorem not yet solved, on up to 10 unproved pieces: blocking pieces first, then deepest, then newest.
  - Each prover makes 32 attempts per piece.
  - P = `bpc3`, the general prover.
  - S = a per-theorem specialist: a fresh LoRA trained from `bpc3` every round (rank 16, 2 epochs, at least 24 steps) on that theorem's prover-found proofs only. It is reset every round, never accumulated, and never trained on Opus's proofs.
- **Solve:** the theorem compiles in one file with no `sorry`. Its pieces may be prover proofs, pre-existing proofs, or Opus's own proofs and assemblies; its final proof is the ladder's assembly or a route.
  - U (the protocol) may use prover pieces from either prover.
  - P alone and S alone are also reported.
- Rounds 5–8 are fixed in advance; there is no early stop.

## Arms and fairness
- **Protocol (U):** the result that counts.
- **General vs specialist prover:** identical items, prompts and attempts. Compared at item level on pieces neither had proved before, with a paired sign test.
- **No fixed-plan arm.** In v2, at matched attempts, it proved 2 of 66 open steps in round 1 and 0 in rounds 2 and 3. That question is answered, and its GPU time goes to the protocol.
- **No new Opus-alone arm on all 38.** All 38 already failed 8 attempts, and re-measuring Opus there would repeat v2's mistake.
- **Matched-dollar Opus alone (`omatch`), on every protocol solve.** Opus alone continues on that theorem until its dollars there (v2's 4 attempts plus the new ones) reach the protocol's Opus dollars on it.
  - It uses the same procedure as before: fresh sessions of 4 attempts with Lean's feedback.
  - It sees the union of both lemma lists: its own same-region search AND the library lemma list the coach saw (only det1 has one). Earlier Opus-alone attempts never had the coach's list, so this closes that gap.
  - The protocol's dollars are every billed coach attempt on that theorem in v2 and v3 (including internal retries), plus its ladder ($0.35 per call) and the earlier pipeline's sub-ladders ($0.19 per call). The per-call means come from the ledger, since those calls were not costed per theorem.
  - There is a safety cap of 24 more attempts. If the cap is reached before the dollars match, the solve is reported as UNMATCHED and never counted as beyond Opus.

## THE definition of "beyond Opus" (agreed with the user, 30 Dec ~18:45)
**A theorem is beyond Opus if the protocol proves it (the proof passes the strict audit) and Opus alone, given at least the same number of Opus tokens on that theorem, fails.**
- Opus tokens = context read (including cached) + output, summed over every Opus call. Tokens, not dollars: prices change and depend on caching, but the token count is under our control.
- Protocol tokens = every coach call on that theorem (v2 and v3) + its ladder + the earlier pipeline's sub-ladders. The last two use per-call ledger means (ladder 20.9k context + 13.7k output; sub-ladder 22.4k + 6.0k), because those calls were not logged per theorem.
- GPU work for the small provers is not counted against the protocol. It is reported separately as attempts and trainings.
- Dollars and output tokens alone are reported as well, so other budget definitions can be read off later. `omatch` runs until Opus alone has used at least the protocol's total tokens, output tokens AND dollars. It logs the cumulative usage after every attempt.
- Opus alone's earlier usage counts only v2's measured attempts 5–8; attempts 1–4 were not logged per theorem. This can only give Opus alone more budget.
- The 8 failed attempts are how the 38 were chosen (the entry filter). They are not the success criterion.

## Outcomes (fixed)
- **Primary 1:** protocol solves out of the 38, by round (1–8).
- **Primary 2 (headline):** theorems beyond Opus by the definition above (equal Opus tokens). Also reported: the same at equal output tokens and at equal dollars. For each one, the report gives the pieces by source (prover / pre-existing / Opus) and whether the prover found a piece in this run.
- **Primary 3 (cost):** Opus tokens (context and output) and dollars per protocol solve; the curve of solves against cumulative coach tokens by round. Opus alone's spend on these 38 (attempts 5–8) bought 0 solves *by construction of the set*, so the fair cost comparison is per solve, at matched dollars (`omatch`). GPU work is reported as prover attempts and specialist trainings.
- **Secondary:**
  - Bar B on every protocol solve: Opus re-proves every prover-found piece itself (2 attempts each), and the same tree then compiles. Passing bar B means the prover was not needed for capability.
  - The strict audit on every solve: real file prefix, `#print axioms` standard only, statements unchanged.
  - General vs specialist prover at item level.
  - How often the coach routes, splits, proves or fails.

## What we conclude
- **Beyond Opus ≥ 1:** the protocol proves a theorem that Opus alone cannot, at 8 attempts and at matched dollars. Bar B then tells whether the small prover was needed, or whether Opus with the plan suffices.
- **No protocol solves after round 8:** on Opus-proof theorems, this protocol at this budget does not get past Opus. The diagnosis (coach failures, depth, prover pass rates) goes into ALL_RESULTS.

## Budget
- Experiments cap $1438.55 (the user added $200 on 30 Dec, 18:00). Spent $1147 at registration.
- Estimates: coach about $80–100 (38 theorems × 4 rounds × $0.5–0.65, falling as theorems are solved); `omatch` up to about $3 per solve; bar B about $2 per solve.

## Smoke tests (before launch, on a scratch copy `runs/bp/adapt3/smoke`)
- **One real round-5 coach call** (t15, which got no valid split in v2): it split step 3 into 2 lemmas, which Lean accepted.
- **Synthetic route on t28, checked by Lean:** a route with one new lemma was accepted. Resolution used it when the ladder was marked failed, and the route lemma's practice context contained the ladder steps.
- **Union solve of t28 from v2's pieces:** solved, with pieces from pre-existing proofs 2, the prover 3, Opus's own proofs 2 and Opus's assemblies 3. So t28 will be recorded as a protocol solve at round 4, and gets `omatch`, bar B and the audit like any other.

## Changes after registration
**Before launch, after an independent review by a fresh-context agent (30 Dec, ~18:40). Each fix makes the comparison fairer or stops a lost solve; none can create a solve.**
1. `omatch` now runs until the dollars really match, with a 24-attempt safety cap; unmatched solves are never counted as beyond. It now sees the coach's lemma list as well as its own. The protocol's dollars now include retried attempts, the ladder and the sub-ladders.
2. Every solve must pass the strict audit before it counts as beyond. The driver runs the audit, `omatch` and bar B in the background after every round (Lean on rhbuild), and again at the end.
3. `init` recomputes the dependencies of every stored v2 proof with the fixed rule: 15 corrected. Example: t5's round-1 split had been stored with no dependencies, which would have made t5 look proved and frozen it.
4. Pieces that failed the latest whole-file check are remembered and excluded when choosing work (so a theorem that resolves on paper but fails in Lean keeps getting work). A piece that has a prover proof waiting on an unproved earlier piece is not practised again; the piece it waits on becomes the blocker.
5. Prover proofs depend on every earlier piece they name, proved or not (was: proved ones only).
6. `init` refuses to run before v2 has finished round 4. The driver starts with a union solve of the state after round 4.
7. The driver aborts a round if any practice process fails, so P and S stay matched. A practice record counts only real prover outputs; fewer than half → infrastructure failure, retried.
8. Coach: a theorem whose pieces were already accepted this round is never redone after an infrastructure failure; route ids are unique; answers are appended, not overwritten.
9. Solve is retried once per round for infrastructure failures; stored sources are no longer truncated.
10. Up to 10 pieces per theorem per round are practised (v2: 8); the set is smaller (38 vs 48), so the total prover work per round is similar.
11. (30 Dec ~18:45, with the user) The definition of beyond Opus is now equal Opus TOKENS, not dollars (section above). `omatch` matches tokens, output tokens and dollars, and logs usage after every attempt.
12. (30 Dec ~18:50, the user) The small provers' generated tokens are logged per practice item (vLLM's count) and reported as a statistic; v2's are estimated from its attempt counts.
13. Launched 18:52 EST (30 Dec) as `adaptive3_run.sh main 5 8`. `init` was run once v2's round-4 coach and P/S practice had finished; v2's fixed-plan arm was still finishing its last items and is not used here. The start-of-run union solve recorded t28 as solved at round 4 (pieces: pre-existing 2, prover 3, Opus's own proofs 2, Opus's assemblies 3).
14. Caveat added to ALL_RESULTS: the earlier Opus-alone attempts on det1 never saw the library lemma list that the protocol's coach and provers saw (bar A results on det1 carry this caveat, including E8).
