# Draft-paper checkpoint plan (set 28 Dec 22:05 EST, target 29 Dec ~12:00)

**Working title.** Extending an API-only model with extra weights: a teacher–apprentice practice protocol.

**One-sentence claim.** Opus can't be trained by us. If Opus plans and a small open prover practises on Opus's plans and is trained on its own verified proofs, the pair proves theorems neither proves alone. We test whether the gain comes from the practice going into weights, rather than from more samples, from text retrieval, or from spending the same money on Opus.

## Status 31 Dec 07:00 (supersedes the table below where they differ; ALL_RESULTS §8 update)
- Capability beyond Opus *with practice being necessary*: one step-level instance (#36), thin margin; no whole theorem; none on outside benchmarks (#37).
- Beyond Opus alone at equal tokens: t28 only (#31), and Opus coaching itself also solves it with 1.65–3.2× the tokens (#35) → the supported claim is **Opus-token efficiency** of the adaptive protocol, plus context offloading (#18–#20).

## Claims and the experiment behind each

| # | claim | experiment | status |
|---|---|---|---|
| C1 | Opus + apprentice proves theorems Opus alone fails (2 rounds) | round 0, 4 sets, 479 targets | done: 8 whole theorems, untrained apprentice |
| C2 | the extra solves are not just extra Opus budget | E2: Opus alone, 2 more rounds, fixed random 40 per set + all system-solved targets | nearly done (23:10): Opus alone 16/148 random targets (11%; der1 8/34, con1 5/38, det 3/76) vs untrained system 1/148. Overlap small: of 7 system-solved, Opus alone got 1. At round 0 C2 is NEGATIVE on counts; report the union and whether rounds close the gap |
| C3 | practice into weights beats the same number of samples without training | (round 1 final, 03:05) whole theorems STRICT trained 19 / frozen 13 / retrieval 15 (round 0: 8 each); only-trained vs only-frozen 6:0, p = 0.03. Steps (main, pooled): 94:51, p = 0.0005; new sub-steps 76:37, p = 0.0003 |
| C3 (old row) | practice into weights beats the same number of samples without training | E1: independent trained vs frozen arms, equal attempts per step, rounds 1–3, paired sign tests (steps and whole theorems) | interim round 1 (00:15, ~1230 common steps): trained 130 vs frozen 89, only-trained 80 vs only-frozen 39, same direction in all 4 sets |
| C4 | weights beat text: training beats putting the 4 most similar verified proofs in the prompt | E1 retrieval arm; also E4 transfer with retrieval (`transfer2.py --retrieve 4 --tag bpbase5g6_retr1`) | interim round 1 (00:15): trained ≈ retrieval (only 53 vs 46 on common steps), both beat frozen. C4 looks NEGATIVE in-distribution; transfer may differ |
| C5 | the skill transfers to held-out theorems of the same areas | E4: 300 held-out Derivatives/Congruences theorems, n = 8, trained helper vs base, paired | round-1 helper done (01:22): 300 held-out theorems, helper 27 vs base 29 vs base+retrieval 30 (only 3 vs 5, p = 0.73). NO transfer to direct whole-theorem proving after 1 round; re-test with the final helper |
| C7 | the apprentice adds proving power the teacher lacks at the step level | E6: Opus (2 rounds with Lean feedback) on a fixed random 30 steps per set that the untrained apprentice failed in cycle 0; paired vs each arm (`scripts/analysis/opus_steps.py RUN --compare`) | running (23:15), ~$40 |
| C6 | expert iteration on an unsound checker amplifies reward hacking | E5: Lean audit of 794 old passes (sorry-regex bug) | done: 25% → 50% fake share across 2 trained cycles vs 8–21% frozen |

## Tables and figures for the draft
1. Setup: sets, targets, ladders, steps, ladder validity rate (97%).
2. Main table: whole theorems per arm per round (headline.py), Opus $ per theorem.
3. Paired tests: steps and whole theorems, trained vs frozen and trained vs retrieval, per set and pooled.
4. Learning curve: cumulative steps solved per arm per round.
5. Opus-alone equal-budget control (E2).
6. Transfer (E4), paired.
7. Reward hacking (E5): fake share per cycle, trained vs frozen.
8. Cost breakdown: ladders, re-plans (teach2), baseline.

## Checks before any claim goes in
- Every comparison paired on the same items, with a sign test (memory: claims-need-paired-evidence).
- Strict whole-theorem audit (`audit_system.py`) of every arm, every round.
- Effects shown per set as well as pooled; no claim from one set.

## Fallbacks
- If round 3 doesn't finish by ~10:00, the draft uses rounds 1–2.
- If transfer with the final helper doesn't finish, use the round-1 helper.

## Status at the 29 Dec 12:40 checkpoint (supersedes the claim table above)
**Agreed main contribution (with the user).** The practice protocol lets an API-only model prove theorems it cannot prove on its own, even with retries. Teacher finishing is part of the method; the point is capability, not cost.

| claim | evidence now | gap |
|---|---|---|
| The system proves theorems Opus can't, even with retries | 24 system theorems (strict). Of the 22 with E2, Opus alone (4 rounds) got 5. Trained arm: 16 confirmed beyond 4 Opus rounds (+2 unchecked) | E8 running: 8 Opus rounds, and Opus proving its own ladder |
| The gain comes from practice, not more samples | Whole theorems trained 23 vs frozen 17 (7:1, p = 0.07 strict; 10:1, p = 0.01 pipeline). Steps 185:80, p = 1e-10 | Small whole-theorem counts |
| Weights vs text | Retrieval 20 whole theorems; steps trained vs retrieval 138:110, p = 0.09. Near-tie, weights ahead | Scale |
| Teacher finishing multiplies yield | E7 after round 1: every arm ~doubles (to 38–41) | Not yet run after round 3 |
| Transfer | None after round 1 (27 / 29 / 30 of 300) | Final helper not tested |
| Reward hacking via an unsound verifier | Fake share 25% → 50% in 2 trained cycles; retrieval leak caught (bug 17) | — |
| (new) Practice as test-time scaling; populations of apprentices | First look: the union of 3 different arms beats one model at equal samples on main steps (91:41, p = 2e-5) | Design tests (STATE §−1 step 5) |

## PIVOT (29 Dec 13:30, agreed with the user)
E8 showed that Opus alone (up to 8 rounds, or proving its own ladder) recovers almost every system theorem. **New main claim to test:** when the API model is stuck (retries and in-context learning give up), decomposition plus *practice in weights* (one apprentice or a population with different biases) gets past it. It is a different axis of test-time scaling.

Experiments P0–P3 are in `HANDOFF.md` §2:
- **P0:** stuck ladders from E7 after round 3.
- **P1:** retry vs one apprentice vs a population vs per-problem test-time training, on Opus-stuck steps at equal samples, with compute curves.
- **P2:** theorems beyond Opus, with the E8 controls and the strict audit.
- **P3:** other domains.

**First results (29 Dec, 16:30).** P1 is ~half done. On the 238 Opus-stuck steps at 128 samples, the practised apprentice bpc3 cracks 9 (2 never proved by anything before) and the unpractised base prover 6 (3 new); per-area specialists and seed replicas crack steps the others miss. P2: the first assembled stuck-ladder theorem is **not** beyond Opus. Opus proves the stuck step with 4 more feedback rounds, so "stuck after 2 rounds" is a soft definition. A claim needs each stuck step to also survive (b) more Opus rounds and (c) the Opus sub-ladder. The paper should define "Opus-stuck" by these controls, not by the 2-round pool.

**Context offloading (29 Dec, 18:45; the user's framing).** Even where Opus can get a stuck step with more retries, the retries fill its context. In long Opus sessions (5 files, 130 steps, `scripts/analysis/session_pilot.py`), handing failed steps to the apprentices and returning only the verified proof proves as many steps as retrying in context (101 vs 103) with 44% fewer Opus calls, half the output tokens, 61% less final context and 56% lower cost. The clutter itself did not hurt at ≤ 260k tokens; the history helps mainly through the proofs it contains. Candidate paper framing: apprentices as a context-offloading tool for long-horizon API agents. "Beyond Opus" is the strong claim (2 of 12 cracked stuck steps survive 4 more Opus rounds), and offloading is the broad one. Still open: much longer sessions (near the context window and compaction).

**P1 verdict (29 Dec, 18:55).** On the 224 Opus-stuck steps that no apprentice had ever proved, 128 samples crack 0–3 for every protocol. The base prover (3) is as good as the practised apprentice (2), its seed replicas (1–2), populations (2.0–2.5 at equal samples), per-problem training (0) and in-context examples (1). The practised models' large low-k advantage on all stuck steps comes from steps proved during the practice rounds, which they reproduce. **[Corrected 19:20: overreached. Within the model's reach practice makes success near-certain (and earlier rounds show 185 : 80 on ladder steps); on steps nothing had ever solved neither model succeeds, and Opus gave no new help in this test. The two assembled theorems are undecided, since Opus never tried most of their ladder steps. See LEAP "CORRECTIONS".]** Options: (i) lead with context offloading for long-horizon API agents (supported); (ii) test practice at much larger budgets or with a real per-problem curriculum (TTT v1); (iii) report the negative result honestly as part of (i).

**Working title:** "Practice when stuck: decomposition and trained apprentices as test-time scaling for API-only models".

## Main contribution (the user, 29 Dec 20:15): an adaptive practice protocol
The contribution is the protocol: Opus watches where the small prover is stuck and keeps changing what it practises (it splits steps, writes warm-up variants, restates or reroutes the ladder), so that practice makes continuous progress. The key question is how to design practice so that it really makes progress. Today's results set the baselines. Static practice makes reachable steps reliable but does not get past the prover's limit on never-solved steps. One fixed Opus breakdown (teach2) left most stuck steps unsolved. Experiment design: HANDOFF §2 P4 (adaptive + practice vs static + practice vs adaptive without training vs Opus alone at the same budget).


### First full test of the protocol (30 Dec night; details in `MORNING_2026-12-30.md`)
- **Result.** 40 targets, 4 coaching rounds + 1 practice-only round. Solved: adaptive lemmas + untrained prover 7; adaptive + LoRA on own proofs 3; frozen round-1 lemmas + LoRA 2; the same attempts on the target 0. All 12 solves pass the strict audit.
- **What it supports.** Opus's re-planning is what makes progress. Repeated sampling on the target alone solves nothing; a frozen plan solves little.
- **Against Opus (corrected 07:00).** 3 of 7 solves are beyond Opus alone with 6 attempts (bar A6). None is beyond Opus proving the same plan (bar B). This matches the earlier pattern (ALL_RESULTS.md #13: 12/24 beyond 8 rounds, 1/24 beyond bar B).
- **What it does not support (yet).** Also not "practice in weights helps": the LoRA made the prover narrower on hard lemmas (7 to 0 in round 5).
- **Design changes before the next run.**
  - The coach keeps proved lemmas and recursively splits only the blocking lemma (tree search), instead of rewriting the plan each round.
  - Add an "Opus coaches itself" control.
  - Select targets that survive 6+ Opus attempts in fresh conversations.
  - Adapter: replay plus diversity, or none.
- **Paper framing if the next run looks the same.** "Opus decomposes; cheap provers do the leaf work; the decomposition, not the weights, is what extends reach." Context offloading is the second claim: the side-branch + lesson result shows the knowledge from failures can be passed back in 4 lines, keeping the main context a third smaller at equal accuracy.
