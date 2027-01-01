# All results so far, in one place (compiled 30 Dec 2026, 07:00 EST)

**Rule for this file.** Every new result is added here first, and every summary is checked against all entries, not just the latest. Each entry gives the question, the setup, the numbers, its status (valid, void or corrected), and which bar for "beyond Opus" it uses.

Sources: LEAP.md (running log), STATE.md, RESULTS.md (generated tables), MORNING.md (26 Dec), MORNING_2026-12-30.md, docs/research-log.md. All step and theorem counts below come from the fixed checker and strict audit unless marked *void*.

## 0. Definitions (fixed from now on)

- **Prover:** DeepSeek-Prover-V2-7B, our small open model.
  - **Untrained prover:** the model as downloaded. It was called the "frozen" or "base" arm.
  - **Trained prover:** the same model fine-tuned on its own Lean-verified proofs of ladder steps, one round per training run.
- **Ladder:** Opus's plan for a theorem: 3–10 lemma statements (the "steps") plus a proof of the theorem from those steps.
  - A **sub-ladder** is Opus's finer plan for a single step.
- **Whole theorem proved:** every step proved and the assembly compiles. Strict audit: recompiled after the real file prefix, statements unchanged, and `#print axioms` lists standard axioms only.
- **Bars for "beyond Opus".** They differ a lot, so every claim must name one.
  - **Bar A, Opus alone with retries:** Opus fails the item directly with N attempts (Lean feedback between attempts). The main claim agreed on 29 Dec uses this bar: "the protocol lets Opus prove what it cannot prove on its own, even with retries".
    - A2 = 2 attempts (our "Opus-stuck").
    - A6 = 2 + 4 more in a fresh conversation.
    - A8 = up to 8 rounds.
  - **Bar B, Opus with the same plan:** Opus proves every step of the plan itself, and the same assembly compiles. Passing B means the small prover is not needed for capability, only for cost and context.

**From v3 on, ONE definition (agreed with the user, 30 Dec ~18:45): beyond Opus = the protocol's proof passes the strict audit, and Opus alone, given at least the same number of Opus tokens on that theorem (context read + output, all calls), fails.** Tokens, not dollars, because prices change. Dollars and output tokens are reported too. Bars A and B above remain as the way earlier results were measured.

## 1. Before the teacher–apprentice design (23–26 Dec; see MORNING.md)

| # | question | result | status |
|---|---|---|---|
| 1 | Does sleeping the prover on Opus's verified proofs (blueprint test, 549 theorems) help? | Opus alone 270/549. Prover alone ~13%; after sleep ~9%, worse (17 vs 4, p = 0.007), and it began inventing names. | valid (old checker; no `sorry` exploitation was possible there) |
| 2 | Can the prover fix the broken part of Opus's proof? | 1 real fix out of 44 | valid |
| 3 | Can a trained lemma finder beat keyword search? | It finds the original proof's lemmas better (42% vs 35% in the top 10), but Opus solves no more with it. Library-wide keyword search: 108 vs 85 region-only on 262 theorems. | valid |
| 4 | Made-up-math lab | Opus solves everything; the small model learns only from thousands of examples | valid |

**Lesson then:** a small model that copies Opus or looks things up adds nothing. Practice, volume and generalization were the untested regimes. That led to the teacher–apprentice design.

## 2. Teacher–apprentice, first version (26–28 Dec): VOID

The checker accepted `sorry` (bug 11), and expert iteration taught the prover to write `apply?` stubs (25% to 50% of the trained helper's passes were fake).
- **Old claimed numbers (void):** trained vs frozen steps 313 vs 247; whole theorems 39 vs 10; transfer 67/287 vs 45/287; carry-over 54% vs 37–41%.
- **What survived the exact audit (28 Dec 22:10):** a real practice effect on hard leftover steps (51 vs 33, only-trained 32 vs 14, p = 0.011); none on easy steps; carry-over flat.
- **Also from this period, unaffected:**
  - At cycle 0 (untrained prover), 3 of 6 audited whole proofs were solved by no Opus setup, with 5 Opus calls per theorem against the system's ~1.7. That audit predates the `sorry` fix, so this is superseded by E8 (#13).
  - Opus's own ladders and baselines were all genuine.

## 3. Clean replication, rounds 0–3 (28–29 Dec): VALID

**Setup.**
- 479 targets that Opus failed in 2 rounds, across 4 independent sets: Determinant files 15–28 (det1), Determinant files 1–14 (det2), Derivatives (der1) and Congruences (con1).
- 450 valid ladders.
- Three independent arms with equal samples (16 per step per round):
  - trained prover;
  - untrained prover;
  - retrieval (untrained prover + its nearest past verified proofs in the prompt).
- Opus re-plans stuck steps (sub-ladders) between rounds.

| # | measurement | numbers | reading |
|---|---|---|---|
| 5 | Whole theorems, strict, rounds 0→3 | trained 8→19→22→23; retrieval 8→15→19→20; untrained 8→13→13→17. Paired trained vs untrained 7:1 (p = 0.07); pipeline counts 26/17/20, 10:1 (p = 0.01) | practice adds theorems (weak to moderate evidence) |
| 6 | Steps after round 3, 3,844 steps, paired | trained vs untrained 185:80 (p = 1e-10); retrieval vs untrained 173:96 (p = 3e-6); trained vs retrieval 138:110 (p = 0.09). Every set favours trained over untrained. | practice clearly helps on steps; weights ≈ text, slightly ahead |
| 7 | Round 1 detail | trained vs untrained 6:0 whole theorems (p = 0.03); on fresh sub-steps weights ahead of retrieval 59:40 (p = 0.07) | |
| 8 | Transfer (E4): trained prover on 300 held-out whole theorems, no ladder | 27 / 29 / 30 (trained / untrained / retrieval) | no transfer to direct theorem proving |
| 9 | Diversity, first look | union of 3 arms after 1 round 1,159 steps vs 1,109 for one arm over 3 rounds; only-one 91:41 | a population may beat one long run (unconfirmed) |

## 4. Controls against Opus (28–29 Dec): VALID

| # | question | numbers | bar |
|---|---|---|---|
| 10 | E2: Opus alone, 2 more rounds | Random 160 targets: Opus solves 18 (strict 16), about 11%. On the 18 system-solved targets of those sets: Opus solves 2. On 22 of the 24 system theorems: Opus solves 5. | A4 |
| 11 | E6: Opus on hard ladder steps (steps the untrained prover missed at cycle 0) | Opus proves 216/430 (about half; det1 73/144, det2 28/92, der1 65/103, con1 50/91). The trained prover proves only 2–3 per set that Opus misses. | |
| 12 | E7: Opus finishes ladders with 1–2 steps left | After round 3, with finishing, every arm reaches 45–46 theorems (pipeline counts) | |
| 13 | **E8: the 24 system theorems against strong Opus controls** | **Opus alone with up to 8 rounds: 12/24, so 12 are beyond bar A8** (11 of 12 in det1, plus der1 coe_sqrtNegDInE). Opus proving every step of the same ladder: 21/24. Either: 23/24. **1 theorem beyond both** (der1 coe_sqrtNegDInE, proved by the untrained and retrieval arms). Of the 12 beyond A8, 2 were proved only by the trained arm (det1 exists_isPathDatum_integral_eq, IsTameFor.exists_inv_rankTwist_inv). All 28 Opus-control successes are audited genuine. | **A8: 12/24 beyond. B: 1/24 beyond** (plus 2 where Opus's own ladder fails but its retries succeed) |

## 5. Opus-stuck steps (29 Dec): VALID, with corrections

**Setup.**
- 238 steps that Opus failed with 2 attempts (bar A2); 224 of them had never been proved by any prover.
- Every protocol got 128 fresh tries per step: untrained prover, trained provers after rounds 1–3, seed replicas, area specialists, in-context examples, per-file training, Goedel-Prover-V2-8B, and populations.

| # | question | numbers | reading |
|---|---|---|---|
| 14 | Can practice crack never-solved stuck steps, with no new help from Opus? | Expected steps cracked at 128 tries: untrained 3, trained (3 rounds) 2, replicas 1–2, in-context 1, per-file training 0, Goedel 0. Paired 4:2 (p = 0.69). | too small to separate; without new guidance, practice does not lift the prover past its limit on brand-new hard steps |
| 15 | Lineage: the same stuck steps for untrained / round-1 / round-2 / round-3 provers | galOfPlaceInt step2 0/24/117/119; rowColExchange step1 2/18/108/124 (round 1 solves them occasionally before they are in its training data, then reliably); finiteImage step2 55/124/121/125; jet step8 18/97/113/106; never-solved steps ≤ 6/128 for any version | **this is how practice works:** occasional success, then training, then near-certain |
| 16 | **Step controls:** Opus with 4 more attempts on the 12 stuck steps a prover cracked | Opus gets 10 (≈ 2.9 more rounds, 25k output tokens, $0.72 each). **2 are beyond bar A6:** der1 jet_columnDetProd_subst_step8, exists_rescale_theta_eq_pow_mul_aeval_step6. Both were proved by the untrained and the trained provers. No sub-ladder existed, so bar B does not apply. | **A6: 2/12 beyond** |
| 17 | Two whole theorems assembled from cracked stuck steps | Opus fails both directly (8 and 4 rounds), proves the stuck step within 6 attempts, and proves all 12 other ladder steps first try; its own assemblies compile | beyond A8 for the first theorem, A4 for the second; not beyond B |

## 6. Context offloading (29–30 Dec): VALID

**Setup.** One real Opus conversation proves a file's steps in order, with identical steps for every arm.
- **Retry:** up to 4 attempts in context.
- **Offload:** one attempt; a failure is cut and the step goes to the prover.
- **Offload + proof:** as offload, and the prover's proof is shown.
- **Side + lesson:** retries happen in a side branch, and only the proof plus a 4-line note returns.

| # | setup | numbers | reading |
|---|---|---|---|
| 18 | 5 files × 25–29 steps | proved: retry 103, offload 97, offload + proof 101; cost $17.6 / $10.4 / $7.8; final context 134k / 55k / 52k; first try retry vs offload 15:2 (p = 0.002), vs offload + proof 9:3 | offload + proof gives equal results at about half the cost and context |
| 19 | 3 files × ~90 steps, pooled with #18 (406 paired steps) | first try retry vs offload 37:8 (p < 0.0001), vs offload + proof 33:9; the retry advantage grows over the session (7:3, 13:2, 17:3); retry hit automatic compaction at 365k and still won 7:1 afterwards | at ≤ 365k tokens, retries in context help later steps: Opus learns from Lean's errors |
| 20 | Side + lesson arm, 3 files × ~90 steps (276 paired) | side vs retry 17:9 (p = 0.17); side vs offload 28:4 (p = 2e-5); Opus-proved 226 vs 212; mean main context 108k vs 164k; cost $53 vs $39 | the lesson can be returned in 4 lines with no loss, and the main context is a third smaller; not cheaper |

## 7. Adaptive practice protocol (29–30 Dec): VALID, first run

**Setup.**
- 40 never-solved steps at bar A2.
- Each round Opus rewrites practice lemmas from a progress report; 32 tries per lemma.
- Arms:
  - A: adaptive + training on own proofs;
  - C: adaptive, untrained prover;
  - B: frozen round-1 lemmas + training;
  - E: the same tries spent on the target directly.
- 4 coaching rounds plus 1 practice-only round.

| # | measurement | numbers | reading |
|---|---|---|---|
| 21 | Pilot (3 targets, 2 rounds) | found a bug: unproved lemmas were allowed in prompts, so "solves" were fake. Fixed and rerun: 0 solved | |
| 22 | Targets solved | C 7, A 3, B 2, E 0. All 12 pass the strict audit. | Opus's re-planning makes progress (adaptive > frozen > direct) |
| 23 | **Against Opus** | **3 of 7 are beyond bar A6** (t2, t21, t38: Opus fails 6 direct attempts). 4 fall to Opus with 4 more attempts. All 7 pass bar B (Opus proves the plan's lemmas itself). | **A6: 3/7 beyond. B: 0/7** |
| 24 | Training effect (A vs C, same lemmas) | new lemmas: A slightly more passes (round 4, 56:38, p = 0.08); old hard lemmas in round 5: C 7:0 (p = 0.02); targets: only C 4, only A 0 (p = 0.125); adapter training loss 0.010 | training on own proofs alone narrowed the prover on hard items (single run) |
| 25 | Does the coach drive blocking lemmas down? | mean blocking lemmas per open target 1.59 → 1.79 over 4 rounds | no: it rewrites plans instead of splitting the blocker |

## 7b. Adaptive protocol v2 (30 Dec, pre-registered `PREREG_ADAPT2.md`): the test set was again too weak

**Setup.**
- 48 whole theorems that Opus failed in 4 attempts and the fixed-plan pipeline never solved (12 per set).
- One plan tree per theorem. Each round the coach proves or splits up to 3 blocking pieces after reading the provers' exploration.
- Arms: P = protocol + `bpc3`; S = protocol + a per-theorem specialist reset from `bpc3` every round; F = fixed plan with matched attempts; O = Opus alone with 4 more attempts.
- 4 rounds.

| # | measurement | numbers | reading |
|---|---|---|---|
| 26 | **Opus alone, 4 more attempts (bar A8)** | **10 of 48 solved** ($59.60, 1.94M output tokens; solves at attempts 6, 7, 8). The other 38 = `definitive38.json`. | "Survived 4" is not Opus-proof: a fifth fall to 4 more attempts. This matches E2 (18/160) and E8 (12/24). |
| 27 | Protocol solves (final, 4 rounds) | by round 1/2/3/4: P 3/3/3/4, S 3/3/3/5, F 1/1/1/1. Round 4 added t28 (P and S) and t35 (S only; O also solves t35). P∪S vs O: only protocol 1 (t28), only O 6, both 4 (p = 0.125). | On the 38 Opus-proof theorems: 1 solve (t28) after 4 rounds; see #31 |
| 28 | Cost | coach $78.19, 2.58M output and 13.8M context tokens for 5 solves (4 rounds) vs O $59.60, 1.94M output and 13.6M context tokens for 10 | Not cheaper per solve on this mixed set |
| 29 | Exploration control (25 items Opus proved after reading the prover's attempts) | Opus proves 23 of 25 again without the exploration | Reading the exploration rarely mattered at the item level |
| 30 | Diagnosis on the 38 (after the round-4 coach) | 466 plan nodes, 71 proved by a prover; coach: 220 splits, 32 own proofs, 53 failures; 3 theorems never got a valid split; trees reach depth 4 | Plan steps were fixed (no re-route); a dependency-regex bug lost t5's round-1 split |
| — | Audit / bar B on the 3 solves | strict audit 7/7 arm-solves pass; bar B: Opus re-proves all pieces of t3 and t34 (pass). t27: Opus re-proved all 10 pieces, but the check itself had a bug (it compiled against the elided prefix and let Opus use pieces outside the winning tree; fixed 30 Dec 19:30), so t27 is undetermined. The bug could only produce false failures. | Not beyond B (t3, t34) |


**Lesson (the user, 30 Dec 18:00).** Test ONLY on theorems already shown beyond Opus at the strongest bar measured (now: 8 attempts). Run the Opus filter first and the protocol second, never in parallel. v3 (`PREREG_ADAPT3.md`) runs on the 38 only.

**Caveat on every bar-A result for det1 (found by the v3 review).** The coach and provers saw a library-wide lemma list (`T.libtext`, det1 only). Opus-alone attempts (baseline, E2, E8, v2 O) saw only same-region search. So for det1, "Opus alone fails" was measured with less lemma information than the protocol had. This affects E8 (#13: 11 of its 12 beyond-A8 theorems are det1) and the 10 det1 theorems in the 38. v3's matched-dollar control gives Opus alone both lists.

## 7c. Adaptive protocol v3 (30 Dec, pre-registered `PREREG_ADAPT3.md`): ONLY the 38 theorems Opus failed in 8 attempts. DONE (rounds 5–8, ended 30 Dec 23:51)

| # | measurement | numbers | reading |
|---|---|---|---|
| 31 | **t28 `star_sqrtNegDInE` (der1)**: the protocol's proof, assembled from v2's pieces at round 4 | strict audit passes. Pieces: 2 pre-existing, 3 prover-found in v2, 2 Opus's own proofs, 3 Opus assemblies. Protocol Opus usage 265k tokens (49k output, ~$1.38, incl. ladder estimates). **Opus alone at equal tokens: fails** (4 more attempts with both lemma lists; 12 in all; 540k tokens, 52k output, $1.86). **Bar B: passes**: given the protocol's plan, Opus proves each of the 5 prover-found pieces itself in 1 attempt ($0.74), and the tree compiles. | **Beyond Opus by the single definition (equal tokens): yes. Beyond bar B: no.** The capability came from the adaptive decomposition (Opus coaching on a plan). The small prover's 5 pieces saved Opus tokens but were not needed. **Corrected by #35 (31 Dec): Opus coaching itself with no prover also solves t28 (3 of 3 repeats, 437k–847k tokens), so the protocol's edge on t28 is Opus-token efficiency (265k), not capability; 'beyond Opus' here holds only against plain retries at equal tokens.** |
| 32 | **t11 `Exchange.modTransposedLift_eq_sum` (det1)**: new protocol solve at round 7 (rounds 5–6: no new solve) | strict audit passes (U, P, S identical). Pieces: 3 pre-existing, 2 Opus's own proofs, 2 Opus assemblies, **0 prover-found**: the solve came from the coach's round-7 moves. Protocol Opus usage 1.16M tokens (143k output, ~$4.88). **Opus alone at equal tokens: solves it on the first further attempt** (attempt 9 overall; 449k tokens in all, ~$1.03 before it). Bar B passes (Opus re-proves the 3 pre-existing pieces). | **Not beyond Opus.** Caveat: t11 is det1, and this attempt was the first Opus-alone attempt shown the det1 lemma list (`T.libtext`) that the coach always had. So the earlier 8 failures may partly reflect the missing list, which weakens "definitive" for the 10 det1 theorems (see the det1 caveat above). The protocol also spent ~2.6× the tokens Opus alone needed. |
| 33 | **v3 final (rounds 5–8 on the 38; 1–4 were v2)** | Protocol solves by round 1–8: 0/0/0/1/1/1/2/2 (t28 at round 4, t11 at round 7; rounds 5, 6 and 8 added nothing). **Beyond Opus by the single definition (audited, Opus alone fails at equal tokens): 1 of 38 (t28)**; the same under equal output tokens and equal dollars. Bar B passes on both solves (t28 5/5, t11 3/3). Coach: $147.10 over 8 rounds ($81.30 in v3), 4.63M output and 26.6M context tokens; v3 coach moves per round (5/6/7/8): splits 41/41/52/46, re-routes 5/5/7/6, Opus's own proofs 9/13/10/9, failures 28/23/13/21, skips 16/17/16/17. Provers: 295–311 open items per round, 18–34 proved per round per arm; specialist vs general prover on the same items (v3, first time proved): only specialist 11, only general 5, both 84 (p = 0.21). Small-prover tokens generated: 29.4M in v3 (measured, 381 per attempt), ~20.8M in v2 (estimated). Strict audit 6/6. Infrastructure failures 0. Opus alone attempts 5–8 on the 38: $42.36, 1.26M output tokens. | **The adaptive protocol extends Opus on 1 of 38 definitive failures, and in that one the capability came from the plan built in the loop, not from pieces Opus could not prove.** Practice-specific value (specialist over general) not significant. Open question raised by the user (31 Dec 00:00): the plan itself was built by reacting to the prover's failures, so bar B does not show the prover was unnecessary for *finding* the plan; being checked (`runs/bp/breakdown_check/`). |
| 34 | **Where the protocol's breakdowns came from** (read-only check, 31 Dec 00:00; `runs/bp/breakdown_check/REPORT.md`) | The coach only works on pieces the prover failed: 0 of 1,033 coach items in v2/v3 had a prover proof at the time; 136 (v2) and 207 (v3) pieces became leaves because the prover proved them. t28: 3 of its 7 coach-added lemmas stopped as leaves because the prover proved them; each of the 4 deeper moves followed a prover failure (0/160 on the original step, then 0/64 on each later piece). But no split in any winning tree visibly uses the prover's failed attempts or error text; 21 of 126 first splits across v2 repeat, word for word, lemmas Opus wrote in the clean rounds without prover input; Opus alone solved t35 with the same helper lemmas. t3, t34: the coach proved the open step itself; t27: the prover proved it directly; t11: no prover piece. Earlier adaptive-vs-fixed comparisons (#22, #27) gave the adaptive arm more Opus calls; the exploration control (#29) kept the prover-set tree. | **Bar B does not show the prover was unnecessary for finding the plan:** the prover decides where the tree stops. Whether that matters for capability is untested; the Opus self-coach control (Track C, `PREREG_SELFCOACH.md`) tests it on t28. |
| 35 | **Opus self-coach control on t28** (pre-registered `PREREG_SELFCOACH.md`; `runs/bp/hunt/C/RESULTS.md`): the same loop, coach prompt and moves as the protocol, but Opus's own attempts (2 per open piece per round) replace the prover everywhere, including pieces the prover had proved before v2 | **Self-coach solves t28 in 3 of 3 repeats** (rounds 1, 2, 2), strict audit passes on all three: 437k tokens (41k output, $1.25), 809k (74k, $2.24), 847k (85k, $2.55), vs the protocol's 265k (49k, $1.38) and Opus alone's failed 540k (retries). Every repeat's first split = the protocol's round-1 split; winning trees are depth 1 (ladder + one split) vs the protocol's 10-piece depth-3 tree. Step 0: Opus proves directly all 7 pieces the prover failed and the coach then split (t28 at attempts 6, 2, 1; t35 at 1, 1, 1, 3; $5.19). Replay: given only the protocol's final 10 lemma statements, a fresh Opus proves t28 at attempt 1 (81.5k tokens, $0.43). Extra (Lean only, not pre-registered): Opus's direct step-2 proof + its round-0 proofs of steps 1, 3 + the initial ladder's assembly also pass the audit (410k tokens, one success at attempt 6). Track C spend $11.65. | **Pre-registered outcome A: on t28 the prover was needed neither for its pieces nor for finding the breakdown.** Its failures sent the tree deeper than Opus needed. The protocol's advantage on t28 is Opus tokens (265k vs ≥ 437k for Opus coaching itself), one theorem, 3 repeats. |

## 9. Hunt for problems beyond Opus (alone AND with the breakdown) that practice solves (31 Dec night; HANDOFF §0) — DONE (07:00)

**Criteria (fixed before the hunt, HANDOFF §0.1):** (1) Opus alone fails ≥ 8 attempts with Lean feedback and the same context, at ≥ the protocol's Opus tokens; (2) so Opus with the breakdown fails the piece; (3) the untrained prover fails with ≥ as many fresh samples while the trained prover succeeds on a fresh run; (4) strict audit. Candidates found by screening get fresh confirmations.

| # | measurement | numbers | reading |
|---|---|---|---|
| 36 | **First confirmed step-level example** (Track A): con1 `heckeAction_mul_norm_mul_eq_zero_step2_step1`, sub-step 1 of ladder step 2 of t40 (one of the 38). Statement: an operator `T` in the integral endomorphisms that kills every eigensystem's forms is 0 | **Opus alone, same context: fails 8/8 (screen, $4.02, 687k context + 141k output tokens) and 8/8 again in a fresh conversation ($3.81, 559k + 137k): 0/16.** The protocol's Opus spend on this piece is a share of one sub-ladder call (~28k tokens). **Untrained prover, same prompt: 0/512** (451 distinct candidates, all checked). **Trained prover `bpc3`: 24/128 fresh** (it first proved it in clean round 3 at 2/16, never trained on this step). Strict check (real file prefix + stated dependency, `#print axioms`): passes, standard axioms only. Every passing proof is `apply Subtype.ext; apply?`; library search then finds `formEnd_ext hT`, a development lemma shown in neither prompt; the explicit `apply Subtype.ext; exact formEnd_ext hT` also passes. bpc3's training data (its own verified proofs) has 140 `apply?` and 484 `exact?` uses, none with `Subtype.ext`. Opus guessed non-existent lemma names and tried `exact?` twice without the `Subtype.ext` reduction. | **Meets criteria 1–4 at the step level.** What practice added is a learned search idiom (reduce to the underlying value, then library search), not new mathematics; the untrained prover never finds it in 512 tries. Not yet a whole theorem: step 2's other sub-steps (2, 4, 6, 7) are unproved by anyone (being screened). **Caveat: the item is at the edge of Opus's reach.** In its 16th attempt Opus enumerated the environment with a metaprogram, found `formEnd_ext`, and tried `apply Subtype.ext; apply formEnd_ext` inside a larger block that failed on an unrelated type mismatch. **A third Opus conversation with the whole sub-ladder and its assembly shown in the context also fails 8/8 ($4.89): Opus 0/24 in all ($12.72).** Lineage on fresh 128 each, same prompt: untrained 0/512, `bpc2` (2 rounds of practice) 3/128, `bpc3` (3 rounds) 24/128, `bpc3s1` (same data as bpc3, another seed) 1/128: practice switches the capability on, but its rate depends strongly on the training run. |
| 37 | **Track B: outside benchmarks** (miniF2F 485, ProverBench 307, PutnamBench 330, FormalMATH-Lite 416 = 1,538 statements that compile unchanged; `runs/bp/hunt/B/RESULTS.md`) | Untrained prover (32 samples): 692 solved; Putnam 4/330. Large-sample run on the 330 hardest (256 untrained + 256 trained each, ~170k samples): 3 solves. Trained prover `ei1` (the untrained model after one round of training on its own 1,691 verified proofs) solves 13 problems the untrained one never does (clearest `mathd_numbertheory_296`: 28/32 vs 0/64). **Opus alone, 8 attempts: 225 problems, 200 solved (150 at attempt 1)**, incl. all 10 finished Putnam 2025–26 problems (after Opus's training data) and all 35 older Putnam problems; 195 eligible proofs pass the strict audit. **All 25 Opus failures are mis-formalized statements** (counterexample or parse error from the coach). **All 22 trained-only or near-miss candidates fell to Opus at attempt 1 or 2.** 4 hard Putnam problems (2026 D3, 1979 B5, 1995 A6, 2011 A6) are undetermined: first every Opus call was killed by an infrastructure fault (below); in the re-run without it, every attempt hit Opus's 128,000-token output limit after ~18 min while still thinking, with no answer (5 attempts, $12.85–21.92). The small prover also fails all four. Not Opus failures at the 8-attempt bar (finishing it would cost ~$35 per problem). | **No outside problem met criterion 1.** On standard benchmarks Opus is far stronger than the 7B prover; practice adds solves for the prover, but only on problems Opus also solves. |
| 38 | **Did practice cause the winning search strategy on #36?** (31 Dec 08:00; `runs/bp/hunt/strategy/item36_samples.json`) | Fresh 256 samples per prover version on #36's exact prompt, classified by strategy (no Lean): proofs that reduce by extensionality AND then call library search (`apply?`/`exact?`): **untrained 0/256, 2 rounds of practice 7/256 (3%), 3 rounds 51/256 (20%), 3 rounds with another seed 13/256 (5%)**; extensionality alone 13 → 45 → 108 (other seed 64). Pass rates track this exactly (0/512, 3/128, 24/128, 1/128): nearly every use of the strategy passes. Population level (clean rounds): share of verified proofs using library search, untrained 16–27% vs trained 23–31% per round; in the training data 15.7% → 19.0% → 20.0% over rounds 1–3. The item itself exists because Opus re-planned the prover's stuck step 2 into a sub-ladder (teach2) after the prover failed it. | **Yes, at the lemma level practice is why the prover reached the right strategy:** training shifted its sampling mode toward 'reduce, then search the library' (0% → 20%), and success follows the strategy's frequency. The shift is seed-sensitive (5% vs 20%). The breakdown that produced the lemma came from Opus re-planning where the prover was stuck; but it did not complete t40, and on t28 Opus found the breakdown without the prover (#35). |

**Check on #38 (31 Dec 12:00, Lean only).** "Pass rates track the strategy exactly" did not hold for the other seed as first stated: 13/256 strategy samples, but only 1/128 passes. The strategy class mixed two forms:
- `apply Subtype.ext; apply?` **passes**, and so does the explicit `apply Subtype.ext; exact formEnd_ext hT`;
- the doubled `apply Subtype.ext; apply Subtype.ext; apply?` **fails** ("could not unify the conclusion of `@Subtype.ext`").

Counting only the passing form:

| version | passing form in 256 | predicted passes in 128 | observed |
|---|---|---|---|
| 2 rounds | 6 | ~3 | 3 |
| 3 rounds | 48 | ~24 | 24 |
| 3 rounds, other seed | 8 | ~4 | 1 (p ≈ 0.09 under the predicted rate: sampling noise) |

#38's reading stands. Practice raised the frequency of the winning form (0 → 6 → 48 of 256; other seed 8), and that frequency predicts the pass rate. The seed sensitivity is 48 vs 8 of 256, not 24 vs 1 of 128.

**Track A funnel, final** (`runs/bp/hunt/A/RESULTS.md`): 2,133 candidates mined from our own runs, 2,092 screened, cheapest filter first. (1a) 186 clean-round steps proved by the trained arm and never by the untrained arm: 38 excluded (already Opus-proved); the untrained prover at 256 fresh killed 106 of 148 (78 within 64 samples: the 'trained-only' label was mostly sampling noise); 42 survivors to Opus: 41 proved, 1 failed (#36). (1b) 207 v2/v3 prover-proved pieces: 13 survive the untrained prover; Opus proves all 13. (W1) 69 retrieval-only steps: 7 proved by the trained prover with the plain prompt, 6 to Opus, all proved at attempt 1. (W2) 225 steps Opus failed at 2 attempts that no prover ever proved: trained prover 64 + 128 fresh each: 1 crack, which fresh runs show is noise and Opus proves at attempt 4. (W3) 1,446 never-proved steps Opus was never given: trained prover 64 fresh: 32 cracks; 23 survive the untrained prover; Opus proves all 23 (19 at attempt 1, one at attempt 8). t40 (to assemble #36's theorem): 5 pieces, 0 proved by any prover; Opus fails sub-step 7 too, so t40 cannot be assembled. **Totals: 85 items reached Opus; 84 fell (69 at the first attempt); 1 survived (#36).** Track A Opus spend $34.88 (85 screens $24.55, 5.18M context + 0.70M output tokens). No Opus failure rests on a killed or empty attempt.

**What §9 shows.** Practice can switch on a capability the untrained prover lacks, on a lemma Opus fails even with the plan in view (#36), but the instance is single, step-level, a search idiom, with a thin margin over Opus and a strong dependence on the training seed. Steps the trained prover proves and the untrained one does not are rare once the untrained prover gets 256 samples, and nearly all are easy for Opus. On outside benchmarks Opus solves every correctly stated problem it finished (#37). On t28 the prover was not needed even for the breakdown (#35). Limits: the widening screens used 64 trained samples per item (items below ~1/64 mostly missed), only the 3-round trained prover (no specialists), one 8-attempt Opus conversation per screen.

Track B: see #37.

**Accounting fault found by Track B (31 Dec 04:30):** `claude -p` loaded the user's MCP servers; Opus sometimes asked for a browser tool, was denied (no tool ever ran, so no result is contaminated), and the follow-up request could hang to the 900 s kill. Killed calls are billed but missing from the ledger: Track B's true spend is ≈ $152–186 vs $114.81 ledgered. Fixed in `bpwake.opus` (`--strict-mcp-config`, 04:40); a per-tag audit against Claude Code's session logs is in `runs/bp/hunt/unledgered.json`. Only Track B had unledgered spend tonight: $37.65 measured + ≤ $35.74 killed mid-flight; both were added to the ledger as correction lines (05:00), so the cap check now uses the conservative true spend. A whole-period check (27–31 Dec, all `claude -p` session logs vs the ledger) finds no other excess: logs total $1,280 vs ledger $1,392 (some calls' logs are missing), and only 31 Dec shows logs above the ledger, by $34, which is Track B's finding.

## 10. Factorized-search study, stage 1 (31 Dec afternoon; pre-registered `PREREG_R38.md`)

| # | Test | Result | Reading |
|---|---|---|---|
| 39 | **Retries at the loop's token budget on the 38** (Opus alone, fresh 4-attempt sessions with both lemma lists, attempts 5–8 not counted; budget per theorem = the old loop's whole spend on it; `runs/bp/adapt3/main/rmatch.jsonl`) | **Final (31 Dec): 4/38 solved**, all pass the strict audit: t11 (attempt 1, 23k tokens, $0.15), t28 (attempt 12, 168k of its 265k budget, $1.56), t31 (attempt 32, 439k of 591k, $4.07; the old loop never solved t31), t47 (attempt 20, 690k, $7.99; the old loop never solved t47). The old loop solved 2 (t11, t28). 1,273 attempts, $241.08, mean $0.189 per attempt; per-attempt success after 8 earlier failures ≈ 4/1,265 = 0.3%. | Retries at equal spend match or beat the old loop (4 vs 2; McNemar on t31, t47 vs none: 2:0, not significant). This is the R baseline the new loop must beat; the bar is per theorem, at equal spend. |
| 40 | **Screen for a larger very-hard set** (`vh_screen.py`; `runs/bp/vh/screen.jsonl`, audit `runs/bp/vh/audit.jsonl`). 103 candidates chosen on Opus-alone outcomes only: 94 = Opus's random sample that failed attempts 1–4 and were not in v2's 48; 9 = the other det1 theorems of the 24-theorem control (E8) that survived 8 attempts without the library-wide list. One fresh session of 4 attempts with both lemma lists | **18 of 103 solved** (all 18 pass the strict audit), **85 survive**. Random sample: 13/94. By area: det1 11/35, der1 5/18, con1 2/23, det2 0/27. Success attempt: 5, 3, 5, 5 at attempts 1–4. **E8's 11 det1 theorems: 7 fell once Opus had the library-wide list.** 18 of the 85 failures gave no proof block (Opus asking for definitions it cannot see). Cost $129.66, 12.16M tokens | (1) **Very-hard set frozen**: `runs/bp/vh/veryhard.json` = the 38 ∪ 85 survivors = 123 theorems (det1 34, det2 37, der1 21, con1 31; items md5 21fb1308…; the 4 survivors from E8's extra det1 are tagged `M2_E8det1` and are left out of any analysis on the random sample). (2) **E8's "12 of 24 beyond 8 retries" does not survive the information gap**: most of E8's det1 survivors were beyond Opus only because Opus lacked the library list. Any earlier "beyond Opus" claim made without the library list needs re-checking with it. |
| 41 | **Stage 2a: the improved factorized loop on the 38** (pre-registered `PREREG_FPS_A.md`; `fps.py loop A`, B = 500k Opus tokens per theorem, up to 10 rounds, 3 plans, coach prove/split/re-route, executor mixture base : practised : practised-other-seed = 2 : 2 : 1, 64 samples per open piece, no training during the run; `runs/bp/fps/A/loop/`, report `fps.py report A`, comparison `scripts/analysis/fps_vs_retry.py`; ran 31 Dec 18:00 – 1 Jan 00:19 EST) | **2/38 solved**, both pass the strict audit and an independent kernel re-check (`leanchecker` on the compiled file; `loop/kernel_recheck.log`): **t28** at 131.6k tokens ($1.36, round 2, assembled from 5 prover-proved pieces) and **t25** at 525k tokens ($5.96, final assembly from 17 prover pieces, 6 assembled pieces and 2 Opus pieces; the in-flight call took it past B). **Within B = 500k: 1 (t28).** Retries (#39) at 500k: 3 (t11, t28, t31) → discordant loop-only : retries-only = 0 : 2, exact p = 0.50. At 600k: 2 vs 3, 1 : 2, p = 1.0. Per theorem at the loop's own spend: loop-only {t25, t28} vs retries-only {t11, t31}, 2 : 2, p = 1.0. The old loop solved t11 and t28. Unsolved: 31 stopped at the budget, 5 on a piece nobody proved (t1, t5, t23, t39, t46), 0 without a valid plan. Spend $172.35, 18.63M tokens (cap $175). Executor: 249,248 samples, 213,482 Lean-checked, 110.3M generated tokens; pass rate per piece attempt base 2.1% (2,119/99,808), practised 2.5% (2,500/99,776), other seed 2.2% (1,083/49,664); 334 practice phases, mean 1,384 s | **Pre-registered decision: ≤ 2 solves → the improvement does not help on very hard items.** Stage 2b is not triggered. On these 38 the improved search is no better than Opus retrying alone at equal tokens (1 vs 3 within B; not significant either way). Both loop solves were assembled from prover-proved pieces, which is the mechanism the paper studies, but two solves cannot separate it from retries. **Self-coaching** (pre-registered secondary: the same loop with Opus proving its own pieces, same B; `runs/bp/fps/A/self/`, tag `fps_A_self`, $11.62): t28 solved at 407.8k tokens ($3.11, strict audit passes) vs the loop's 131.6k; t25 not solved by 678k tokens ($9.17) vs the loop's solve at 525k. On both of the loop's solves the small prover helped at equal tokens (3.1× fewer tokens on t28; t25 only with the prover), but n = 2. |

## 11. Paper experiments (docs/paper/main.tex §5, run book Appendix A; from 31 Dec evening)

| # | Test | Result | Reading |
|---|---|---|---|
| 42 | **S0: rarity screen on FATE** (frontier model alone; `scripts/analysis/fate_s0.py`; items `runs/bp/fate/items.json`, md5 76726fa2…; output `runs/bp/fate/S0.jsonl`, md5 66294220…, audit `S0_audit.jsonl`). 185 valid problems: FATE-H 96, FATE-X 89, after excluding 6 statements that do not elaborate (X-9, X-38, H-51, H-89, H-93, H-98) and 9 FATE-X problems reported false (X-13, 23, 45, 60, 70, 74, 77, 82, 86); X-41's two definitions made `noncomputable` (meaning unchanged). One fresh 4-attempt Opus session per problem with Lean feedback, fixed random order (seed 0). Strata: easy = solved at attempt 1–2, medium = 3–4, hard = unsolved. Tag `fate_S0` | **All 185 screened. FATE-H: easy 68, medium 21, hard 7. FATE-X: easy 35, medium 8, hard 46.** Solves by attempt 1–4: 50, 53, 18, 11. **All 132 solves pass the strict audit and the independent kernel re-check** (`leanchecker` on the compiled module). Mean cost per problem: easy $0.65 (H) / $1.06 (X), medium $1.67 / $2.39, hard $0.71 / $0.71. Hard sessions are cheap because Opus often stops: 15 of the 53 hard problems had at least one attempt with no proof block, 3 had none at all. **Spend $185.78** (10.72M tokens in the final records; the rest re-ran sessions the cap had cut off). **Cap history:** paper $90 → $170 (user, 31 Dec ~20:10 EST, "finish all": sessions cost ~$0.9–1.0, not the planned ~$0.5) → $185 (discussion session for the away user, 31 Dec ~21:55: complete denominators matter more than $15) → $192 (discussion session, 1 Jan ~00:20: 4 problems were left at $185; stated as the last raise). The run stopped at each cap with ~12 sessions in flight; those were recorded as capped and re-run from scratch | **FATE supplies 53 hard problems (7 FATE-H, 46 FATE-X), enough for E2's 25.** FATE-X is where proofs are rare for Opus alone: 52% hard vs 7% for FATE-H. The easy and medium problems (103 + 29) are E3's crossover pool. Nothing here is "beyond Opus" in general: hard means unsolved by one 4-attempt session. |
| 43 | **E0: which training moves the prover onto open lemmas?** (GPU only; `scripts/analysis/e0.py`, `runs/bp/rt/E0/`, launcher `launch.sh`; report `e0.py report`; union scan `e1.py e0scan`). The loop's final boards (#41) on the 34 evaluation theorems: 607 open lemmas, 53 held-out verified lemmas; 4 boards set aside for the learning-rate sweep. One LoRA adapter (r = 16) per theorem from public weights, same GPU-hour cap. Arms: A = self-distillation (recipe A: marginal weighting + context augmentation), A0 = A without augmentation, As = A from a start prover trained on the other half of the theorems, B = negative-aware fine-tuning, C = GRPO, D = PKPO (RL arms: two folds per theorem, each lemma attacked by the fold run that did not train on it; learning rates chosen on the set-aside boards: C 1e-4, D 3e-5), E = A + frontier proofs, Aw = A with its update halved (weight average with base). 256 samples per lemma; coverage = unbiased pass@128 | **No objective beats A after correction.** Open lemmas reached (of 607): base 7 (606 so far: base's last lemma, t46 step1, is still checking), A 5, A0 6, As 5, B 4, **C 11**, D 9, E 5, Aw 5. Coverage@128: base 0.008, A 0.005, A0 0.007, As 0.006, B 0.005, C 0.012, D 0.012, E 0.006, Aw 0.005. Pre-registered family vs A (Wilcoxon on per-lemma coverage, Holm over B–E): C p = 0.016 (Holm 0.065), only-C : only-A 7 : 1; D p = 0.055 (Holm 0.16), 5 : 1; B p = 0.66; E p = 0.95. Ablations vs A (not in the family): A0 p = 0.45, As p = 0.89, Aw p = 0.92. **Held-out verified lemmas: training roughly doubles the per-try rate**: base 0.294, A 0.603 (41 up : 7 down vs base, sign p = 6e-7), A0 0.596 (42:6), As 0.619 (43:6), B 0.601 (44:6), C 0.386 (37:10), D 0.301 (29:15, p = 0.049), E 0.590 (43:5), Aw 0.493 (44:5); pass@256 base 0.849 → 0.89–0.94. **Union:** 20 open lemmas reached by some trained arm vs 7 by base (trained-only 14, base-only 1). **In-loop yield** (distinct open lemmas, attack \| RL rollouts \| union): C 11 \| 1 \| 11, D 9 \| 2 \| 10, so GRPO's rollouts add 0 lemmas beyond its attack and PKPO's add 1 (the interim paper caption said 1 and 2). Training GPU-h: A 0.69, A0 0.64, B 1.06, E 0.71, As 1.19 (incl. start provers), C 47.7, D 41.7 (mean 7.1 and 7.7 RL steps per run). **Boards:** 15 of the 38 gained verified lemmas from trained arms (incl. the sweep rows and rollouts), but no plan was completed; t25 and t28 resolve only because the loop had solved them | **Decision (pre-registered rule): self-distillation stays the weight edge**; GRPO reached the most open lemmas but did not pass Holm. Training clearly raises the prover's rate on lemmas like those it trained on, but moves few open lemmas (20 of 607 by any arm). **Infrastructure, none changing a verdict rule:** (1) RL run C_t41_f0 hung (CUDA OOM warning, no progress >1 h); killed, re-run from scratch on a free GPU under the same 0.5 GPU-h cap. (2) Checker: a batch that hits a memory or time limit is now re-checked one candidate at a time, all in parallel; 175 single candidates (14 lemmas) that were still killed were re-checked on a quiet host, where 6 failed with Lean errors and 169 again exceeded the 1180 s limit, so none passed. (3) 183 rows written before 1 Jan 00:00 EST whose check time passed 1180 s were re-run with fresh samples (the old checker could score a single-candidate timeout as a failure without logging it); the report keeps the last row. (4) A0's and base's last lemma (t46 step1) were stuck >2.5 h under the old checker; stopped and re-attacked with fresh samples. (5) Extra Lean hosts (wsp5–8, leanx, leany) added mid-run; a stale tunnel and an RL server that failed to start were fixed before any row was written. **Update:** base's last lemma finished 0/256, so base is final at 7 of 607 and no number above changes. |
| 44 | **E1: does the frontier model finish with what the prover verified?** (`scripts/analysis/e1.py`, `runs/bp/rt/E1/res.jsonl`, report `e1.py report`, tag `rt_E1`, cap $80). The 36 theorems of the 38 the loop did not solve, paired; at most 2 Opus calls per condition, the second with Lean's feedback. (i) look-again on the loop's final board (verified lemmas shown with proofs, open ones with 2 failed attempts; moves: PROOF, ROUTE of ≤ 4 new lemmas sent to the base prover with 64 samples each, or proofs of open lemmas); (ii) the same on the board after E0 (+ every open lemma a trained E0 arm verified, incl. sweep rows and RL rollouts; t23, t40, t46 ran after their last E0 lemmas finished); (iii) Opus alone, same number of calls | **(iii) 0/36 ($11.78). (i) 1/36: t31, path (b), $0.38 (Opus proved it from 7 prover-verified lemmas at the first call). (ii) 1/36: t31 again, path (b), $0.34, from 6 verified lemmas.** McNemar (ii) vs (i) 0 : 0, p = 1; (i) vs (iii) 1 : 0, p = 1. All solves pass the strict audit and the kernel re-check (`kernel_recheck.jsonl`). In (ii), Opus proved 5 open lemmas itself and wrote 53 compiling routes; the base prover proved 28 of their 134 new lemmas, but no route was completed. Boards in (ii) showed 18.7 verified lemmas on average vs 18.2 in (i). Spend: (i) $25.91, (ii) $24.58, (iii) $11.78; tag total $67.52 incl. the pilot | **The look-again move works once, on t31, where the loop had spent its whole budget and retries needed 32 attempts; Opus alone with the same calls solved none.** The lemmas E0's trained provers added did not change any E1 outcome: one look is not enough to turn a few extra lemmas into a solve. Neither comparison is significant (n = 1 discordant). This motivates running the full round trip, with several looks and the prover in the loop, on the boards that gained lemmas (#45). |

## 8. What all of this says together

**Update 31 Dec 07:00 (after #33–#37).**
- Claim 1 (beyond Opus alone) must now be read against Opus's own coaching loop, not just retries: on t28, the one v3 theorem beyond Opus alone at equal tokens, Opus coaching itself solves it 3/3 with 1.65–3.2× the tokens (#35). What the protocol showed there is Opus-token efficiency.
- Claim 2 (the prover adds capability beyond the plan) now has one instance where practice is what made the difference: a single lemma Opus fails 0/24 (also with the plan in view), untrained prover 0/512, trained prover 24/128 (#36). It is a learned search idiom with a thin margin over Opus. No whole theorem and no outside-benchmark problem (#37) meets the bar.
- Across 2,133 mined items and 1,538 outside statements, items the trained prover solves and the untrained one does not are rare, and almost all are easy for Opus.

**Claim 1: Opus + plan + prover proves things Opus alone cannot, even with retries (bar A).** Supported, repeatedly:
- 12 of 24 system theorems beyond A8 (#13);
- 2 of 12 stuck steps beyond A6 (#16);
- 3 of 7 adaptive solves beyond A6 (#23).

My overnight sentence "no solve is beyond Opus" used bar B and contradicted this. It was wrong as stated.

**Claim 2: the small prover adds capability beyond Opus given the same plan (bar B).** Rare:
- 1 of 24 theorems (#13);
- 2 stuck steps (#16), where no plan existed;
- 0 of 7 adaptive solves (#23).

In every one of these cases the *untrained* prover also succeeded, so practice was not needed. The plan (decomposition) carries most of the value. The prover's main contribution is doing the step work at zero Opus tokens.

**Claim 3: practice in weights helps.**
- Supported where the item is within reach: 185:80 steps (#6), 7:1 theorems (#5), and the lineage mechanism (#15).
- Not supported on brand-new hard items without new guidance (#14).
- Harmful in the adaptive run, where training used only the prover's own proofs (#24, single run).

**Claim 4: offloading protects Opus's context.**
- Retries in context help Opus (#19). The useful part is the lesson, which can be passed back compactly (#20).
- Offloading to the prover saves cost and context when the prover's proof is shown (#18).

**Where I went wrong in target selection (#22–23).** I chose targets at the weakest bar (A2). 4 of my 7 solves then fell to 4 more Opus attempts. I already had stronger pools I could have used:
- E2 survivors: whole theorems Opus failed in 4 rounds that the system had not solved;
- the step-control survivors.

The next run must fix the pool by bar A before practice starts, and use one bar throughout.
