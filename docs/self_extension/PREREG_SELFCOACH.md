# Pre-registration: does the protocol's breakdown depend on the small prover? (Track C, 31 Dec 2026, written before any Opus call)

Code: `scripts/analysis/hunt_C_selfcoach.py` (modes `step0`, `selfcoach --rep K`, `replay`, `report`). Outputs: `runs/bp/hunt/C/`. Progress: `runs/bp/hunt/C/PROGRESS.md`; final numbers: `runs/bp/hunt/C/RESULTS.md`. Motivation: `runs/bp/breakdown_check/REPORT.md` (§1 t28 move by move, §5 this experiment), `ALL_RESULTS.md` #31, #33, #34.

## The question
We said: "given the protocol's final plan, Opus proves every piece itself (bar B), so the small prover was not needed." But the coach only splits pieces the prover failed, after reading the prover's attempts, and a branch stops wherever the prover succeeded. So the prover decided where the tree went deeper and where it stopped. **Does the breakdown that solved t28 depend on the prover?** t28 = `star_sqrtNegDInE` (der1), the only protocol solve beyond Opus alone at equal tokens (#31: protocol 265k Opus tokens, 49k output, $1.38 incl. ladder estimates; Opus alone failed 12 attempts at 540k tokens, $1.86).

## Step 0: would Opus have failed the same internal nodes? (cheapest)
- **Pieces** = every piece the prover failed and the coach then split, in the winning trees:
  - t28 (`runs/bp/adapt3/main/tree.json`): `star_sqrtNegDInE_step2` (split in coach round 1), `…_step2_r1_2` (round 2), `…_step2_r1_2_r2_2` (round 3). 3 pieces.
  - t35 `taylorAtZero_prod_comp_mul` (`runs/bp/adapt2/main/tree.json`): `…_step4` (round 1), `…_step4_r1_2` (round 2), `…_step4_r1_3` (round 2), `…_step1` (round 3). 4 pieces.
- **Procedure:** `bpwake.opus_task(dict(name, stmt), ctx, lib, 8)`: up to 8 attempts with Lean's feedback in one conversation, stop at the first success. High effort (`runs/opus_effort`). `OPUS_TAG=hunt_C_step0`. Lean check failures caused by infrastructure are re-checked (the same proof), never counted as attempts.
- **Context = the prover's context for that piece just before the coach split it** (adaptive3's `node_ctx`): the elided file prefix, the earlier ladder steps as facts, and the pieces listed before it in its step that existed before the split round AND were proved (by the prover, pre-existing, or by the coach's own proof) by the end of the previous round. `lib` = adaptive3's lemma list (empty for der1, as the prover had). The piece's own sub-lemmas are never shown.
- **Strict re-check of any success:** the proof compiles after the REAL file prefix with the same facts as `sorry`, no `sorry` warning inside the piece, no banned token, and `#print axioms` of the piece lists only `propext`, `Classical.choice`, `Quot.sound` plus `sorryAx` only if the proof names one of its given facts.
- **Readout (informative only; it does not change Steps 1–2):**
  - Opus fails a piece in 8 → an Opus-only loop would have reached the same split point; Opus's own failure gives the same "still hard" signal there.
  - Opus proves a piece → the prover's failure sent the tree deeper than Opus needed at that node. If Opus proves t28's step 2 directly, then Opus + the initial (non-adaptive) ladder already solves t28, which would be a cheaper explanation of #31 than "the adaptive decomposition".
- Prior: Opus failed step 2 of t28 at 2 attempts in the clean rounds (E7, `der1/opus_steps.jsonl`).

## Step 1: the Opus self-coach control (the real test), t28 only
**Same loop as `adaptive3.py`, minus the prover.** Functions are copied from adaptive3 into `hunt_C_selfcoach.py` unchanged except where listed under "Differences". adaptive3.py, runs/bp/adapt2 and runs/bp/adapt3 are read only.

- **Starting state:** the same initial ladder as the protocol (`der1/teach.jsonl`: steps 1–3 and the assembly), the same file prefix, an empty tree. **No pre-existing pieces:** steps 1 and 3, which the prover proved in the clean rounds, start OPEN. The clean-round prover information (`tries`, `errs`: "0/160 … aesop failed | rfl failed") is not shown.
- **Round 0 (replaces the clean rounds' prover practice):** Opus practice on every open piece (steps 1–3), then a whole-file solve.
- **Rounds R = 1..8**, each: coach R → Opus practice R → solve R. Stop at the first solve, after round 8, or at the budget stop (below).
  - **Coach:** adaptive3's `COACH` text verbatim (prove / split ≤ 4 lemmas / skip / one route), with `{n}` = 2 (the number of attempts each open piece now gets per round), `plan_code`, `exploration`, `blocking` (up to 3 work items), one repair call, `check_item` / `check_route` / `compile_new` (Lean decides). The exploration is the protocol's format — "k/N prover attempts passed so far", the last 2 failed attempts with Lean's errors, up to 4 nearby practice-proved pieces with their proofs — filled with **Opus's practice attempts** in place of the prover's. The prompt text is not changed (it still calls the attempts "prover attempts"), so the only difference the coach sees is whose attempts fill it.
  - **Opus practice (replaces both provers):** adaptive3's `items_for` (open, non-pending pieces; blocking first, then deepest, then newest; up to 10). Each gets one `opus_task(dict(name, stmt), ctx, lib, 2)` (an attempt plus one Lean-feedback repair; adaptive3's `node_ctx` with only resolved pieces as facts, exactly the prover's context; Opus's prompt keeps the last 30,000 characters, the prover's kept 8,000). A success resolves the piece (source "practice", resolved exactly like a prover proof, including waiting on earlier pieces it names). Failures (code + Lean error) are stored where the prover's records went.
  - **Solve:** adaptive3's `resolve` / `try_solve` (the whole file compiles with no `sorry`, up to 8 repairs dropping failing options), then adaptive3's strict audit (real file prefix, unchanged statements, `#print axioms` only `propext` / `Classical.choice` / `Quot.sound`, no banned tokens).
- **Differences from the protocol, all decided now:**
  1. No small prover anywhere; Opus's 2 attempts per open piece per round replace 2 × 32 prover attempts.
  2. Pre-existing prover pieces start open; round 0 replaces the clean rounds.
  3. Routes are allowed from round 1. The protocol's rounds 1–4 (v2) had no routes and its coach prompt said "4 earlier attempts"; v3's text (used here for all rounds) says 8, which is true for t28. Routes can only help the self-coach.
  4. Round budget: up to 8 rounds (the protocol had 8 rounds available and solved t28 at round 4), stop at the first solve.
- **3 independent repeats** (`runs/bp/hunt/C/rep1..3`), run in parallel, `OPUS_TAG=hunt_C_step1_repK`.
- **Tokens:** every Opus call (coach and practice, including internal retries) is logged with context tokens (input + cache creation + cache read), output tokens and dollars. Compared with the protocol's **265k tokens (49k output, $1.38)**, which includes 1 ladder and 2 sub-ladder calls as per-call means; coach calls alone were 173k tokens (23k output, $0.67). The self-coach reuses the same ladder, so it is reported both without and with the same ladder estimate (34.6k tokens, 13.7k output, $0.33).
- **Outcomes and what each means (t28 only, n = 1 theorem):**
  - **A. At least one repeat solves t28 (strict audit passes):** Opus's own failures can steer the same loop to a proof, so the prover was not needed for capability on t28; it saved Opus tokens (report the ratio). Report k/3. If a solve happens at round 0 (Opus proves the initial ladder's open steps directly), neither the prover nor the adaptive coaching was needed: Opus + the initial ladder suffices, and #31's "the capability came from the adaptive decomposition" is wrong for t28.
  - **B. All 3 repeats fail (8 rounds, or the budget stop) and each used at least the protocol's 265k Opus tokens:** the prover's failure signal (where it failed, where it succeeded, its attempts) mattered for capability on t28. One theorem only.
  - **C. A repeat fails with fewer tokens than the protocol** (not expected: 2 practice calls already cost about as much as one coach call): reported as undecided for that repeat.
  - Also reported: the trees (does the self-coach find the "purely imaginary" split, `z^2 = -n, n > 0 ⇒ conj z = -z`?), where it splits compared with the protocol, and Opus practice pass rates per piece.

## Step 2: replay without the history
- A fresh Opus gets the file prefix and the lemma list Opus alone had (`B.context`'s retrieval statements, the same as the equal-token Opus-alone control), then the **statements only** of the protocol's winning t28 tree (the 10 pieces of the audited round-4 solve: 3 ladder steps + 7 coach lemmas, in file order, each `:= by sorry`), then the theorem. No proofs, no history, no exploration. It must output every lemma with a complete proof and the theorem with a complete proof (helper lemmas of its own allowed; statements unchanged).
- Up to 8 attempts with Lean's feedback, stop at the first success, `OPUS_TAG=hunt_C_step2`. Each attempt is compiled after the elided prefix; a passing answer then gets the strict audit (real prefix, statements unchanged, axioms, banned tokens); an audit failure is fed back as Lean's feedback and counts as a failed attempt.
- **Readout:** success → the final tree's statements are enough for Opus without the loop's history; then whatever the prover contributed lies in *finding* the tree (Step 1 tests that). Failure → Opus also needed the pieces handed to it one at a time (the loop), not just the statements.
- Not planned: a variant with only the first-level split.

## Budget and resources
- Track C ≤ $50 in all: Step 0 ≤ $10, Step 1 ≤ $11 per repeat (a repeat stops before its next Opus call once it has spent $11; a stopped repeat counts as failed if it has used ≥ 265k tokens, which $11 far exceeds), Step 2 ≤ $5. Global guard: no new Track C Opus call once the ledger's `hunt_C_*` total reaches $49. The global cap ($1638.55) is checked by `bpwake.opus` itself.
- Lean: `LEAN_REMOTE=rhbuild.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24`. No GPU.
- Order: this file → Step 0 → Step 1 (3 repeats in parallel) and Step 2 (independent of Step 1, run alongside it).

## Changes after registration
1. **Order.** Step 1 and Step 2 were launched at 00:13, while Step 0 was still running. Step 0 started first (00:08); 4 of its 7 pieces were finished, and the other 3 were in progress. Step 0 was registered as informative only, so this changes nothing in Steps 1–2.
2. **Post-hoc analyses (Lean only, no Opus; not registered; descriptive).**
   - `scripts/analysis/hunt_C_whichalt.py`: which alternative of a `first | … ` cascade actually closes the goal. It identifies the argument the winning proofs used.
   - `scripts/analysis/hunt_C_ladderonly.py`: assembles Step 0's direct proof of t28 `step2` with Opus's round-0 proofs of steps 1 and 3 and the initial ladder's assembly, then runs the strict audit.
3. **No other deviations.** No infrastructure failures, no budget stops, no repair calls needed by the coach. Total spend $11.65 of the $50. Results: `runs/bp/hunt/C/RESULTS.md`.
