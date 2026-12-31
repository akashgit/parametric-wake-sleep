# Plan: verified decomposition as test-time search ("factorized particles"), written 31 Dec 2026, ~11:15 EST

Agreed with the user (31 Dec): the paper's framing is **inference-time scaling through verified decomposition**. Retrying samples whole proofs from Opus's distribution. The teaching loop breaks the proof into finer-grained lemmas, each checked exactly, and searches lemma by lemma. "Opus cannot" and "Opus can, but slowly" are the same quantity on one spectrum: the expected cost to reach a proof. The user asked me to rethink every earlier suggestion and to think about the particle framing before planning. This file does both. Stage 1 is running (`PREREG_R38.md`).

---

## 1. The particle framing: my take

**Short version.** I think it is the right theory for this paper, and it is more than a metaphor if we make three things precise: what a particle is, what its weight is, and what resampling does. It also connects to the user's particle-filtering paper and predicts where the method should win and where it should lose. Our data already contain one loss (the second run's 48 theorems) that the framing explains.

### 1.1 Three searches, one language
- **Retrying = importance sampling over whole proofs.**
  - Each Opus attempt is a particle: a complete proof drawn from Opus's distribution. Lean gives it weight 1 or 0.
  - If correct proofs have total probability *s* under Opus, retrying needs about 1/*s* attempts. Feedback between attempts helps a little: Opus learns from Lean's errors in context (results #18–19).
  - On very hard theorems *s* is tiny, so retries stall. That is the plateau.
- **Step-level particle filtering (the user's paper) = sequential Monte Carlo over proof prefixes.**
  - Particles are partial solutions, extended step by step, weighted by a process reward model's guess of eventual success, and resampled toward promising prefixes.
  - It still searches one linear proof, and the weights are noisy guesses.
- **The teaching loop = divide-and-conquer particles over a plan tree.**
  - A plan (lemma statements plus an assembly proving the theorem from them) fixes interfaces. Given the plan, the lemmas are **conditionally independent**: proving lemma *i* depends only on the statements of the others, not their proofs.
  - So one hard search over whole proofs becomes several separate, easier searches, one particle population per lemma.
  - Weights are **exact**, because Lean checks each lemma. A verified lemma is kept forever.
  - The plan itself is a particle at a higher level, proposed by Opus.
  - Splitting a stuck lemma is a targeted move, made because the evidence (failures) says this factor is hard. A re-route or a second plan is resampling at the plan level.
  - Classical names for this: divide-and-conquer sequential Monte Carlo (Lindsten et al.); in theorem proving, AND-trees of subgoals (HyperTree Proof Search, Lample et al. 2022). Citations are from memory and need checking.
- **Practice = adapting the proposal.**
  - Training the small prover on its own verified proofs is the cross-entropy method, or population Monte Carlo: refit the proposal to the successful samples, then sample again.
  - It moves probability mass from the tail to the mode (the lineage 0 → 24 → 117 of 128; the lemma 0/512 → 24/128; the strategy share 0% → 20%).
  - It is shared across lemmas, which is why a habit learned on other steps cracked a lemma the prover had never been trained on (#36).
  - Over-adapting collapses diversity, the classic failure of adaptive importance sampling. This matches the narrowing in the first adaptive run (untrained beat trained 7:0 on old hard lemmas). The classical remedy is a *defensive mixture*: keep sampling from the base proposal too. That matches the population result (3 arms beat 1, 91:41) and the user's rule to reset specialists rather than accumulate them.

### 1.2 Why factorizing helps: the cost model
- Suppose a proof needs *m* hard moves, and Opus gets each right with probability *pᵢ* when writing the whole proof at once. A retry then succeeds with probability about *p₁·p₂·…·pₘ*: the chances **multiply**.
- With a plan and a checker, each lemma is searched on its own, so the expected cost is about *1/p₁ + … + 1/pₘ*: the costs **add**. Most of those samples come from a free small model, and Opus pays only for plans, splits and the occasional hard lemma.
- There are **two currencies**: Opus tokens (expensive) and small-prover samples plus Lean (free here). Offloading (#18–20) is exactly this: spend the expensive currency only where the cheap one fails.
- **Example, t28:** the core step failed in every 2-attempt Opus session (8 sessions) and fell once, at attempt 6 of 8. After one split, the pieces fell at attempt 1–2.

### 1.3 What the framing predicts (each testable)
1. **Where it wins.** The advantage over retrying grows as Opus's direct chance *s* shrinks and as the proof has more independent hard moves. On medium items, where *s* is moderate, retrying should win. That is what happened on the second run's 48 theorems (retries 10 solves for $60, the loop 5 for $78), so the loss becomes a prediction rather than an anomaly.
2. **On very hard items, the plan is the bottleneck.** Failures should come from invalid plans (a false lemma, a wrong route) or from a lemma nobody can prove, more than from too few samples. So a population of plans and re-routing should matter more than extra small-prover samples. This is testable from per-item failure logs.
3. **Practice helps only where the base mass is small but non-zero,** or where a solved lemma shares structure with an unsolved one. It cannot create mass where there is none (#14: practice alone cracked no never-solved steps). A defensive mixture of base and practised samples should do at least as well as either alone at equal samples.
4. **The small prover's value is mostly cost.** Replacing it with Opus (Opus coaching itself) reaches similar proofs at higher Opus cost (t28: 1.65–3.2×). At equal Opus tokens, the loop should beat self-coaching when many lemmas are easy for the small prover.

### 1.4 Where the analogy breaks (to state in the paper)
- Retries are not independent draws: Opus learns from errors in context. The retry baseline is sequential with feedback, and so are the coach's plan moves.
- Finitely many failures can't tell a false lemma from a hard one: there is no zero-weight detector. Refutation attempts or re-routing heuristics are needed.
- The prompts don't show definitions from other files (Opus complains about it in its answers). This information limit applies to every arm, but it caps every search.
- Plans are not independent samples either: the coach sees the history.

### 1.5 "Cannot" and "slower" on one spectrum
Report, for each method, the **cost-to-solve curve**: the fraction of theorems solved by Opus-token budget *c*. "Opus cannot" is a curve that stays flat up to the budget. The old bars become points on these curves:
- 2, 6 or 8 attempts are points on the retry curve.
- "Opus with the final plan" is the cost of the last stage, *given* that the plan particle was already found. That is why it never measured the cost of *finding* the plan (the user's point in #34).
- Primary statistic: censored time-to-solve in tokens, paired per theorem across methods. Solved-vs-unsolved and faster-on-co-solved items then both count toward the evidence.

---

## 2. My earlier suggestions, re-examined

| earlier suggestion | on reflection | now |
|---|---|---|
| Scaling curves, 5 arms, ≥ 3 repeats each | Repeats on the same items are the wrong use of money when we can add items: paired comparisons across many items already average over luck. Repeats are needed only for single-item claims like t28. Every arm also needs the **same per-item Opus budget**, including Opus coaching itself (capped at equal tokens, which also caps its cost). | 3 main arms (retries, the loop, Opus coaching itself) at equal per-item budgets on many items, plus ablations on a subset. Censored time-to-solve is the primary analysis. |
| Mixed-difficulty set | The user wants very hard items, and the theory says that is where the method should win. But "very hard" must be selected **only on Opus-alone outcomes**. The 38 were also filtered on "the fixed-plan pipeline never solved it", which biases against the loop. | Very-hard set = theorems of Opus's random sample that fail 8 attempts, the 38 plus the 94 being screened now. Medium items (the 10 of the 48 that fell at attempts 5–8, the 18 that fell at 3–4) serve as a development set for the new search, never as test items. |
| (missed) | **The loop vs retries at equal tokens was measured only on the loop's 2 solves, never on the whole set of 38.** The loop spent $175 (34.8M tokens) for 2 solves. If retries with the same per-theorem budget solve more, the loop is not a better search on this set. This is the most important open measurement, and I had not flagged it. | **Running now (M1).** It decides how much the search must improve. |
| Prediction test from existing records | The existing records can't do it: no per-item estimate of Opus's direct chance, no per-lemma pass rates on the same items. | Built into stage 2: retries give the direct success rate, the loop gives per-lemma pass rates. Pre-registered secondary analysis. |
| Second benchmark: post-cutoff Lean project, hard Putnam, or code | Our theorem set **is** a post-cutoff, research-level Lean project: the distilled RH certificate (public 20 Nov 2026; Opus's cutoff June 2026), with a real library. The cheapest generality test is **other regions of the same certificate** (803 files; we used 4 regions). Hard Putnam (Opus exhausts its output while thinking) is a small external case study, expensive (~$35 per problem for the 8-attempt control). | Stage 3: 1–2 new regions with the same pipeline; Putnam case study only if budget remains. |
| Training as an amplifier, 3 seeds | Seeds should be **mixed**, not chosen: the seed spread (24 vs 1 in 128) argues for a mixture of differently trained models plus the base. That is the defensive mixture the framing recommends. | Loop with practised + base mixture (main) vs base only (ablation, subset). |
| Opus-tail A/B test | The 23 Dec result (training the prover on Opus's proofs made it worse, 17 vs 4) is a strong prior against it. In particle terms, it distils an expensive proposal into a cheap one. Interesting, but not on the main path. | Deferred. |
| t28 repeats | t28 is in the very-hard set, so stage 2 re-runs it. | Folded into stage 2. |
| det1 lemma-list check | Needed to know whether 11 of the 12 "beyond 8 retries" theorems in the 24-theorem control survive. | **Running now (M2)**, plus M1's both-lists budget on the 10 det1 of the 38. |
| Other-seed mismatch in #38 | Cheap and worth doing for accuracy. | Free Lean check, when hosts are free. |

## 3. Stage 2 (draft; pre-register after stage 1 returns)
- **Items:** the frozen very-hard set (the 38 + M2 survivors, ~110). If the budget can't cover all of them, a random subset fixed by seed.
- **Arms, each with the same per-item Opus budget B** (B set from the pilot, ~0.5–1M tokens):
  1. **Retries:** fresh 4-attempt sessions with Lean feedback, both lemma lists.
  2. **Factorized search** (the loop, improved; below).
  3. **Opus coaching itself:** the same loop with Opus attempting the lemmas, capped at B.
- **The improved factorized search,** principled changes only, fixed before the test:
  - (a) **A population of plans:** the clean-round ladder plus 2 new Opus plans per theorem, each asked for a different route.
  - (b) **A defensive executor mixture:** base + practised (+ the other seed), more samples per open lemma, stopping a lemma once proved.
  - (c) **Allocation by value:** lemmas of plans with more verified progress get more samples; plans with no progress after N rounds stop getting samples unless the coach rewrites them.
  - (d) **A leaner coach context:** a short progress report, not the whole history, using the offloading lesson. Fewer Opus tokens per round lets the loop do more within B.
  - (e) Practice: a per-round LoRA on all verified lemma proofs, reset from the practised model each round, mixed with base samples.
- **Development set:** medium theorems (fell to retries at attempts 3–8), never test items. Pilot the improved loop on ~5 of them before the test.
- **Primary analysis:** solves within B and censored time-to-solve in tokens, paired per theorem; sign test on discordant pairs.
- **Secondary analyses:** the four predictions in 1.3 (direct success rate vs advantage; why each failure happened; mixture vs base; executor vs Opus as lemma prover).
- **Budget:** ~3 arms × ~110 items × ~$2–4 = **$650–1,300 at full size**, which exceeds what is left of the $600 just approved after stage 1 (~$250). Plan: pilot plus a random subset within the approval; the full size needs the user's number.

## 4. Status (31 Dec, ~11:15)
- Stage 1 running: retries at the loop's budget on all 38 (8 parallel), very-hard screen of 103 (12 parallel). Lean on rhbuild. Watcher `runs/bp/vh/watch_stage1.sh`.
- Opus cap raised to $2,238.55 (+$600, the user's approval).
- Weight-writing paper: separate session in its own pane (`docs/weight_writing/`).
