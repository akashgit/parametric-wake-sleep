# Does the protocol's breakdown depend on the small prover? (read-only check, 30 Dec 2026)

**The user's objection.** We have said "bar B passes, so the small prover was not needed for capability." Bar B means: given the protocol's final plan tree, Opus can prove every piece itself. But the tree was built adaptively. Each round the coach (Opus) reacted to what the prover proved, what it failed, and its Lean errors. If the tree depends on that interaction, then "Opus can prove the pieces of the final tree" does not show that the prover was unnecessary.

**Short answer.**
- **The objection is logically right, and the data partly support it.** The shape of every winning tree is decided by the prover. This holds by construction and in the data. The coach only ever works on pieces the prover failed, and a branch stops wherever the prover succeeded.
- **The content of the coach's moves shows almost no dependence on the prover's attempts.** No split in the winning trees uses a failed attempt or error message in any visible way. Opus's first-level splits match plans it wrote earlier with no prover input. Its own proofs reproduce without the exploration. For t35, Opus alone wrote the same helper lemmas.
- **Bar B shows that the prover's proofs could be replaced.** It does not show that the prover's role in deciding where to break things down could be replaced. Only one solve is beyond Opus at equal tokens (t28). For that one, this is untested.

Scripts (read-only) and outputs are in this directory:
- `provenance.py` → `provenance.txt`
- `shape.py` → `shape.txt`
- `subladder_match.py` → `subladder_match.txt`

v3 is still running round 8, so the v3 counts below are a snapshot.

---

## 0. How a tree comes about (code: `scripts/analysis/adaptive2.py`, `adaptive3.py`; `proofcomp/rh/bpteach.py`)

1. **Initial ladder.** Opus writes it in one call, from the theorem's code only (`bpteach.teach`). No prover input.
2. **Which ladder steps start open.** These are the steps the prover failed in the clean rounds (160 attempts each). The steps it proved are "pre" pieces. So the starting point already depends on the prover, but nothing adaptive has happened yet.
3. **Coach work items** (`work_items` in v2, `blocking` in v3). These are the deepest unproved pieces that block the theorem.
   - "Proved" includes prover proofs, so a piece the prover proved never becomes a work item.
   - In v3, a piece whose prover proof waits on earlier pieces is skipped, and the coach is sent to those earlier pieces instead.
   - **Data:** none of the 356 v2 coach items and none of the 677 v3 items had a prover proof before that coach round. In v2, 0 items had zero prior prover attempts; in v3, 2 did.
4. **What the coach prompt shows per item** (`exploration`):
   - the plan as Lean code, with every piece marked PROVED or NOT PROVED;
   - "k/N prover attempts passed";
   - the last 2 failed prover attempts (code plus Lean error). In round 1 there are no protocol attempts yet, so it shows ≤2 error lines from the clean rounds, without code;
   - up to 4 prover-proved neighbouring pieces, with their proofs.

   The coach's own earlier failed answers are **not** shown.
5. **`resolve`** prefers a prover proof of a piece over any coach proof of it.

So the prover can shape a tree through two channels:
- **(a) Selection:** which pieces get split further, which become leaves, and when a branch stops.
- **(b) Content:** the attempts, errors and neighbouring proofs shown to the coach.

## 1. Where each winning tree came from

"Ladder" = a step of the initial non-adaptive ladder. "Coach node" = a lemma the coach added in a split. Sources of the proofs:
- **pre** = proved by the prover in the clean rounds;
- **prover** = proved by the prover during the protocol;
- **Opus** = the coach proved the piece itself;
- **asm** = the coach proved the piece from its lemmas.

| solve | ladder: steps (pre / open at start) | coach nodes in the winning tree | winning pieces by source | Opus alone |
|---|---|---|---|---|
| t3 `exists_chainDeterminant_one_div_eq` (v2, round 1) | 4 (3 / 1) | 0 | pre 3, Opus 1 | solved at attempt 4 |
| t27 `exists_functional_equation_exponentSeries` (v2, round 1) | 10 (9 / 1) | 0 | pre 9, prover 1 | solved at attempt 4 |
| t34 `summable_smul_X_pow_mul_X_pow` (v2, round 1) | 6 (4 / 2) | 0 | pre 4, Opus 2 | solved at attempt 3 |
| t28 `star_sqrtNegDInE` (v2 round 4 = v3) | 3 (2 / 1) | 7 (round 1: 2, round 2: 4, round 3: 1), depth 3 | pre 2, prover 3, Opus 2, asm 3 | **failed 12 attempts at 2× the tokens** |
| t35 `taylorAtZero_prod_comp_mul` (v2, round 4) | 6 (4 / 2) | 10 (round 1: 3, round 2: 3, round 3: 4), depth 2 | pre 4, prover 5, Opus 3, asm 4 | solved at attempt 2 |
| t11 `modTransposedLift_eq_sum` (v3, round 7) | 5 (3 / 2) | 2 (round 1: 1 under each open step), depth 1 | pre 3, Opus 2, asm 2 | solved at its first further attempt (equal-token control) |

**Three of the six solves contain no coach decomposition at all.**
- **t3 and t34.** The coach proved the open ladder step itself in round 1. What the prover had shown it:
  - "0/160 passed";
  - two clean-round error lines (t3: "Invalid simp theorem", "Invalid field `chainDeterminant_eq`"; t34: "linarith failed", "Application type mismatch").

  The no-exploration control re-proved all three of these items without seeing this (#29).
- **t27.** The winning tree is the initial ladder. The prover proved the open step directly in protocol round 1 (1/32 attempts with both provers). The fixed-plan arm also solved it (1/96). The coach's round-1 split is not in the winning proof.

### t28, the only solve beyond Opus at equal tokens: move by move

**Round 1: split step 2** into two lemmas:
- `r1_1`: the coercion of `star x` equals `star` of the coercion of `x`;
- `r1_2`: `star (algebraMap √-d) = -algebraMap √-d`.

*Evidence shown:* "0/160 prover attempts passed. Errors: `aesop` failed, made no progress | `rfl` failed."

*Visible use:* none. Opus also wrote the same split for this step in the clean rounds, with **no prover attempts in its prompt** (the sub-ladder in `der1/teach2.jsonl`):
- its first lemma is **identical** to `r1_1`;
- its second lemma is `r1_2` rewritten with the file lemma `coe_sqrtNegDInE`.

**Round 2: split `r1_2`** into four lemmas:
- `Φ 1 (star x) = conj (Φ 1 x)`;
- `(algebraMap √-d)^2 = -d`;
- `0 < d`;
- "if `z^2 = -n` with `n > 0`, then `conj z = -z`".

*Evidence shown:* 0/64 attempts passed. Two failed attempts (`simp_all [unfoldings] <;> aesop` → "aesop made no progress"; `simp [step1]` → "simp made no progress"), and the prover's proof of `r1_1` (`simp [sqrtNegDInE, zetaInt] <;> rfl`).

*Visible use:* none. This is the textbook argument: √-d is purely imaginary because its square is negative. Opus's proof from the lemmas (`apply RingHom.injective (Φ 1); rw [...]`) uses neither the prover's tactics nor `r1_1`.

**Round 3:**
- split `r2_2` into one lemma: the same square identity, pulled back to the quadratic field;
- proved `r2_4` itself (an argument on real and imaginary parts with `nlinarith`).

*Evidence shown:* for `r2_2`, 0/64 passed, with a failed attempt that used the unknown name `QuadraticField.sqrt_neg`, plus an aesop failure. For `r2_4`, 0/64 passed; both shown attempts were bare `apply?`.

*Visible use:* none. Opus re-proved `r2_4` without the exploration (#29).

**Round 4: proved `r3_1` itself**, with a `first | exact sqrtNegD_sq … | …` list of alternatives.

*Evidence shown:* 0/64 passed, with simp and aesop failures.

*Visible use:* none.

**How the prover shaped this tree.**
- The prover proved `r1_1` (32/32), `r2_1` (24–30/32) and `r2_3` (1–3/32). These three became leaves.
- Every deepening move came right after a prover failure: step 2 at 0/160, then `r1_2`, `r2_2`, `r2_4` and `r3_1` at 0/64 each.
- Bar B: Opus proves all 5 prover-found pieces in 1 attempt each.

We do **not** know whether Opus would have proved `r1_2` or `r2_2` directly if asked. Each time, the coach chose to split rather than prove, and that choice is not evidence either way.

### t35 (v2)

**Round 1: split step 4** into three lemmas:
- the Taylor coefficient equals `iteratedDeriv k g 0 / k!`;
- the coefficient of a substitution `c•X` is `c^k` times the coefficient;
- the k-th derivative of `G(c·x)` at 0 equals `c^k` times the k-th derivative of `G` at 0.

*Evidence shown:* "0/160; aesop failed | no applicable extensionality theorem."

Two of the three lemmas are **identical** to the clean-round sub-ladder for step 4, which Opus wrote with no prover input. The third has similarity 0.84. That same sub-ladder also contains `subst (c•X) = rescale`, which the coach only wrote later, in round 2.

**Step 1.** The coach failed it in rounds 1 and 2 (a `rewrite` error). In round 3 it split step 1 into four lemmas. One of them is identical to `step4_r1_1`. The prover had proved that lemma 32/32 in round 2, and the coach saw it marked PROVED, with its proof shown under another item. **This is the one visible use of prover output** in the winning trees: the coach reused a lemma it had written itself, which the prover had confirmed was easy.

The clean-round sub-ladder for step 1 already had 3 of these 4 ideas: the coefficient formula, the Leibniz rule, and the binomial/factorial identity (0.75 similar to the coach's lemma).

**Opus's own proofs in round 3.** There is one weak hint. The prover had guessed the nonexistent name `differentiable_iteratedDeriv`, and Opus's proof uses the real `ContDiff.differentiable_iteratedDeriv`. Both of these proofs reproduce without the exploration (#29).

**Opus alone solved t35 at attempt 2,** with a 9.6k-character proof. Its internal `have` facts are the same lemmas:
- `hcoeff` = `step4_r1_1` = `step1_r3_3`;
- `hscale` = `step4_r1_3`;
- `hderiv`;
- a Leibniz rule proved by induction.

So a comparable decomposition was written by Opus with no prover at all.

### t11 (v3)

The prover proved **nothing** during the protocol: 0 passes in 384 attempts on each round-1 lemma, and 0 on the steps.
- The coach failed the same two lemmas in rounds 2–6 (10 item-attempts) and proved both in round 7.
- The plan in the prompt was byte-identical in rounds 5, 6 and 7. Only the two failed prover attempts shown changed.
- The answers in all three rounds rest on the same idea (`modDatum_eq_sum`); round 7 got the details right.
- The round-1 lemma for step 1 is identical to the clean-round sub-ladder lemma.
- Opus alone, in the equal-token control, proved the theorem in one attempt with the same idea.

So the prover contributed only the 3 pre pieces and the choice of which 2 steps were open. The coach's success looks like resampling Opus's own idea.

### v1 (`runs/bp/adapt/tonight`)

v1 used a different loop: the coach rewrote a list of practice lemmas each round. Its 7 solves, all in the arm with the untrained prover:

| plan used in the winning proof | theorems |
|---|---|
| round-1 plan, written before any practice (the coach saw only 2 failed attempts out of 128 earlier ones); the frozen-plan arm solved both too | t6, t21 |
| prover's own proof of the target, with proved practice lemmas in context (t38: `rw [r4_6] <;> simp [12 practice lemmas from rounds 1–4] <;> aesop`) | t33, t38 |
| plan revised after seeing practice | t2, t14, t19 |

The revised plans are the clearest adaptive moves in the data:
- **t2** (beyond 6 Opus attempts). The lemma `Φ τ (conj y) = conj (Φ τ y)` failed 0/64. The coach replaced it with `conj = star` (twice) and `Φ τ (star y) = star (Φ τ y)`; the prover proved all three 32/32. The coach wrote: *"The core lemma is the same fact as before, written with `star`, so lemmas like `map_star` can match it."* This adaptation was triggered by a failure, though the new content is a restatement of the old.
- **t14 and t19.** Their round-4 plans reuse lemmas the prover had proved in rounds 1–3: 5 lemmas for t14 and 11 for t19.

Opus proves every lemma of all 7 (bar B).

**Count across the six v2/v3 solves.**
- Only 3 of 6 winning trees contain any coach node (t28, t35, t11).
- Only t28 is beyond Opus at equal tokens.
- Coach nodes in winning trees: t28 7, t35 10, t11 2.
- Their visible use of prover output: one reused statement (t35 `step1_r3_3`), plus one name hint (t35).

## 2. How the prover shapes the trees (all theorems, `shape.txt`)

Every node the coach created ends up in one of these states:

| | v2 (48 theorems, 4 rounds) | v3 (38 theorems, rounds 1–8, snapshot) |
|---|---|---|
| nodes created by the coach | 542 | 847 |
| proved by the prover → leaf, never split | 136 | 207 |
| prover failed → coach split it again | 197 | 353 |
| prover failed → coach proved it itself | 36 | 70 |
| prover failed, coach not (yet) successful | 164 | 213 |
| never attempted by the prover | 9 | 4 |
| deepest node | depth 4 | depth 8 |

- Every split followed a prover failure, and every prover success ended a branch. There are no exceptions among the 1,033 coach items.
- Size of the winning trees compared with the initial ladder:
  - t28: 3 → 10 pieces, depth 0 → 3;
  - t35: 6 → 16 pieces, depth 2;
  - t11: 5 → 7 pieces, depth 1;
  - t3, t27, t34: unchanged.

## 3. Existing evidence on adaptivity, and what each piece actually tests

**v1: adaptive 7, frozen plan 2, same attempts on the target directly 0 (#22).**
- The adaptive arm got 4 rounds of Opus planning; the frozen arm got one. So the gap mixes "reacting to the prover" with "more Opus planning".
- Two of the 7 adaptive solves used the round-1 plan (the frozen arm also solved both), and two were the prover's own proofs of the target. Only 3 solves (t2, t14, t19) are attributable to revised plans, and of those only t2 is beyond 6 Opus attempts.

**v2: protocol 5, fixed plan 1 (#27).**
- The fixed-plan arm uses no further Opus at all, so this compares "Opus coaching" with "no Opus". It does not compare "Opus adapting to the prover" with "Opus adapting to itself".
- The fixed plan's one solve (t27) was solved the same way by the protocol.
- Opus alone with 4 more attempts solved 10 of the 48, including 4 of the 5 protocol solves.

**Exploration control: 23/25 (#29).**
- It removes only the prover's attempts and errors, and only for items Opus *proved*.
- It keeps the plan, and with it the tree shape and the PROVED/NOT PROVED marks. Both of those are set by the prover.
- It never tested splits.
- So it tests the content channel at the level of a single item. It cannot test the selection channel or whether the tree would exist without the prover.

**Opus alone.**
- **t28.** The 2 saved attempts (`der1/opus.jsonl`) are `first | …` lists of guessed lemma names (`star_sqrtNegDInt`, `algebraMap_star_comm`, …), with no helper lemmas and no `have`. Attempts 3–12 were not saved; only their final errors were kept: "unknown identifier `star_sqrtNegDInt`" and a `whnf` timeout. So we cannot say whether Opus alone ever tried the purely-imaginary argument.
- **t35.** Yes: the same helper lemmas, written as `have`s.
- **t11.** Same idea as the coach.
- **t27 and t34.** Long proofs with many `have`s (70 and 12).

**New in this check: Opus's own splits without the prover.** The clean-round sub-ladders were written by Opus with no prover attempts in the prompt, though only for steps the prover had failed. I compared them with the coach's first-level splits across all 48 v2 theorems:
- 21 of 126 coach lemmas are an exact statement match;
- 39 of 126 have similarity ≥ 0.9.

The winning trees include several of these matches: t28 `r1_1`, t35 `step4_r1_1` and `step4_r1_3`, and t11 `step1_r1_1`. The coach's prompt never contained the sub-ladders, so the matches arose independently.

## 4. What is and is not shown

**Shown:**
1. The winning trees' *shape* is decided by the prover: where to split, and where a branch stops. This holds by construction, with no exceptions in the data. For t28, 3 of 7 coach nodes stopped at the prover's successes, and each of the 4 deepening moves followed a prover failure.
2. The *content* of the coach's moves is Opus's own:
   - no visible use of the prover's attempts or errors in any winning-tree split;
   - first-level splits reproduce sub-ladders Opus wrote without the prover;
   - Opus's own proofs reproduce without the exploration (23/25);
   - Opus alone wrote t35's helper lemmas;
   - t11's winning move was a resample of an idea Opus had in every round.
3. Given the final tree, Opus proves every piece (bar B on t28, t11, t3, t34).

**Not shown:**
1. **That Opus could have built t28's tree without the prover.** The loop went 3 levels deep exactly where the prover failed. We never ran the same loop with Opus's own attempts deciding where to go deeper. Opus alone *without* the loop failed t28 at 2× the tokens. So the capability came from the decomposition loop. Whether that loop needed the prover's failure signal is untested.
2. **The current wording.** The #31 and #32 sentence "the small prover's pieces saved tokens but were not needed" is right about the prover's **proofs**. It is unproven about the prover's **role in steering the decomposition**. Bar B, as defined, cannot answer the user's objection.
3. Any claim beyond one theorem. Only t28 is beyond Opus at equal tokens, so even a clean control would give n = 1 unless it runs on the whole 38.

**My reading, which is not a result.** The signal that seems to matter is "this piece is still hard". A cheap verifier-checked attempt supplies it. Opus's own attempts might supply it equally well, and only an experiment can tell. One more caveat: a prover failure on a piece Opus could prove would make the tree deeper than an Opus-only loop would. That cuts both ways: extra depth might help, or might only cost.

## 5. The minimal experiment that separates "Opus adapting to the prover" from "Opus adapting to its own failures"

**Step 0: the cheapest, about $3. Would Opus have failed the same internal nodes?**
- Ask Opus (2 attempts with Lean feedback, the bar-B procedure) to prove each piece the prover failed and the coach then split, directly in its tree context:
  - t28: step 2, `r1_2`, `r2_2` (3 pieces);
  - t35: step 1, step 4, `r1_2`, `r1_3` (4 pieces).
- If Opus fails exactly these, an Opus-only loop would have split in the same places. Opus then didn't need the prover's signal; its own failures give the same signal.
- If Opus proves them, an Opus-only loop would have stopped earlier. Then the prover's failures sent the tree deeper than Opus needed, and Opus + ladder alone might already solve t28. That would be a cheaper explanation of the "beyond Opus" result.
- Cost: about 7 pieces × 2 calls × ~$0.15–0.25 ≈ **$2–4**.

**Step 1: self-coach control, the real test.**
- Run the same `adaptive3.py` loop, coach prompt, starting ladder, starting open steps and round count on the same theorems.
- Replace the prover's practice with **Opus's practice**: each round, for the same items the prover would attempt (up to 10 deepest unproved pieces), Opus makes 1 attempt plus 1 Lean-feedback repair.
- Write Opus's attempts, errors and proofs into the same exploration format. The PROVED/NOT PROVED marks then come from Opus.
- Keep the coach prompt text unchanged, so that the only difference is whose attempts fill it.
- Run **equal rounds**, not equal tokens, and report tokens. At equal tokens the self-coach cannot even reach round 2, because the prover's attempts cost no Opus tokens and Opus's do. That is the cost channel, which we already concede.
- Do **3 independent repeats**: t11 shows the coach's success on an identical prompt is stochastic (1 success in 6 rounds).
- **Readout:**
  - if the self-coach solves t28 within the protocol's round count → the prover was not needed for capability, only for cost, and bar B's reading stands, now properly tested;
  - if it fails in all repeats while the protocol solved it → the prover's signal shaped a capability-relevant breakdown (n = 1);
  - also compare the trees: does the self-coach find the purely-imaginary split?
- **Cost estimate.** Coach: $0.43 (v2) to $0.55 (v3) per theorem-round, about 1.5 calls per round at about $0.30–0.35 each, roughly 10k output and 60k context tokens per call. Opus piece attempts: about $0.11–0.25 (bar-B calls in v3 average $0.11; v2 Opus-alone attempts average $0.32 on whole theorems).

  | target | per run | 3 repeats |
  |---|---|---|
  | t28, 4 rounds (coach ≈ $2 + about 15 piece attempts with repair ≈ $3) | ≈ $5 | **≈ $15** |
  | t11, 7 rounds (coach ≈ $4 + about 28 piece attempts ≈ $6) | ≈ $10 | **≈ $30** |
  | all 38 theorems, 4 rounds, piece attempts capped at 4 per theorem-round (adequately powered) | ≈ $200 | — |

**Step 2: replay without the history, about $2–5.**
- Give a fresh Opus the final tree's **statements only** (no proofs, no history), and 4 attempts to prove the theorem from them.
- Also give it only the first-level split of t28.
- This measures how much of the deeper tree is needed, as opposed to the coach having the history. Bar B already covers the case "statements plus all other proofs given".

**Budget.** The ledger shows $1,231.89 spent against the $1,638.55 cap in `runs/opus_budget.json`, which leaves about $407. The running v3 and the overnight hunt share that. **I suggest Steps 0 + 1 (t28 and t11) + 2, about $50 in all,** before any run on the full 38.

---

*Side note.* About a third of v3 coach answers (50 of 147) say a tool or browser lookup "was denied". Calls run with `claude -p --tools ""`, so the coach had no tool access and could not see the source; it just spends words on attempted lookups.
