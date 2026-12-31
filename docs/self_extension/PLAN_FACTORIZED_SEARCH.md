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

### 1.6 The whole protocol as ONE sampler (user's framing, 31 Dec evening)
§1.1 described three searches in one language. The user's point goes further: the whole protocol is a single Monte Carlo method. That covers Opus's first attempt, its retries, giving up, splitting (in many ways), training, and several models trying pieces. Retries are not a baseline outside the method; they are its root level.

- **Target.** Proofs that Lean accepts, weighted by the proposal: π(x) ∝ q(x)·1[Lean accepts x]. The event is rare under Opus alone (probability *P* per attempt), so naive sampling costs ~1/*P*.
- **State.** An AND–OR tree of proof obligations. The root is the theorem. An OR node collects alternatives: a direct proof, plan 1, plan 2, a route. An AND node is a plan: all its lemmas must be proved. Each obligation holds its population of attempts with Lean's verdicts. The state also contains the proposals: the trainable models' weights θ and Opus's context *c*.
- **Kernels (moves).**
  - Draw: an attempt at an obligation from one proposal. At the root this is an Opus retry.
  - Conditional draw: an attempt conditioned on the previous attempt and Lean's errors. This is a Markov move: retry-with-feedback, or a coach repair.
  - Split: add an AND child, i.e. a decomposition. The old obligation stays as an OR alternative, so splitting never removes options. Many ways to split = several AND children.
  - Mixture: the proposal at an obligation is a mixture of models, always including the base model (defensive importance sampling, Hesterberg 1995). Mixture weights follow successes at that node and its neighbours: the "bounty".
  - Weigh: exact 0/1 from Lean on finished attempts. On open AND nodes, an estimated completion probability, the product of the children's estimated pass rates. This is a twist or value function, grounded in counts rather than a reward model.
  - Allocate (resample): spend the next draws where estimated success per unit cost is highest, in two currencies (Opus tokens, GPU and Lean).
  - Adapt: refit proposals to the successful particles, through either of two channels. **Weights** for trainable nodes: fine-tune on verified attempts, which is the cross-entropy method (Rubinstein 1999) or population Monte Carlo. **Context** for frozen nodes: give Opus the verified pieces and failure summaries. Training and context are the same operation through different edges of the model graph.
- **"Give up" is a level rule.** Split an obligation when its estimated pass rate under the current mixture falls below a level *p\**. This is adaptive multilevel splitting (Kahn–Harris 1951; Cérou–Guyader 2007), generalised from a chain of nested events to an AND–OR tree (divide-and-conquer SMC, Lindsten et al. 2017). The controller choosing the next kernel can be a rule or Opus itself; in our loop it is the coach.
- **Cost theory.**
  - Whole-proof sampling: ~1/*P* with *P* = ∏*pᵢ*.
  - A valid split: ~Σ 1/*pᵢ*.
  - With *k* balanced levels: *k·P^(−1/k)*, minimised at *k* = ln(1/*P*), giving **e·ln(1/*P*)**. Cost falls from exponential to logarithmic in 1/*P*, ideally.
  - In reality a plan is valid (all lemmas true and provable) only with probability ρ: cost ≈ (plan cost + Σ cᵢ/pᵢ)/ρ.
  - So each part has one job. Decomposition and context keep ρ high; exploration (the mixture) and training raise the *pᵢ*. Allocation spends the cheap currency first.
- **Each experiment measures a kernel.**
  - ρ, the quality of a split. The failure-report replay asks whether conditioning on failures raises ρ.
  - *pᵢ* per model, which tells us whether the bounty pays.
  - Δ*pᵢ* from training, paired as in #38.
  - The system's cost-to-solve against root-only sampling (Opus retries) at equal tokens.
- **Naming.** "Sequential Monte Carlo with splitting and adaptive proposals" (a weighted, resampled population with MCMC-style moves inside). Avoid "particle MCMC": that names a different method (Andrieu–Doucet–Holenstein 2010).
- **Novelty, as far as checked.** Splitting, divide-and-conquer SMC and cross-entropy adaptation are classical. We found no work treating a heterogeneous model graph as one such sampler, where proposals adapt through weights at some nodes and through context at others, with exact verifier weights. The search was not exhaustive (agent check, 31 Dec).
- **Where it breaks.** Lemmas interact through the assembly; ρ absorbs this. Early estimates of completion probability rest on few counts. Opus draws cost far more than small-model draws, so allocation must be cost-weighted. Failures cannot certify that a lemma is false.

### 1.7 Framing v2: reaching rare proofs cheaply (31 Dec evening, after the user's refinement)
- **Setting.** Each model *m* in context *c* defines a distribution over proofs. *P_m(c)* = its chance of a valid proof per draw; κ_m = cost per draw. Expected cost to reach a proof by sampling *m* = κ_m / *P_m(c)*. "Hard" means the proof is a **rare event under Opus**, not that it is impossible.
- **Four ways to make it cheaper, by what they change.**
  1. **Select** (change *who* samples). Use a model or mixture with more mass where the proof lies, or cheaper draws. No distribution moves.
  2. **Condition** (change the *context*). Moves a frozen model's distribution: plans, library facts, verified pieces, failure reports. This is the only channel for Opus.
  3. **Train** (change the *weights*). Moves a trainable model's distribution. This is the move of last resort: needed when no available model, in any affordable context, puts mass there.
  4. **Factorize** (change the *event*). Replace one rare joint event with pieces that are each less rare. Costs that multiply become costs that add, and moves 1–3 become possible piece by piece.
- **Couplings.**
  - Training needs factorization. Fitting a proposal needs successes; the whole theorem has none, but the pieces do. This is the multilevel cross-entropy method.
  - Factorization needs selection and context. Pieces are cheap only under the right model, and a plan is useless unless valid (ρ).
- **Our results, each one move.**
  - Select: t28's two hardest route pieces fell only to the untrained prover (1/16 each; each practised version 0/16); which model wins varies piece by piece.
  - Condition: 7 of 11 det1 theorems that survived 8 attempts without the library list fell within 4 attempts with it (#40).
  - Train: on #36's lemma, the untrained prover passed 0 of 512, the practised one 24 of 128 (#38).
  - Factorize: t28, Opus whole-proof ≈ 2 per 36 attempts, against route pieces at 1/32 each from free GPU samples.
- **What changes about the claim and the tests.**
  - The axis is *P_O*, Opus's per-attempt chance, not solved vs unsolved.
  - Prediction: the advantage over retries grows as *P_O* falls, with a crossover where retries win. The second run's 48 medium theorems fit this: retries 10 solves for $60, the loop 5 for $78.
  - The natural test items are theorems Opus *can* solve, but only after many attempts (t31: attempt 32, 439k tokens; per-attempt success after 8 failures ≈ 0.3%). Both arms finish, so paired costs are real numbers rather than censored. Far more theorems qualify than at the "beyond Opus" extreme, and selection-on-failure is avoided.
- **Open points to refine next.**
  - How to tell cheaply which model has mass where: probes and per-piece counts.
  - For Opus, conditioning is its only form of "training".
  - Estimating ρ.
  - A single cost unit across the two currencies.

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
