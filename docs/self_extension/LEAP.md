# The leap: Opus as teacher, a small model as apprentice (2026-12-26 afternoon)

**Goal.** Opus is frozen. Only Anthropic can train it. If Opus can train *small models that help it*, and the pair keeps getting better with experience, that is continual learning. RH is the test domain; the idea is general.

## Why everything so far came out "weights ≤ text"
Every test used the small model in one of two roles, and both are dead ends by construction:
1. **Copy of Opus.** We trained the small model on Opus's verified proofs (blueprint sleep, fill, skills).
   - A student trained on a few hundred of the teacher's answers can't add anything the teacher doesn't already do.
   - The answers are also in the teacher's style, not the student's. Sleeping on them shifted the student's style and erased skill: it began inventing names (sleep damage, §5.6).
2. **Lookup.** The lemma index stores facts. Text search over the same facts does as well, because Opus can read what search returns.

In both roles the small model only re-delivers experience Opus already has access to.

## Where trained weights *can* add something text can't
Three regimes. None was tested properly:
- **Volume.** A skill used thousands of times inside one task (System 1). Opus can't make thousands of calls; a small model can.
- **Practice.** Getting better by trying, failing and trying again on the *same* material. Opus can't learn from its own attempts; the small model can, from its own verified successes, in its own style, in unlimited quantity.
- **Generalization or scale.** A skill that must reach cases with no stored example, or experience too large to read.

## The design: teacher and apprentice
- **Opus gives problems, not answers.** For a theorem it can't prove, Opus writes a ladder of small stepping-stone lemmas (statements only) and the proof of the theorem from those steps. Planning is the part Opus is good at.
- **The apprentice practices.** The small prover tries every step many times. Verified successes, in its own style, become its training data (expert iteration). It retries what it failed with the improved weights. This is practice, which Opus can't do.
- **Division of labour.** Opus plans; the apprentice executes at volume. A theorem is proved when every step is proved and Opus's assembly compiles. Lean checks the whole thing.
- **Adaptive curriculum (next).** Where the apprentice still fails, Opus breaks that step down further. As the apprentice improves, ladders can get coarser and Opus's share of the work shrinks. That's automaticity.
- **Continual.** The apprentice's weights persist and grow with replay across regions.

**The claims to test:**
1. Opus + apprentice proves theorems Opus alone can't, at the same number of Opus calls. Spending a call on *teaching* beats spending it on *trying again*.
2. The apprentice's success rate grows over practice cycles, so the system's capability grows with experience. That's the learning curve.
3. *(Later)* The practiced apprentice is better on unseen theorems of the region, so the skill is permanent rather than memorized.

**Test bed.** The 164 theorems of blueprint files 15–28 that Opus failed in its original 2 rounds. Opus gets the same 12 whole-library statements as the best Opus-alone arm.

**Reference points (existing data):**

| Opus-alone setup | solved of 164 |
|---|---|
| one library-wide try | 21 |
| any of three library-wide tries | 29 |
| 2 rounds of trying again (control, run only if the teacher arm shows a signal) | ≈ 31 expected |

**Kill criteria.** The teacher arm is negative if any of these holds:
- fewer than 30% of Opus's ladders compile;
- the base apprentice proves fewer than 20% of steps;
- the system adds fewer than 10 theorems after practice.

## Queued, if this works or to test the other regimes
- **Search domain with exact checking** (Andrews–Curtis presentations, published baselines): expert iteration with a learned value function vs. the best non-learned search at equal node budget.
- **Scale:** grow the lemma store to Mathlib + RH (≈ 500k results) until keyword search breaks.
- **Generalization:** graphs trained up to N = 40 with a canonical form, tested at N = 45–50.

## Results (running log)
**Cycle 0 (Dec 26, 14:00–19:20 EST): untrained apprentice.**

| | result |
|---|---|
| ladders written by Opus | 163 theorems, 181 calls; 158 compile with the steps as `sorry` (97%); 6.0 steps per ladder |
| steps proved by the apprentice (16 samples each) | 424 of 952 (45%) |
| ladders with every step proved | 8 |
| full Lean check of those 8 | 7 pass; 1 fails on a heartbeat timeout |

- **System proofs:** 7 theorems Opus failed in its original 2 rounds. Checked against Opus alone with whole-library lemmas (three different one-call runs): 3 of the 7 were also solved there; **4 were solved by none of them**.
- **Assembly fragility:** two of the 7 first failed the whole-file check because a step proof used `exact?` (library search), which found nothing in the combined file. Fixed by keeping every distinct verified proof per step and falling back to the next one where the whole file breaks.
- **Opus budget:** 181 calls for 163 theorems. Each of the three Opus-alone runs used 163 calls.

**Cycle 1 (running):**
- Trained apprentice (`m1`: LoRA from base on 740 of its own verified step proofs) vs the frozen prover with 16 more samples, on the same 528 unsolved steps.
- Transfer test: `m1` on whole theorems of files 1–14, never practiced, vs the frozen prover's det1 result (n = 8).

**26 Dec, ~21:05–22:10: two bugs found, everything since cycle 0 rerun.**
- *Killed checks counted as passes.* At 21:05, wsp2 ran out of memory: both arms plus the teacher were checking proofs there, 48+ Lean runs at once. The kernel killed 5 Lean checks. `bpwake.check` read "no error lines" as a pass and ignored the exit code, so a killed check could mark a candidate proved. Fixes:
  - `check` now needs exit code 0 (or real error lines); a batch that dies is halved until the culprit is alone;
  - each Lean run is capped at 16 GB (`lean -M`, env `LEAN_MEM`), so a runaway candidate aborts on its own (tested);
  - Lean slots are pooled per host (`BP_SLOTS` per machine);
  - `validate`/`assemble` in bpteach need a clean exit too.
- *Teacher (teach2) lost every answer.* Its target is itself named `X_stepN`, so the parser filed the theorem as a step: 85/85 "no theorem". Fixed: the target name is checked first. The broken records are kept in `teach2_parsebug.jsonl` (~170 Opus calls wasted).
- *Audit.* `bpteach.py det1 audit` re-checks every step marked proved, and every system proof, with the fixed checker (`audit.jsonl`); `--apply --cycles 0` demotes the failures. The cycle-1/101 records (made under OOM pressure) were dropped (backup `steps.jsonl.pre_rerun_c1`) and are rerun from scratch by `scripts/teach_chain3.sh`:
  1. cycle 1 vs 101 plus the transfer test;
  2. apply the audit, then top up;
  3. teach2, then both arms practise the sub-ladder steps;
  4. assemble, then cycle 2.

## Opus budget (from 26 Dec, 22:17 EST)
The user granted **$1,000 more**: $900 for experiments, as a hard cap in `runs/opus_budget.json`, and ~$100 for the chat session. About $3,000 was spent before this, ~80% of it Opus output (thinking) at `xhigh` effort, ~$0.55 per scripted call.
- **Tracking.** `bpwake.opus` logs each call's exact cost (Claude Code's `total_cost_usd`) to `runs/opus_ledger.jsonl` and stops the process (exit 3) once the cap is reached. `python3 scripts/opus_spend.py` prints experiment + chat spend. Set effort per job with `OPUS_EFFORT`, or for all queued jobs with the file `runs/opus_effort`.
- **Rule.** Opus only *writes ladders* and *decomposes stuck steps*. All proof search volume goes to the small model, which is free on our GPUs. The metric is **theorems proved per Opus dollar**.

Plan, cheapest and most decisive first:

| # | experiment | est. cost | decides |
|---|---|---|---|
| P1 | effort pilot: re-teach 30 random targets at `medium`; compare with their `xhigh` ladders (validity, $/ladder, steps the base prover proves, full ladders) | ~$10 | whether all later teaching can be ~3x cheaper |
| P2 | adaptive teacher (teach2) on ladders with ≤ 2 steps left after cycle 1 (queued in chain3) | $40–100 | sub-ladders close the last steps? |
| P3 | Opus alone, 2 more rounds, on just the theorems the system proved | ~$10 | are the system's wins reproducible by simply asking Opus again? |
| P4 | **held-out test of accumulated skill**: Opus teaches ladders for *new* targets (Opus failures in files 1–14); the latest apprentice vs the frozen prover practise them | $40–80 | does practice carry over to new problems? (the self-extension claim) |
| P5 | full equal-budget control: Opus alone gets the system's Opus spend as extra rounds on all 163 | ~$100–200 | only if P3/P4 are positive |
| — | reserve | ~$450 | scale-up if positive, reruns |

**P1 effort pilot (27 Dec, 30 random targets, seed 0; base prover, 16 samples per step):**

| effort | valid ladders | steps/ladder | steps proved | ladders by steps left (0 / 1 / 2 / 3+) | $/call |
|---|---|---|---|---|---|
| xhigh | 29/30 | 5.5 | 73/160 (46%) | 1 / 6 / 9 / 13 | ~0.55 |
| medium | 28/30 | 4.1 | 57/116 (49%) | 0 / 9 / 10 / 9 | 0.21 (6.4k output tokens) |

Medium ladders are coarser but just as provable step by step, and as many end up near-complete, at ~38% of the cost. The sample is small (full ladders 1 vs 0). The default is now `high` (the user's call); medium is the candidate for writing new ladders (P4).

**27 Dec, 04:00–05:00: two more bugs, two clear positives.**
- *Audit bug (mine).* Whole-theorem proofs were re-checked without their imports (the stored `src` starts at step 1), so all 7 "failed". Fixed; they are re-audited with the file context.
- *Double doc comment.* For 13 targets the file context ends with the theorem's own doc comment. In 6 of them step 1 brings another, and two doc comments in a row are a parse error. The strict checker then failed every step of those 6 ladders, ~47 steps, in both arms; the old lenient confirm had let them through. Fixed: `bpteach.context` strips the trailing doc comment. Of the 34 cycle-0 steps the audit demoted, the 2 tested pass again. All 34 were restored, and the cycle-0 re-audit runs again with fixed contexts. Cycle-1/101 records of the 6 ladders were dropped (rerun).
- *Memory.* `lean -M` did not hold (checks reached 27 GB; wsp2 hit 207/212 GB). Added a kernel cap: `ulimit -d` 24 GB per check. Oleans count against it, ~12 GB, so 12 GB fails to start and 20 GB is fine. Lean can then die with "INTERNAL PANIC: out of memory" *and exit 0*, so any crash message now forces a failure.
- **Transfer (held-out files).** m1, trained only on its own step proofs from files 15–28, gets **67/287** whole theorems of files 1–14 vs the frozen prover's **43/287** (det1 baseline, n = 8). Only-m1 32 vs only-frozen 8, sign p ≈ 0.0002. The frozen baseline is being redone under identical conditions (`transfer_bpfrozenw.jsonl`).
- **Cycle 1 (preliminary, strict checker; 493 steps unsolved after cycle 0, tried by both arms).** Trained apprentice **103 (20.9%)** vs frozen control **56 (11.4%)**; only-apprentice 68 vs only-control 21, sign p < 0.001.

**27 Dec, 04:16–08:30: the `ulimit -d` cap broke the run; redone (`scripts/teach_chain5.sh`).** Lean reserves far more address space than it uses, so heavy files died with "failed to create thread" even at 48 GB → INFRA.
- Damage: cycle 2 417/543 steps INFRA, cycle 102 307/543, the cycle-1/101 top-ups 149/108, the teacher's checks 41/91, every assembly, and the frozen transfer rerun 93/287 (its 34/287 is not usable).
- Never a false pass: INFRA counts as a failure.
- Replaced by `scripts/lean_watchdog.sh` on wsp/wsp2: it kills any Lean check above 12 GB anonymous memory (normal checks stay < 1.5 GB) and leaves `$f.memkill`, so the checker fails that one candidate as a memory hog. Tested.
- INFRA records are now retried everywhere:
  - practice skips only non-INFRA tries;
  - teach2 re-checks a saved answer instead of buying it again;
  - bptransfer and the audit retry their INFRA entries.
- Teacher cost at `high`: $0.20/call (92 calls, $18). That is no more than `medium`, so `high` stays.
- Cycle 1 with INFRA left out (583 steps incl. sub-ladder steps): apprentice **160 (27%)** vs frozen **113 (19%)**, 72 vs 25, p < 0.001.
- Cycle 2 (m2, trained on 972 proofs): only 100 clean steps so far, 14 vs 15. Rerunning. `cycle_cmp.py` now also reports a *fair* set: steps that neither arm solved in an earlier practice cycle (the cycle-C step set keeps steps the control solved before, which tilts it toward the control).

## Replication plan (27 Dec, after the user's steer: the claim is B)
**Claim.** Give Opus a decent open prover. Opus writes plans (ladders). The prover practises on the plan steps (expert iteration on its own verified proofs), and Opus re-plans the stuck steps. Together they prove theorems that neither Opus nor the untrained prover could. The gain comes *from the training*, so the trained arm must beat the frozen arm at equal samples, and it must do so **repeatedly, on independent problem sets**.

**Protocol (identical for each set).**
1. Targets: theorems that Opus fails in 2 rounds (region-only context; `high` effort for new sets).
2. Opus writes ladders (≤ 2 calls each).
3. Cycle 0: the frozen prover, 16 samples per step.
4. Cycles 1..K: the trained prover (its own proofs so far, accumulated across sets) vs the frozen prover (16 more samples), on the same steps. Between cycles teach2 splits stuck steps of near-complete ladders.
5. Assembly **per arm**. Headline: whole theorems proved by the trained arm vs the frozen arm, plus Opus $ per theorem proved.

**Sets.**

| set | problems | targets | Opus cost |
|---|---|---|---|
| S1 `det1` | Determinant files 15–28 | 163 | finishing; Opus alone already had 5 calls/theorem there (2 rounds + 3 library arms) vs the system's ~1.7, so the equal-budget control is done |
| S2 `det2` | Determinant files 1–14, baseline exists | 115 | ~$40 |
| S3 `der1` | Derivatives (analysis), first 10 files | 286 tasks | ~$130 |
| S4 `con1` | Congruences (number theory), first 15 files | 292 tasks | ~$130 |

**Free controls (GPU only).**
- Retrieval instead of training: the frozen prover with its own nearest past proofs as examples.
- A second open prover, so the result is not specific to DeepSeek-Prover-V2-7B.
- Carry-over: the S1-trained prover on S2–S4 cycle 0.

**Compute.** wsp3 relaunched with 2 H100s (base model served as `bpbase3` on 8307; Lean project unpacked on its root disk, `/scratch/lean` → `~/lean_root`).
- 27 Dec: deleted wsp3 /scratch/bp/fill/{fh,fsh,fw} (old fill-sleep model weights, 39 GB; results logged, data kept) to make room for the global helpers.
- **27 Dec ~22:00, CPU overload (mine).** Each Lean check ran ~100 threads: `LEAN_NUM_THREADS` is ignored by `lake env lean`. wsp, wsp2 and wsp3 share one node (rh-h100-11), so ~50 checks were ~5,000 threads, node load ~3,800. det1 cycle 2 crawled for 9 h, and wsp briefly stopped answering.
  - Fix: `lean -j $LEAN_THREADS` (default 2) and ≤ 24 slots per host. Load is now ~110, ~10 threads per check.
  - All jobs stopped (orphaned remote `lean` killed) and relaunched by `scripts/replicate2.sh`, which resumes every stage.
  - rhbuild was idle (its dependency-cone job finished at 06:25: 1,478,243 constants in the cone; 823,015 of the development's 1,205,757 declarations are used by the main theorems; output `~/depcone_all.tsv` on rhbuild) and has been stopped.

**2026-12-28: consolidated into `STATE.md`** (results, infrastructure, next steps, bug list). Continue from there.
