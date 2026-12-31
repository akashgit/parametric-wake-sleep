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

## 28 Dec, ~16:30 EST: bug 11, the checker accepted `sorry` (all results void until re-audited)
- **What.** Lean v4.35 prints ``warning: declaration uses `sorry` `` with backticks. All five checkers matched `'sorry'`, with straight quotes. A proof whose goal is closed by a tactic that silently admits it therefore counted as proved.
  - Tested on Lean: `apply?` admits when it cannot finish, and so do `stop` and `hint`, with no error. `exact?` and `aesop?` fail loudly.
- **How found.** The new strict whole-theorem audit (`scripts/analysis/audit_system.py`: real file prefix + `#print axioms`) showed `sorryAx` in our proof of `realSlice_zero_comp` but not in the original. Its step 2 was just `apply?`.
- **Reward hacking.** Text upper bound of ok records whose every stored proof has `apply?`/`stop`/`hint`:
  - frozen prover: c0 10–23%, c101 11–49%;
  - trained helper on det1: c1 29%, c2 53%;
  - carry-over helper (c300): 40–46%.

  Expert iteration on the buggy checker taught the helper to write `apply?`.
- **Lost real proofs.** `check()` keeps only the 2 shortest passes, and `apply?` stubs are the shortest. Some steps had real proofs that were discarded, so contaminated steps must be re-sampled, not just re-checked.
- **det1 whole theorems, strict audit:** trained arm 9 of 39 genuine, frozen arm 4 of 10.
- **Also found:** all Lean checks for a host shared ONE ssh control connection. sshd's MaxSessions (10) refused the rest ("Session open refused"), which showed up as INFRA. That is most of the INFRA noise in earlier cycles (det1 c2 had 418 INFRA records). Fix: one control connection per 4 Lean slots, and connection failures are retried.
- **Plan:** clean redo (STATE.md §0). Lean re-audit; drop and re-sample fake base-prover passes; void the trained-arm cycles (kept in `steps_contaminated.jsonl`); retrain helpers (`bpc1..3`) on clean data only; global rounds 1–3 with independent arms.
- **Two more checker bugs (same evening).**
  - (13) In `check()`, an ssh failure during the "confirm alone" run marked a real pass as *failed*, never retried.
  - (14) Every Lean check for a host went through ONE ssh control connection, and sshd allows 10 sessions per connection. The rest were refused, which is where most INFRA came from and, through 13, false failures.
  - Fixes: a control connection per 4 Lean slots, retry on ssh exit 255, and INFRA for a dead confirm run.
- **Decision: re-run all step-level practice from scratch with the final checker.** The old records are `steps_old.jsonl`. Ladders, sub-ladders and Opus baselines are kept: all were re-checked with the fixed checker (`audit_opus_ladders.py`), and **none** was fake. The `apply?` in Opus's text really finishes; only the small prover exploited the bug.
- **Clean cycle 0, first ~280 steps:** 31–38% proved, 0 INFRA. The old det1 c0 claimed 41%.
- **Lean audit of the old "suspicious" passes (running):** 12 of the first 14 confirmed fake, so the text upper bound is close to the truth.
- **Pipeline:**
  - `scripts/clean_c0.sh`: base prover on 5 GPUs.
  - `scripts/redo_clean.sh`: round-0 assembly, then `global_round.sh 1..3`, which trains clean helpers `bpc1..3`, runs independent trained / frozen / retrieval arms on all 4 sets, re-plans steps stuck in any arm, and assembles each arm.
- Headline table: `scripts/analysis/headline.py`.
- **22:10, reward hacking measured exactly** (`scripts/analysis/reward_hack.py`; all 794 suspicious old passes Lean-audited).
  - Fake share: frozen c0 10–20%; det1 frozen control 8–21%; frozen c101 on new sets 32–49%; trained helper det1 c1 25% → c2 50%; carry-over helper 33–42%.
  - **Old results without the fakes, paired on the same steps** (`old_paired.py`): det1 round 1 236 vs 227 (p = 0.39); **round 2, hard leftovers: 51 vs 33 (only-trained 32 vs 14, p = 0.011)**; carry-over 184 vs 185, 180 vs 174, 175 vs 180 (n.s.); S1 whole theorems 9 vs 4.
  - These underestimate the trained arm (stubs crowded out its real proofs, only 2 kept). Transfer (67 vs 45) is unauditable (no proofs stored).
  - **Reading:** a real practice effect on hard steps, none on the easy ones; the old sizes were inflated several-fold. (My first summary said "no practice effect": wrong, it ignored round 2. The user caught it.)
- **22:00, a 3-hour stall (my monitoring gap).** One con1 step's Lean check takes 15–34 min and Lean exits **255** on it. My retry-on-255 rule (which assumed only ssh exits 255) re-ran it 6× per call, and halving multiplied that. Fixes:
  - retry a 255 only if the output has no Lean diagnostics;
  - `timeout -s KILL 1180` on the remote `lean`: a killed ssh used to leave remote checks running for 4–5 h, and 5 such were found and killed;
  - a check killed by that timeout counts as a failure of the candidate ("excessive time"), not INFRA.
  - New `scripts/stall_watch.sh` wakes me on a new stage, 20 min without new records, or a remote Lean older than 40 min.
- **Clean cycle 0 done:** det1 358/952 (38%), det2 186/578 (32%), der1 180/496 (36%), con1 186/595 (31%).

## 28 Dec ~23:50: checkpoint plan and two framing-changing controls
- Clean rounds 1–3 running on 4 sets with independent trained / frozen / retrieval arms (`global_round2.sh`); plan in `PAPER_PLAN.md`.
- E2: Opus alone with 2 more rounds proves 11% of random targets (untrained system < 1%), with little overlap with the system's theorems.
- E6: Opus proves about 2 in 3 of the hard ladder steps at ~$0.15/call.
- So decomposition carries most of the value. The likely paper claim is cost: the apprentice does the step-level work for free, and practice should grow its share. E7 (`scripts/analysis/finish.py`) measures Opus work per theorem per arm.

## 29 Dec 04:30: clean round 1 results
- Strict whole theorems: trained 19, frozen 13, retrieval 15 (round 0: 8 each). Trained vs frozen: 6 proved only by trained, 0 only by frozen, p = 0.03.
- Steps: practice clearly helps (trained vs frozen, p = 0.0005). Weights ≈ text on steps already tried (trained vs retrieval, p = 0.54). On fresh sub-steps weights are ahead (59:40, p = 0.07).
- No transfer to direct whole-theorem proving on 300 held-out theorems: 27 / 29 / 30.
- Teacher finishing (E7) roughly doubles theorems in con1 cheaply. The cost story ("practice reduces Opus calls per theorem") is measured per arm.
- Round 2 started 02:59. Frozen and retrieval arms practise during helper training; extra trained-arm workers use free Lean slots.

## 29 Dec 12:40: checkpoint (rounds 1–3 done)
- Strict whole theorems after rounds 0–3: trained 8 → 19 → 22 → 23; retrieval 8 → 15 → 19 → 20; frozen 8 → 13 → 13 → 17.
- Steps after round 3: trained vs frozen 185:80 (p = 1e-10); trained vs retrieval 138:110 (p = 0.09).
- Bug 17: the retrieval leak in round 2, fixed (STATE §0).
- Agreed main claim: the protocol lets Opus prove what it can't alone, even with retries. E8 (`beyond_opus.py`) tests 8 Opus rounds and Opus proving its own ladder on all 24 system theorems.
- New direction from the user: practice as test-time scaling, i.e. training on scratch work instead of in-context retry, and populations of apprentices. Candidate tests are in STATE §−1.

## 29 Dec ~13:00 (Mac clock): E8 final, E7 after round 3, pivot P1 started
- **E8 final.** 1 of 24 system theorems beyond every Opus control (der1 `coe_sqrtNegDInE`). Opus alone ≤ 8 rounds 12/24, own ladder 21/24, either 23/24. det1: retries 1/12, own ladder 12/12. New `audit_system.py --beyond` (arms opus8, opusL): all 28 Opus control successes are genuine.
- **E7 after round 3.** 49 new Opus step calls (most steps were cached). With finishing, all arms reach 45–46 theorems (pipeline counts).
- **Pool.** `stuck_pool.py`: 238 Opus-stuck steps, 161 stuck ladders (124 single-step), 195 with a teach2 sub-ladder, 9 ever proved by an apprentice.
- **P1 runner** `stuck_practice.py`: fresh samples per stuck step (practice prompt), chunks of 16 Lean-checked, per-sample pass bits; a population = several model groups splitting n equally (`GROUP=SERVED@PORT`). Smoke test 4 steps × 16 OK. Launched `retry128` (base) and `bpc3_128` at n = 128 over 4 Lean hosts.
- **Population training** started: bpc3s1/bpc3s2 (seeds), spdet/spder/spcon (area specialists). `train_bp.py` got `--seed` (it was fixed at 0). Goedel-Prover-V2-8B found complete on wsp; also downloading to wsp5.
- Gotcha: `ssh host 'nohup ... &'` hangs on wsp/wsp3 even with redirects (the job does start): wrap in `timeout`. `stop_ports.sh` awk matched itself (gotcha 4): fixed with `!index($0, "awk")`.
- **13:40, wsp5 GPU3 is thermally throttled** (SM 345 MHz of 1980, 88 °C, reason 0x20 SW thermal slowdown). Its base server (:8323) ran ~6× slower and, through round-robin, slowed every retry128 step (retry at 78/238 when bpc3 was at 165). Restarted retry128 without :8323 (base on :8320–:8322 + wsp6 :8333) and stopped :8323. Check `nvidia-smi --query-gpu=clocks.sm,temperature.gpu,clocks_event_reasons.active` when a protocol lags. Do not put a server on wsp5 GPU3.
- wsp6 first came up on SPOT GPUs (forcing `--node` led there) and was reclaimed by another team within ~30 min; relaunched with `--dedicated` on rh-h100-06 (user: never spot). rhbuild (CPU workspace, rh-cpu-04, 140 visible CPUs shared with others) relaunched as an extra Lean host.
- Disk: the user asked not to keep re-creatable or archived data on the hosts. Deleted ~200 GB (alien lab models, void-era helpers g1/m3, copies of c1/c2/studied/m1/pmem already in the bucket); wsp3 /scratch 89% → 17%.
- **Slot starvation for Opus-driven checks.** p2_controls on wsp2 with BP_SLOTS=24 waited ~40 min per round because ten P1 protocols fill wsp2's 24 slots. Run Opus-driven jobs (controls, teach2) with BP_SLOTS = (protocol slots + 4), e.g. 28 on wsp2: slots 24–27 are then theirs alone.
- **First P2 theorem (14:05):** der1 `exists_functional_equation_exponentSeries` — Opus failed it alone (2 + 2 rounds); its only Opus-stuck ladder step (step1, E6) was cracked by bpc3 (1/128) and spder (3/128); the 10-step ladder assembles (P1 step + 9 apprentice steps) and passes the strict audit (arm p2). Controls running.
- **SSH storm, 14:20–15:40 (lost ~1 h of P1).** With ~10 protocols × 9 shards, new ssh sessions through the minic proxy hit its rate limit: 930 ssh failures in 10 min (`/tmp/pc/logs/ssh255.log`), sessions hanging ~700 s, so every Lean check stalled. Fixes: `subtree.py` ControlPersist 600 → 3600; `bpwake._remote` 8 slots per ControlMaster (was 4: half the masters); retries back off with jitter (10–30 s × attempt). Killed and relaunched P1 through `scripts/p1_queue2.sh` (10 shards; rhbuild added). `p1_watch.sh` now exits on >150 new ssh failures in ~10 min ("ALERT SSH STORM"). After the fix: ~15 failures per 10 min.
- **First P2 verdict (16:10): NOT beyond Opus.** Controls for der1 `exists_functional_equation_exponentSeries`: (a) Opus alone 8 rounds failed; (b) Opus with 4 more rounds of Lean feedback on the stuck step1 **proved it**; (c) Opus on the teach2 sub-ladder failed. So "Opus-stuck after 2 rounds" is soft: some stuck steps fall to a few more Opus rounds. Controls cost $9.3 for one theorem. `p2_controls.py` now runs cheapest-decisive first: (b) step retries → (c) sub-ladder only for steps that survive (b) → (a) Opus alone only if some step survives both. Chain script: `scripts/p2_chain.sh` (assemble with all P1 tags → strict audit → controls → report; Lean on wsp2 with BP_SLOTS=28).
- **Second P2 theorem (16:30):** der1 `taylorAtZero_prod_comp_mul` — its stuck step1 was cracked by retry128 (base prover, no practice); assembled (P1 + 4 apprentice + 1 Opus step); audit and controls running.
- **Second P2 verdict (16:44): NOT beyond Opus.** der1 `taylorAtZero_prod_comp_mul` passes the strict audit, but (b) Opus with 4 more rounds proves its stuck step1, so (c) and (a) were skipped (cost ≈ $1). P2 so far: 0 of 2. `step_controls.py` started on the other 10 cracked stuck steps (OPUS_TAG=step_controls).
- **Step-level controls (17:30), 12 cracked stuck steps** (`step_controls.py`, $7.2): Opus with 4 more rounds proves 10 (8 new + the 2 P2 steps). **2 survive** (der1 `jet_columnDetProd_subst_step8`, `exists_rescale_theta_eq_pow_mul_aeval_step6`; no teach2 sub-ladder, so (c) does not apply). Both were cracked by bpc3 and by the base prover (retry128), so practice was not needed for them. When Opus does get a stuck step, it needs on average 2.9 more rounds (≈ 5 in total), 25k output tokens and $0.72; on the 2 it never gets, it spends 51k output tokens for nothing. The apprentices use 0 Opus tokens.
- **User's framing (17:00):** the value of practice in weights is that the stuck-step mess (failed attempts, Lean errors, reasoning) stays out of Opus's context, which matters in long-horizon work. "Beyond Opus" is not the only bar; measure Opus tokens and context. `bpwake.opus_task` now returns per-round usage (`use`: context tokens read, output tokens, cost); `step_controls.py` stores rounds, usage and the failure history carried (chars).
- **Long-session pilot (17:45)** `scripts/analysis/session_pilot.py RUN FILE`: one real Opus conversation (`claude -p --resume`, high effort) works through a file's ladder steps in order. Arms forked from the same intro turn: *retry* (up to 4 rounds in context, failures stay) vs *offload* (one attempt, forked from the last clean state; a failure is dropped and goes to the apprentices). Logs context and output tokens per call and first-try success per step (paired). Pilot: der1 FrobeniusCongruence.lean, 21 steps (3 stuck), ~$25. `claude -p --resume ID [--fork-session]` works headless; prompt caching across calls is unreliable (one hit, one miss), so the budget assumes uncached calls. Rates fitted from the ledger: input ≈ $4.3/M, output ≈ $19.6/M; output dominates.
- **Gotcha: `claude -p` reports `total_cost_usd` CUMULATIVELY over a resumed (`--resume`) or forked (`--fork-session`) session's lineage.** The pilot's ledger first read $69.53; the true cost is $5.58 (each call's own cost = its total minus the parent session's total). Ledger entries fixed (backup `wake-sleep-state/opus_ledger.pre_sessionfix.jsonl`); `session_pilot.py` now logs own cost. Fresh `claude -p` calls (everything before this) are not affected. Prompt caching does work across resumed turns: a 130k-token context costs cents per turn.
- **Long-session pilot result (der1 FrobeniusCongruence, 21 steps, 3 stuck):** retry-in-context vs offload. Proved: 18 vs 18 (offload: 12 Opus + 6 helpers). Opus calls 33 vs 21; output 113k vs 82k tokens; context 130k vs 35k at the end (3.7×); cost $3.40 vs $2.13. First-try success on the 17 steps after the first retry burst: retry 13 vs offload 10 (discordant 4 vs 1), i.e. no sign that clutter hurts at 130k, and the retry context holds Opus's own proofs of earlier steps, which offload never shows. So a third arm, **offload_proof**, returns the helper's verified proof to the context (failures dropped).
- **Full long-session run (18:00)** `scripts/session_run.sh`: offload_proof on FrobeniusCongruence + all 3 arms on der1 TightFrames, der1 PrimeDecomposition, det1 ChainNorms, det1 TheoremForPartners (25-step sessions; step order frozen in `runs/bp/session/seq_*.json`); hard stop at experiments $870 (OPUS_STOP_AT) so the total stays < $1000.
- **Long-session result (18:45; 5 files, 130 steps, 25–29-step sessions, `session_pilot.py --report`; $30.6 for the full run):**

  | arm | Opus first try | proved (Opus + helper) | Opus calls | output tokens | context read | mean final context | cost |
  |---|---|---|---|---|---|---|---|
  | retry in context | 90 | 103 (103 + 0) | 231 | 511k | 21.0M | 134k | $17.63 |
  | offload (failure dropped) | 76 | 97 (76 + 21) | 130 | 356k | 5.5M | 55k | $10.40 |
  | offload + helper's proof | 84 | 101 (84 + 17) | 130 | 250k | 5.2M | 52k | $7.83 |

  Paired, on the 121 steps after the first retry burst: first-try success retry vs offload 15 : 2 discordant (p = 0.002); retry vs offload+proof 9 : 3 (p = 0.15). Steps proved retry vs offload+proof 7 : 5 (p = 0.77). **Clutter does not hurt at these lengths (final context ~134k, max 259k): the retry history helps later steps, mostly because it holds the proofs of earlier steps** (returning the helper's proof closes most of the gap; the rest may be Lean's error messages teaching Opus the local library). **Offload + proof proves the same number of steps with 44% fewer Opus calls, half the output tokens, 61% less final context and 56% lower cost.** Caveats: one step order per file, one run per arm, ≤ 29 steps; the regime the user worries about (contexts near the window, compaction) is 3–5× longer.
- **P1 main batch done (18:50): practice does not help on genuinely new Opus-stuck steps.** `p1_curves.py ... --new-only` (new flag: only the 224 stuck steps no apprentice arm proved in rounds 0–3, so no memorised training proof). Expected steps cracked at 128 samples: base prover (retry) 3.0, bpc3 2.0, seed replicas 1.0 / 2.0, in-context control 1.0, TTT v0 0, Goedel-V2-8B 0; populations at equal total samples: bpc3 family 2.0, base + bpc3 2.5. Per area: der1 base 3 / bpc3 1 / spder 2; det base 0 / bpc3 1 / spdet 1; con all 0. On all 233 common steps the practised models look far better at small k (k = 1: bpc3 3.8 vs base 0.6) but converge by k = 128 (9 vs 7, paired 4 : 2, p = 0.69). The low-k gap comes entirely from stuck steps the apprentices had already proved during the practice rounds (reproducing proofs they were trained on). The 2 steps that survive Opus's 4 extra rounds were also proved by the frozen base arm in the rounds. **Conclusion: the strong P1 claim (practice cracks what Opus cannot) is not supported at 128 samples; the broad claim (offloading saves Opus context and cost at equal results, session test) is.**
- **CORRECTIONS (19:20, after the user's review).**
  1. *"Practised = untrained on stuck steps" was wrong framing.* 9 vs 7 with p = 0.69 means the test is too small to tell them apart, not that they are equal. The untrained model is the same DeepSeek-Prover-V2-7B the practised one started from; Goedel was a separate, third model (not combined; weakest, possibly handicapped by our non-CoT prompt and 16k-token cap).
  2. *"The 9 previously proved stuck steps were in the practised prover's training data" was wrong.* Only 4 were training targets (`runs/bp/clean/data_3.jsonl`: rowColExchange step1, galOfPlaceInt step2, finiteImage step2, jet step8). Per step, practised vs untrained passes of 128: those 4: 125 vs 55, 124 vs 2, 119 vs 0, 106 vs 18; 3 steps solved during practice but not trained on: 6 vs 4, 6 vs 0, 3 vs 0; never-solved steps: 2 passes vs 4 in total.
  3. *"Both P2 theorems are not beyond Opus" was premature.* Opus never attempted most of their ladder steps (8 of 10 and 4 of 6; the small provers proved them). Opus fails both theorems directly (8 rounds; 4 rounds for the second) and proves the stuck step with 4 more rounds, but whether Opus could finish the rest of the ladder is untested. Status: undecided.
  4. *"Practice does not help" overreached.* Earlier evidence: on all 3,844 ladder steps, practised beats untrained 185 : 80 (p = 1e-10). Today: within the model's reach practice makes success near-certain; on steps nothing had ever solved, neither model succeeds. No Opus engagement on the stuck steps in this test (for 195 of 238, Opus had written one finer breakdown during the rounds). Correct reading: practice without new help from Opus does not lift the small prover past its own limit on brand-new hard steps.
- **Correction 5 (19:50): "Opus-stuck" = Opus failed 2 attempts in total** (first try + one corrected try after Lean's errors; `opus_task(..., 2)`), not "first try + 2 fixing rounds". The step controls add 4 more attempts in a fresh conversation (6 in total).
- **Deciding the P2 theorems (19:50):** `scripts/analysis/p2_opus_ladder.py`: Opus attempts every ladder step it never tried (2 attempts, then 4 more), then its own-proofs-only assembly. Lineage (earlier practised versions, 128 tries per stuck step): round-1 version 9 cracked, round-2 version 7 (nearly done).
- **P2 theorems decided (20:10): both NOT beyond Opus.** `p2_opus_ladder.py` ($1.49): Opus proved all 12 ladder steps it had never tried, each on its first attempt (8 for exists_functional_equation_exponentSeries, 4 for taylorAtZero_prod_comp_mul). With its stuck-step proofs from the step controls (≤ 6 attempts), Opus's own-proofs-only assemblies compile for both theorems (`runs/bp/p2/opus_ladder.jsonl`; step proofs pass the banned-token filter; the full axiom audit was not run, which matters only in the conservative direction). Beyond-Opus theorems from the stuck-step work: 0 of 2.
- **21:15: stopped the last 3 P1 workers** (wsp5 shard of bpc1_128, bpc2_128, ttt_v0). They had made no progress for 80 min on con1 `heckeAction_mul_norm_mul_eq_zero_step2` / `add_conjGal_mem_evenClasses_step1`, where every batch hits the 1180 s Lean cap and is then rechecked proof by proof. Every other protocol failed both steps 128/128, so leaving them out changes no paired comparison. Lesson: cap the time per step in `stuck_practice.py` (e.g. skip a step after 2 timed-out chunks).
- **Lineage on the stuck steps (21:25; 236 common steps, 128 tries each; training targets read from `runs/bp/clean/data_R.jsonl`).** Passes of 128 for untrained / after round 1 / round 2 / round 3:
  - galOfPlaceInt step2: 0 / **24** / 117 / 119 (in training data from round 2 only);
  - rowColExchange step1: 2 / **18** / 108 / 124 (in training data from round 2 only);
  - finiteImage step2: 55 / 124 / 121 / 125 and jet step8: 18 / 97 / 113 / 106 (in training data from round 1);
  - steps solved in the practice rounds but never trained on: 4/2/3/6, 0/7/0/3, 0/0/1/6;
  - never-solved steps: at most 6 passes for any version (stdLevelIndex step1: 0/1/6/0), all noisy.
  This is the practice mechanism at work. The round-1 version already solves two stuck steps it was never trained on (24 and 18 of 128, against 0 and 2 for the untrained model). Their proofs then enter the training data, and from round 2 on they are near-certain. It stalls on steps no version solves even occasionally, and that is where the adaptive protocol (Opus changing the targets, HANDOFF §2 P4) should come in. Steps solved at least once: 7 / 9 / 7 / 9.
- **Adaptive practice protocol, first real test (29–30 Dec night; `scripts/analysis/adaptive.py`, driver `scripts/adaptive_run.sh NAME FROM TO`, watcher `scripts/adaptive_watch.sh`).** 40 targets: Opus-stuck steps no prover has ever solved, each the only open step of its ladder, spread over the 4 sets. Each round: Opus (the coach) sees, per target, which of its practice lemmas the prover has proved, how many of 32 attempts passed, and which lemmas block its current proof of the target. It then writes up to 6 new lemmas and a full proof of the target from them; the prover practises 32 attempts per lemma (newest 8 unproved lemmas + the target); a target counts as solved when Lean accepts the target from proved lemmas only; a LoRA adapter is trained on all proofs found so far. Arms: A = adaptive + training; B = round-1 curriculum frozen + training; C = adaptive curriculum, no training; E = the same number of attempts spent on the target directly. Afterwards: Opus alone on every target A solves.
  - *Pilot bug (fixed before the real run):* practice prompts listed every coach lemma, proved or not, as available, so the prover "proved" targets by citing an unproved restatement. Now a prompt may only cite lemmas that arm has already proved. The pilot (3 targets, 2 rounds) was rerun: 0 solved.
  - *Coach rules added after the pilot:* no restating the target (or a generalisation of it) as a lemma; every lemma used must be clearly easier than the target; concentrate on the lemmas blocking the current proof.
  - *Round 1 (23:31):* 1 of 40 solved: summable_smul_X_pow_mul_X_pow_step4, assembled from 2 coach lemmas the prover proved. A genuine proof, but an easy finiteness step; B and C share it because they are copies of A in round 1. Round 2 started 23:47.
- **Long sessions at ~90 steps (finished 00:00, 30 Dec; `scripts/session_long.sh`, $71; analysis `scripts/analysis/session_analysis.py runs/bp/session runs/bp/session_long`).** 3 files (ChainNorms 90 steps, TheoremForPartners 95, TightFrames 91), same 3 arms as the 25-step run. Per file: retry proves 68 / 76 / 68 steps with 165–171 Opus calls and $10.6–17.1, context growing to 256k–365k; offload proves 58–67 (Opus + helper) with 90–95 calls and $4.7–5.9, context 99k–278k. In TheoremForPartners the retry conversation was auto-compacted by Claude Code at 365k tokens (step 55 of 95; same session id, context dropped to 21k, the compaction call cost $0.41).
  **Pooled with the 25-step run (406 paired steps, 387 after the first retry burst):** first-try success, retry-only 37 vs offload-only 8 (sign test p < 0.0001); retry-only 33 vs offload+proof-only 9 (p = 0.0003). The retry advantage GROWS over the session (thirds: 7:3, 13:2, 17:3 vs offload) and survives the compaction (7:1 after it). **So at these lengths (up to 365k tokens) the retries in Opus's context are not clutter: they make Opus better on later steps.** Caveat that limits the conclusion: the offload arms never show Opus the Lean errors from its failed attempt (the attempt is cut from the conversation), so this compares "full transcript" with "no feedback at all"; it does not test whether a compact summary of the same knowledge would do as well.
- **Follow-up launched 00:20: the side arm** (`scripts/session_side.sh`, same 3 files and frozen step order, hard stop at experiments $990). Opus's retries, with Lean's errors, happen in a side branch forked from the clean main conversation; the main conversation gets back only the verified proof (if any) and Opus's own lesson note of at most 4 lines. Same number of attempts as retry, clean main context. If side ≈ retry on first-try success with a much smaller main context, the knowledge can be offloaded compactly; if side < retry, the full transcript itself matters.
- **Side-arm result (01:45, 30 Dec; `scripts/session_side.sh`, $53.2; report `runs/bp/session_long/report_side.txt`; pooled `session_analysis.py runs/bp/session_long`).** Same 3 files, frozen step order, 276 paired steps.

  | arm | Opus first try | Opus proved | Opus calls | output tokens | mean context per first attempt | max context | cost |
  |---|---|---|---|---|---|---|---|
  | retry in context | 188 | 212 | 504 | 824k | 164k | 256k–365k (one auto-compaction) | $39.49 |
  | side branch + lesson | 193 | 226 | 567 | 1,326k | 108k | 168k–231k | $53.12 |
  | offload (no feedback) | 169 | 179 (+ helper 188) | 276 | 394k | 89k | 99k–278k | $16.05 |

  Paired first-try success on later steps: side-only 17 vs retry-only 9 (p = 0.17; thirds 2:3, 7:2, 8:4); side vs offload 28 : 4 (p = 2e-5); side vs offload+proof 28 : 2. **So the benefit of retrying comes from the knowledge in the errors, and it can be returned compactly:** the proof plus Opus's own 4-line note keeps all of it (at least as good as the full transcript), while the main context stays about a third smaller and never reaches compaction. **Not cheaper:** side retries wrote twice the output per call (3.9k vs 2.0k tokens; first attempts 1.7k vs 1.3k), so the side arm cost 35% more than retry. Example notes: "`exact?`/`apply?` hit the 200000-heartbeat timeout, so don't use library search in this file"; "`ring_nf` succeeds without closing the goal, so inside `first` it silently wins; end every branch with `done`"; "`unfold entrySign` works but its definition is unknown; ask for it before any further attempt".
- **01:50: adaptive run, round 3 restarted.** At 01:22 the driver's adapter lookup (an ssh to wsp6) hit the minic gateway's rate limit ("Rate limit exceeded — slow down"), silently fell back to plain bpc3, so round-3 practice of A and B ran on the untrained model. Stopped everything, removed the 407 round-3 A/B records (backup `res.pre_r3fix.jsonl`), and restarted rounds 3–5. Fixes in `adaptive_run.sh`: the adapter is now read from the adapter server's model list on :8340 (no ssh), the round aborts if the previous round's adapter is not served, and every ssh to wsp6 is retried with backoff on exit 255. C and E round-3 records were kept (correct models; practice resumes).
- **Adaptive run after round 3 (02:50) and the Opus-alone control (04:00; `adaptive.py tonight opusctrl`, now covering targets solved by any arm, $4.91).** Solved by round 3: A 3 (t6, t2, t33), C 4 (t6, t2, t21, t33), B 1 (t6), E 0. A vs C on the identical practice items: round 2, 293 items, total passes 1960 vs 1940, A higher on 41 / C higher on 30 (p = 0.24), proved only by A 3 / only by C 6; round 3, 331 items, 2187 vs 2114, 51 / 40 (p = 0.29), 7 / 6. **Training adds nothing detectable on new items; the solves come from Opus's revised lemmas** (A and C share them; B, frozen at round 1, stays at 1; E, direct, at 0). C's extra target t21 came from a single lucky pass (1 of 32) on a lemma A missed.
  Opus alone on the 4 solved targets: it proves t6 and t33 directly (within 2 + 4 attempts). It fails t2 and t21 directly, but proves every lemma of the winning decomposition itself (4/4 and 2/2, 2 attempts each), and the same assembly then compiles. **So none of the 4 solves is beyond Opus: the decomposition is what unlocks t2 and t21, and the small prover did the lemma proofs that Opus could also do** (the prover's contribution is offloading that work to the GPU, not new capability).
- **04:05: round 5 coach skipped (budget).** Experiments at $998.72 of $1018.55; the coach cost has risen every round ($10.7, $9.9, $13.7, $15.4) because its reports grow, so round 5 (~$16) plus the Opus-alone control on new solves would pass the cap. Round 5 is now practice-only on the round-4 curriculum (A with adapter A_4); new switch `runs/bp/adapt/NAME/skip_coach_R` makes `coach` a no-op. The remaining ~$19 is kept for the Opus-alone control on round-4/5 solves.
- **04:41: a second infrastructure stall, with the same root cause, now found.** Each server restart in `adaptive_run.sh` started a new `tun.sh` loop whenever `curl` failed, and it always fails while the servers are restarting. A second loop cannot bind the port, so it retries through the minic gateway every 3 s forever; by round 4 there were 3 extra loops per port, which caused the gateway's rate limit (01:22, and again at 04:07, when round 4's training data never reached wsp6: the scp failed and the wait loop then exited immediately). Also, an orphaned `ssh -L` from a killed loop keeps holding its port. Fixes: start a loop only if none exists for the port (`pgrep -f "tun.sh wsp6.minic $p"`); one multiplexed connection (ControlMaster) for the driver's ssh and scp, with retries; abort if the copy fails. Rounds 4–5 rerun from the training step (no extra Opus cost).
- **Adaptive run final (05:50).** Solved by round 1/2/3/4/5: A 1/2/3/3/3; C 1/3/4/4/**7**; B 1/1/1/1/2; E 0 throughout. Round 5 was practice only (no coach); in it C finished t38 (directly), t14 and t19 (assembly r4), and B finished t21. Target level: only C 4, only A 0 (p = 0.125). Item level, only items neither arm proved earlier (`scripts/analysis/adaptive_analysis.py tonight`): round 4, 326 items, passes 2235 vs 2143, A higher 56 / C higher 38 (p = 0.08); round 5, 288 old hard items, passes 23 vs 41, proved only by C 7, only by A 0 (p = 0.02). A_4 final training loss 0.010 (931 pairs). **Reading: the trained adapter is sharper on easy items but narrower on hard ones; the untrained prover's fresh tries keep cracking blocking lemmas.** Blocking lemmas per open target (unproved lemmas in the coach's latest proof): 1.59 / 1.63 / 1.71 / 1.79 after rounds 1–4. The coach rewrites plans rather than splitting the blocker.
- **Strict audit of all 12 solved arm–target pairs: all pass** (`adaptive.py tonight audit` → `runs/bp/adapt/tonight/audit.jsonl`). Each was recompiled after the REAL file prefix (the development's own proofs), with only the ladder's earlier steps as `sorry`; statements unchanged; no banned token; `#print axioms` on every lemma and on the target. All depend only on propext / Classical.choice / Quot.sound, with no sorryAx anywhere, so the `apply?`/`exact?` uses really finished the proofs. (The first audit pass failed everything because of two bugs in the audit itself: namespaced names in the `#print axioms` output, and docstrings not stripped before comparing statements.)
- **Opus-alone control on all 7 solved targets (06:13; $10.20 in total).** t6, t33, t14, t19: Opus proves them directly within 2 + 4 attempts. t2, t21: Opus fails directly but proves the plan's lemmas (4/4, 2/2) and the same assembly compiles. t38 (solved "directly" by the untrained prover with 12 proved one-line lemmas in context): Opus fails directly (6 attempts), proves all 12 lemmas (2 attempts each), and the prover's short final proof (rewrite + simp with the lemmas) then compiles. `opusctrl` now also handles direct solves (the prover's final proof from the solved file is the assembly). **No solve is beyond Opus with the plan.**
- **CORRECTION 6 (07:00, 30 Dec, after the user's review): recency bias, and a shifting bar.** I reported "no solve is beyond Opus" from the adaptive run, judged by bar B (Opus proves the same plan's lemmas). The agreed main claim uses bar A (Opus alone, even with retries). By bar A, 3 of 7 adaptive solves are beyond 6 attempts, 12 of 24 system theorems are beyond 8 rounds (E8), and 2 of 12 stuck steps are beyond 6 attempts. Also, the adaptive targets were selected at bar A2 although stronger pools existed (141 E2 survivors: whole theorems that Opus failed in 4 rounds and the system had not solved; 136 of them with a valid ladder). New file `ALL_RESULTS.md` collates all 25 results with fixed definitions; every summary must be checked against it first (memory: no-recency-bias-results-ledger).
- **12:26, 30 Dec: adaptive protocol v2 launched (pre-registered in `PREREG_ADAPT2.md`; code `adaptive2.py`, driver `adaptive2_run.sh main 1 4`).** It follows the user's review of the morning:
  - one fixed test set: 48 whole theorems that Opus failed in 4 attempts, which the fixed pipeline did not solve (12 per set, 66 open ladder steps);
  - every arm runs on the same theorems: P (protocol + bpc3), S (protocol + a per-theorem specialist reset from bpc3 every round, trained only on that theorem's prover proofs), F (fixed plan with matched attempts), O (Opus alone, 4 more attempts = 8 in total);
  - the coach reads the prover's exploration (pass counts, failed attempts with Lean's errors, nearby proofs). For each blocking item it either proves it itself, or splits it into ≤ 4 lemmas plus a proof;
  - Opus dollars and tokens are logged per call for the cost curve, and GPU time from the logs.
  The headline bar is fixed in advance: beyond Opus = O fails with 8 attempts. Bar B and an exploration control are secondary. Smoke tests: one round-1 coach call ($0.27, a 2-lemma split); one practice and solve pass of P, S and F on a copy, deleted afterwards.

## 31 Dec 07:00: overnight hunt and breakdown control
- v3 final 2/38 (t28 beyond Opus alone at equal tokens; t11 not). Opus self-coach solves t28 3/3 without the prover (#35). Hunt: 1 step-level lemma beyond Opus (0/24 incl. plan) that only the trained prover proves (0/512 vs 24/128) (#36); 0 of 1,538 outside statements (#37). MCP hang fixed; ledger corrected. Report: MORNING_2026-12-31.md.
