# STATE — teacher–apprentice replication (checkpoint 2026-12-29 12:40 EST)

This is the single source of truth for the active work. The running log with every detail is `LEAP.md` (same folder).
`docs/RESUME.md` and `scripts/resume.sh` describe the **older** experiments (H12/H13, skills models). **Do not run resume.sh**: it would relaunch obsolete jobs.

## −1. RESUME HERE (31 Dec 2026, 07:00 EST)
- **Read `MORNING_2026-12-31.md` and ALL_RESULTS #33–#37 first.** Overnight: v3 finished (2/38 solved, only t28 beyond Opus alone at equal tokens); the Opus self-coach control solved t28 3/3 without the prover (#35); the hunt found one step-level lemma beyond Opus (0/24, also with the plan) that only the trained prover proves (0/512 untrained vs 24/128) (#36); nothing on 1,538 outside benchmark statements (#37).
- Nothing is running (Track A's last screen and follow loops end by 07:20). Budget: experiments $1,488.55 of the $1,638.55 cap, including ledger corrections for calls killed by the MCP hang (fixed: `--strict-mcp-config` in `bpwake.opus`).
- Next steps need the user's decision (MORNING §7): make Opus-token efficiency the paper's main claim; optionally test the learned search idiom with a fair Opus control; or a stronger small model.

## −1-old. (30 Dec 2026, 12:35 EST)
**New session? Read `HANDOFF.md` (same folder) first**: setup, minicloud, servers, watchers, gotchas, and the plan.

**LIVE STATE (30 Dec, 12:35 EST; supersedes everything below).** Before any summary, re-read `ALL_RESULTS.md` (same folder; the cumulative results ledger).
- **Adaptive protocol v2 RUNNING (pre-registered: `PREREG_ADAPT2.md`).** Code `scripts/analysis/adaptive2.py`; driver `scripts/adaptive2_run.sh main 1 4` (launched 12:26, pid in `runs/bp/adapt2/main/logs/`); watcher `scripts/watch_adapt2.sh main PID`; state `runs/bp/adapt2/main/`.
  - Fixed test set: 48 whole theorems Opus failed in 4 attempts that the fixed pipeline did not solve (12 per set), 66 open ladder steps.
  - Arms on the same theorems: P (protocol + bpc3), S (protocol + per-theorem specialist reset from bpc3 every round), F (fixed plan, matched attempts), O (Opus alone, 4 more attempts = 8 in total; `logs/opusalone.log`, Lean on rhbuild).
  - Hosts: coach + solve Lean on wsp2; P on wsp5; S on wsp6 (specialists on :8340-8343 = wsp6 GPUs 0, 1, 3, 4; training on GPUs 5, 7); F on wsp3 + wsp.
  - After the run: `audit`, `barb`, `noexplore`, `report` modes (see the docstring). Results go to `ALL_RESULTS.md` first.
- Opus: user approved ~$200 more (cap $1238.55). Experiments $1010 at launch.

**LIVE STATE (30 Dec, 06:15 EST; supersedes everything below). Overnight results in plain words: `MORNING_2026-12-30.md` (same folder).**
- **Adaptive practice protocol, first full run** (`scripts/analysis/adaptive.py`, driver `scripts/adaptive_run.sh NAME FROM TO`, state `runs/bp/adapt/tonight/`): 40 never-solved, Opus-stuck single-open-step targets; 4 coaching rounds plus 1 practice-only round. Solved: C (adaptive lemmas, untrained prover) 7, A (adaptive + LoRA on own proofs) 3, B (frozen round-1 lemmas + LoRA) 2, E (same attempts on the target) 0. All 12 solves pass the strict audit (real prefix, `#print axioms` clean). Against Opus: 3 of 7 (t2, t21, t38) are beyond Opus alone with 6 attempts (bar A6); 4 fall to 4 more attempts; all 7 fall to Opus proving the plan's lemmas (bar B). **Always read `ALL_RESULTS.md` first:** across all experiments, bar A is passed repeatedly (12/24 system theorems beyond 8 Opus rounds), and bar B rarely (1/24 theorems, 2 stuck steps). Training made the prover narrower on hard items (round 5: 7 to 0 lemmas for untrained, p = 0.02). The coach rewrites plans instead of splitting the blocking lemma (blocking lemmas per target flat at ~1.7).
- **Long sessions** (`session_pilot.py`, `session_analysis.py`): retrying in context beats offloading without feedback, 37:8 on later first tries (406 paired steps). Side branch + 4-line lesson ≥ retry (17:9, p = 0.17), with a third less main context, but 35% more cost.
- **Next (proposed, to discuss with the user):** (1) a tree-search coach that keeps proved lemmas and recursively splits only the blocking lemma; (2) an "Opus coaches itself" control; (3) adapter recipe with replay/diversity, or no training; (4) stronger "beyond Opus" target bar (≥ 6 attempts, fresh conversations) before selecting targets; (5) lessons into the small prover vs Opus's notes.
- **Infra lessons (in LEAP):** never start a second `tun.sh` loop for a port (it hammers the minic gateway, which then rate-limits every ssh); the driver reads adapters from the server's model list and aborts instead of falling back.
- Opus: experiments $1002+ of the $1018.55 cap (the user's $200 for the night ≈ spent); total incl. chat ~$1150. **Ask the user before any further Opus spend.**

**LIVE STATE (29 Dec, 16:30 EST; supersedes the "Running at checkpoint" and "Next steps" paragraphs below).**
- **E8 final:** 1 of 24 system theorems is beyond every Opus control (der1 `coe_sqrtNegDInE`, proved by the frozen and retrieval arms). Opus alone with ≤ 8 rounds gets 12/24; Opus proving its own ladder gets 21/24; together 23/24. All 28 Opus control successes pass the strict audit (`audit_system.py RUN --beyond`, arms opus8 / opusL in `audit_system.jsonl`). So decomposition is what extends Opus; the apprentice has not yet been shown to add capability beyond Opus.
- **E7 after round 3** (`finish.py RUN --upto 3`, done 12:42, 49 new Opus step calls): pipeline totals with finishing: trained 26 + 20 = 46, frozen 17 + 29 = 46, retrieval 17 + 28 = 45.
- **Pool for the pivot** (`scripts/analysis/stuck_pool.py` → `runs/bp/stuck_pool.jsonl`): 238 Opus-stuck steps (det1 81, det2 68, der1 41, con1 48), 161 stuck ladders (124 with a single step left), 195 of the 238 have a teach2 sub-ladder; 9 were ever proved by an apprentice arm.
- **P1 running (relaunched 15:50 after an ssh storm, see LEAP)** — every protocol gets 128 fresh samples on each of the 238 stuck steps (`scripts/analysis/stuck_practice.py`; launcher `scripts/p1_launch.sh TAG N "MODELS" [args]` = 10 stable-hash shards over wsp5 / wsp6 / wsp / wsp2 / wsp3 / rhbuild; queue `scripts/p1_queue2.sh` (log `runs/bp/p1/logs/queue2.log`); watcher `scripts/p1_watch.sh STALL MAX TAGS` (also alerts on ssh storms); output `runs/bp/p1/TAG.jsonl`, candidates in `runs/bp/p1/cands/`, logs `runs/bp/p1/logs/`). Progress: `scripts/analysis/p1_status.py`. Analysis: `stuck_practice.py --compare A B` (paired), `p1_curves.py TAGS` (expected steps cracked vs k; populations are scored post hoc from members run alone: k/K samples per member). Lineage `bpc1_128`/`bpc2_128` queued by `/tmp/pc/lineage_queue.sh` (bpc1 served on wsp6 GPU7 :8337).
  - 16:30 snapshot: bpc3 237/238 steps done, 9 cracked (2 never proved before); retry 227 done, 6 cracked (3 new); spder 5/41 (2 new); spdet 3/124 (1 new); bpc3s1 1 new; the others are early.
- **P2:** `scripts/p2_chain.sh` = assemble (`p2_assemble.py` with all P1 tags) → strict audit (`audit_system.py RUN --p2`) → controls (`p2_controls.py`, cheapest-decisive first: (b) Opus 4 more rounds per stuck step → (c) Opus on the teach2 sub-ladder → (a) Opus alone) → `p2_controls.py --report`. Lean on wsp2 with BP_SLOTS=28 (slots 24–27 reserved). **First theorem (der1 `exists_functional_equation_exponentSeries`): NOT beyond Opus** (decided 20:10 by `p2_opus_ladder.py`: Opus proves its 8 untried steps first try; its own ladder assembles). Second (der1 `taylorAtZero_prod_comp_mul`): NOT beyond Opus (same check, 4 untried steps proved first try). Step-level controls for every cracked stuck step: `scripts/analysis/step_controls.py` (`--report` = per-protocol cracked vs cracked-beyond-Opus).
  - `retry128` base prover (:8320–:8322 wsp5, :8333 wsp6; helper on rhbuild), `bpc3_128` (:8325 :8308 :8301), `goedel128` Goedel-Prover-V2-8B (:8330 :8331 wsp6, max 16k tokens), specialists on their own area `spdet128` (:8305), `spder128` (:8306), `spcon128` (:8307).
  - Queued: `bpc3s1_128` (:8324), `bpc3s2_128` (:8327) seed replicas; `ttt_v0` (bpc3 + one LoRA adapter per file, wsp6 GPU2 :8332, `--adapter-by-file`) and its in-context control `icl_v0` (bpc3 + the 4 most similar local proofs, `--icl runs/bp/ttt/v0/icl.jsonl`).
  - TTT v0 data: `scripts/analysis/ttt_data.py v0` (43 files, 5704 local verified proofs from all arms; never a stuck step's proof or a same-statement twin); adapters by `scripts/remote/train_ttt.py` (r16, 4 epochs, on bpc3) on wsp6 GPU4–7; served by `scripts/remote/serve_ttt.sh`.
  - P2 ready: `scripts/analysis/p2_assemble.py TAGS` (stuck ladders whose stuck steps are all cracked) → `runs/bp/p2/assembled.jsonl`; strict audit `audit_system.py RUN --p2`. First new crack: det1 `inner_lowerChainAtLevel_step6` (bpc3, 1/128); its ladder still needs step7.
- **Step controls + context framing (17:30):** of 12 cracked stuck steps, Opus gets 10 with 4 more rounds (≈ 25k output tokens, $0.72 each); 2 survive (both also cracked by the base prover). User: the point of practice is keeping Opus's context clean in long-horizon work, so measure Opus tokens/context (`opus_task` returns per-round `use`). **Long-session test** (`scripts/analysis/session_pilot.py`, output `runs/bp/session/`, `--report`; launcher `scripts/session_run.sh`): retry-in-context vs offload vs offload-with-helper-proof in one Opus conversation. Pilot (1 file): same steps proved, context 130k vs 35k, cost $3.40 vs $2.13, no sign that clutter hurts later steps. **Full run done (18:45, 5 files, 130 steps):** offload + helper proof proves as many steps as retry (101 vs 103) with 44% fewer Opus calls, half the output, 61% less final context, 56% lower cost; clutter did not hurt (retry helps later first tries, 9 : 3 vs offload + proof, p = 0.15). Details in LEAP. **`claude -p` total_cost_usd is cumulative over resumed/forked sessions: log own cost.** Opus spend after the ledger fix: experiments $786, total $901 (18:00).
- **P1 verdict (18:55; CORRECTED 19:20, see LEAP "CORRECTIONS"): practice makes reachable stuck steps near-certain, but without new help from Opus it does not get the small prover past its limit on never-solved steps; P2 theorems: both not beyond Opus (decided 20:10)** (`p1_curves.py TAGS --new-only`: base 3, bpc3 2, seeds 1–2, ICL 1, TTT 0, Goedel 0 of 224 at 128 samples). Low-k advantage of practised models = reproducing steps proved during the practice rounds. Lineage `bpc1_128`/`bpc2_128` running (watcher on them).
- **NEXT (the user, 20:15): design and test the adaptive practice protocol**, where Opus steers what the small prover practises round by round. The user calls it the main contribution. Draft design: HANDOFF §2 P4. Pilot on ~5 targets, then ~50; ask the user for an Opus budget first (total ~$941 now).
- **Hosts (all DEDICATED; never spot — user):** wsp5 8×H100 (rh-h100-07; **GPU3 thermally throttled, do not use**), wsp6 8×H100 (rh-h100-06, dedicated since 13:20; ~ survives a move, /scratch does not: re-run `/tmp/pc/setup_wsp6.sh`), wsp/wsp2/wsp3 (rh-h100-11), rhbuild = CPU workspace (rh-cpu-04, shared node) used as an extra Lean host (BP_SLOTS 32). The minic portal rate-limits new ssh connections: poll gently.
- Population models: `/scratch/bp/run/pop/{bpc3s1,bpc3s2}` on wsp5, `spdet`, `spder` on wsp, `spcon` on wsp3 (archive to `~/data/bp_pop/` before deleting).
- Opus: experiments $771 of $900, total $880 (16:30). Ask the user for a number before total passes $1000.

**PIVOT (agreed with the user, 29 Dec).** The paper is now about *practice past the point where Opus is stuck*: decompose, then practise in weights (one apprentice or a population of apprentices with different biases), as a different axis of test-time scaling. The plan (P0–P3) is in `HANDOFF.md` §2.

**Where we are.** The clean replication is complete: rounds 0–3 on 4 sets, with independent trained / frozen / retrieval arms (`scripts/rounds_v2.sh 1 3` → `scripts/global_round2.sh`; log `/tmp/pc/logs/rounds_v2.log`, finished 10:04). Every table is regenerated by `bash scripts/paper_tables.sh 3` → `docs/self_extension/RESULTS.md`. Paper plan and claim status: `PAPER_PLAN.md`; draft skeleton: `paper_draft.md`.

**Main contribution (agreed with the user, 29 Dec).** The practice protocol lets an API-only model (Opus) prove theorems it cannot prove on its own, even with retries. Opus finishing the last steps is part of the method; the point is capability, not cost. The training-specific part (trained > equal-sample frozen) is the evidence that the gain comes from practice.

**Results (strict audit; 479 targets that Opus failed in 2 rounds):**

| arm | r0 | r1 | r2 | r3 |
|---|---|---|---|---|
| trained (practice into weights) | 8 | 19 | 22 | 23 |
| retrieval (same proofs in the prompt) | 8 | 15 | 19 | 20 |
| frozen (same samples, no memory) | 8 | 13 | 13 | 17 |

- **Whole theorems, paired.** Trained vs frozen 7:1 (p = 0.07); pipeline counts 26/17/20, 10:1 (p = 0.01).
- **Steps after round 3, all 3844, paired.** Trained vs frozen 185:80 (p = 1e-10); retrieval vs frozen 173:96 (p = 3e-6); trained vs retrieval 138:110 (p = 0.09).
- **Beyond Opus.** The system proved 24 theorems (strict). E2 (Opus alone, 2 more rounds) was run on 22 of them; Opus solved 5. The trained arm has 16 theorems confirmed beyond 4 Opus rounds, plus 2 not yet checked; 6 of the 16 need no training (round 0).
- **E6.** Opus proves 72/120 (60%) of random hard steps.
- **E7 (after round 1).** Opus finishing ladders with 1–2 steps left lifts trained 21→41, frozen 13→38, retrieval 15→41 (pipeline counts, ~390 Opus step calls per arm).
- **E4.** No transfer with the round-1 helper on 300 held-out theorems: 27 / 29 / 30.
- **Diversity (first look, main steps, equal samples).** The union of the 3 arms after 1 round (cycle 0 + 3 different ×16) proves 1159; frozen after 3 rounds (cycle 0 + same model 3 ×16) proves 1109; only-one-arm 91:41, p = 2e-5.

**Running at checkpoint:** E8 (`scripts/analysis/beyond_opus.py`, driver `/tmp/pc/beyond.sh`, logs `runs/bp/RUN/beyond.log`, output `RUN/beyond_opus.jsonl`). For each of the 24 system theorems it runs:
- (a) Opus alone, 4 more rounds (up to 8 in total);
- (b) Opus proves every step of the same ladder itself, then assembles.

Report with `python3 scripts/analysis/beyond_opus.py RUN --report` for RUN = det1 der1 con1. This decides the main claim:
- if most of the 16 survive, the claim stands;
- if Opus's own ladders recover them, the claim becomes "decomposition extends Opus; the apprentice makes it cheap".

E8 successes from (a) still need the strict audit; `audit_system.py` currently audits only system arms and `--opus-more`.

**Next steps, in order:**
1. Read the E8 report; strict-audit any (a) successes.
2. Not yet run: transfer with the final helper. `~/data/bp_clean/c3` exists; serve it on wsp5 GPU6/7, then run `transfer2.py NAME@PORT --tag bpc3t`.
3. Not yet run: E7 after round 3 (`finish.py RUN --upto 3`, roughly $40–60).
4. Opus budget: $722 of the $900 experiment cap spent before E8; check with `python3 scripts/opus_spend.py`.
5. The user's new direction (29 Dec): practice as a different kind of test-time scaling. When stuck, the system trains on its own scratch work rather than retrying in context, and perhaps trains SEVERAL apprentices with different biases. Candidate tests (not started):
   - (i) a population of K apprentices (different seeds, data subsets or base provers) vs one apprentice at equal samples;
   - (ii) per-problem practice: a LoRA trained only on one stuck theorem's local curriculum vs in-context retry with the same successes;
   - (iii) compute-scaling curves of steps solved vs samples + training GPU-hours, for sampling, retrieval, training and a population.
6. Follow-ups the user wants later: other domains, to see how far it generalizes.

**Infra at checkpoint:**
- wsp5 = 8×H100 on its own node (rh-h100-07); wsp, wsp2, wsp3 share node rh-h100-11. Helpers are archived in the bucket `~/data/bp_clean/c1..c3`.
- Servers at checkpoint:
  - bpc3 on wsp3 :8308, wsp2 :8301, wsp5 :8325; bpc2 still on wsp5 :8326/:8327 (free for the bpc3 transfer test);
  - frozen base on :8307, :8306, :8320, :8321;
  - retrieval base on :8305, :8322–:8324.
- Tunnels: `~/bin/tun.sh HOST PORT`.
- Watchers: `scripts/stall_watch.sh`, `scripts/health_watch.sh`, `scripts/watch_minic.sh`. Re-arm them after EVERY alert (see memory).
- Big data is gitignored and backed up to the bucket; prompt-free step records are `runs/bp/RUN/steps_slim.jsonl`.

## 0. READ FIRST (28 Dec, 17:00 EST): the checker accepted `sorry`, so every result in §2 is void until re-audited
- **Bug 11.** Lean v4.35 prints ``warning: declaration uses `sorry` `` (backticks). Every checker matched `'sorry'` (straight quotes): `bpwake.check`, `bpteach.assemble`, `bpteach.audit`, `subtree.py`, `check.py`. So a proof whose goal was closed by a tactic that silently admits it counted as proved. Tested on Lean: `apply?` (when it cannot finish), `stop` and `hint` admit with no error; `exact?` and `aesop?` fail loudly.
- **Second effect.** `check()` keeps only the 2 shortest passing candidates, and `apply?` stubs are the shortest. So some steps had a genuine proof among the 16 samples that was dropped. Re-checking stored proofs gives a lower bound only; contaminated steps must be **re-sampled**.
- **Reward hacking.** Text upper bound of ok records whose every stored proof has `apply?`/`stop`/`hint`: frozen prover c0 10–23%, c101 11–49%; trained helper det1 c1 29%, c2 53%; carry-over c300 40–46%. Expert iteration on the buggy checker taught the helper to write `apply?`. If all of them are fake, det1 c1 is 222 vs 221 and carry-over is a tie or a loss.
- **Fixed (28 Dec):** regex ``declaration uses [`']sorry[`']`` in all five places. New strict audit `scripts/analysis/audit_system.py`: whole theorems after the REAL file prefix, plus `#print axioms` (standard axioms only), statement unchanged, steps = Opus's ladder statements.
- **Bug 13 (same session).** In `check()`, an ssh failure during the "confirm alone" run marked the candidate *failed*, not INFRA. Real passes were lost and never retried. Fix: INFRA, unless the run died of memory.
- **Bug 14.** All Lean checks for a host shared ONE ssh control connection. sshd's MaxSessions (10) refused the rest. That caused most of the INFRA noise and, through bug 13, false failures. Fix: one connection per 4 slots (`bpwake._remote`); any ssh exit 255 is retried and logged to `/tmp/pc/logs/ssh255.log`.
- **Decision: re-run ALL step-level practice from scratch with the final checker** (GPU and Lean only, no Opus). Patching old records would have to undo three overlapping bugs.
  - The old records are `RUN/steps_old.jsonl` and `system*.old.jsonl`. The partial re-audit of the old records is `audit_old.jsonl`, for the reward-hacking analysis: resume with `bpteach.py RUN audit --steps-file steps_old.jsonl --audit-file audit_old.jsonl --system-file system.old.jsonl`.
  - Ladders, sub-ladders and Opus baselines are kept (Opus work, $), but re-checked by `scripts/analysis/audit_opus_ladders.py`. Result: all Opus baseline successes are genuine, and all ladders of det2, der1 and con1 re-validate (det1 still running). The `apply?` in Opus's text really finishes. Only the small prover exploited the bug.
- **Pipeline (running):**
  1. `scripts/clean_c0.sh`: cycle 0 with the base prover on 5 GPUs (main ladder steps, `--no-sub`; det1 in 2 shards by stable hash).
  2. `scripts/redo_clean.sh`: apply the audit verdicts (`fix_ladders_opus.py --apply --repair`), teach any new targets, cycle 0 for them, then `global_round.sh 1..3`.
- **Round design (`global_round.sh`):**
  - helpers `bpc$R` are trained only on clean proofs: wsp3 GPU1 :8308, plus a copy on wsp2 :8301 via the bucket `~/data/bp_clean` (which is also the archive);
  - frozen arm on :8307 + :8306; retrieval arm on :8305, now on all 4 sets;
  - independent arms; teach2 for steps stuck in any arm; pass 1 sharded, pass 2 unsharded; health checks that stop the round.
- **GPU map now:** wsp3 GPU0 :8307 bpbase3, GPU1 :8309 bpbase4 (temporary; replaced by the helper in round 1); wsp GPU0 :8305 bpfrozenw, GPU1 :8306 bpbase1; wsp2 :8301 bpbase2 (temporary; replaced by the helper copy). Tunnels: `~/bin/tun.sh HOST PORT`.
- **Reward hacking, exact** (`scripts/analysis/reward_hack.py`): fake share of claimed passes: frozen 8–20% (49% on hard leftovers); trained helper 25% → 50%; carry-over 33–42%. **Old results without the fakes, paired (`old_paired.py`): det1 round 1 236 vs 227 (p = 0.39); round 2 (hard leftovers) 51 vs 33 (p = 0.011), a real effect on hard steps; carry-over flat (184 vs 185, 180 vs 174, 175 vs 180); S1 whole 9 vs 4. These underestimate the trained arm. Transfer 67 vs 45 is unauditable (no proofs stored): re-run.**
- **Clean cycle 0 (done 28 Dec 21:56):** det1 358/952, det2 186/578, der1 180/496, con1 186/595 (35% overall).
- **Bug 15:** Lean itself can exit 255, so retry 255 only without Lean output. Remote `timeout -s KILL 1180` (killed ssh sessions had left remote checks running for hours). A timed-out candidate fails as "excessive time".
- **Monitoring:** `scripts/stall_watch.sh` (stage / stall / old-Lean wake-ups) in addition to `watch_minic.sh`. Relaunch both after every alert.
- **Transfer (67 vs 45) and carry-over** must be re-run with clean helpers; the old numbers are void.
- **Done so far:** old §4 step 1 (scripts are in `scripts/analysis/`); old §4 step 2 code fixes (see §5); invalid round-1 records deleted (`steps.jsonl.pre_g1fix`); wsp GPUs back (`minic resume wsp`). Idle GPUs are released after ~12 h. The watcher now also alerts on node-level available memory and load (wsp2's memory cap is only 198 GB).

- **14-hour plan to a draft-paper checkpoint (set 28 Dec 22:05, target 29 Dec ~12:00): see `PAPER_PLAN.md`.**
  - The round script is now `scripts/global_round2.sh` (driven by `scripts/rounds_v2.sh 1 3`, log `/tmp/pc/logs/rounds_v2.log`); `global_round.sh` and `redo_clean.sh` are superseded.
  - New 8-GPU workspace **wsp5** (node rh-h100-07, 160 CPUs, 1.6 TB): base servers `bpbase5g0..4` on :8320–8324 (frozen and retrieval arms), `bpbase5g6` :8326 (transfer base), GPU5 :8325 = helper copy, GPU7 :8327 = transfer helper. Lean for teach2, assembly, E2 and E4 runs on wsp5 (BP_SLOTS=56).
  - Arms per round: app = `bpc$R` on wsp3 :8308 + wsp2 :8301 + wsp5 :8325; frozen = :8307 :8306 :8320 :8321; retrieval = :8305 :8322 :8323 :8324.
  - E2 = `scripts/analysis/opus_alone_more.py` (`RUN/opus_more.jsonl`); E4 = `scripts/analysis/transfer2.py` (`runs/bp/transfer2/NAME.jsonl`); table = `scripts/analysis/headline.py`.

- **Bug 16 (29 Dec 01:20, speed only).** A batch of 16 candidates killed at the 1180 s cap was halved repeatedly, so the slow candidate was re-run log2(16) more times: up to ~2 h for one step (the con1 stragglers). `bpwake.check.split` now checks each candidate of a timed-out batch alone, in parallel; the outcome per candidate is unchanged.
- **Gotcha: never edit a running bash script in place.** `sed -i` makes a new inode (safe: the running bash keeps the old file), but Python's `open(p, "w")` rewrites the same inode, and a running bash then reads garbage at its next line. Round 1 runs from the pre-edit inode; rounds 2–3 read the new file.

- **Bug 17 (29 Dec 05:10): the retrieval arm was handed answers in round 2.** Its database (`data_R.jsonl`) holds the trained arm's verified proofs. From round 2 on, that includes proofs of steps the trained arm proved and the retrieval arm had not. BM25 then put the exact proof of the step being tried in the prompt: 123 of 179 round-2 retrieval successes, every one of them a success. Round 1 was clean (its database was the shared cycle-0 proofs; 0 such prompts).
  - Fix: `practice --retrieve` never retrieves a proof containing the step's own statement.
  - The 123 records were voided in place (`"ok":false`, listed in `RUN/void_leak.jsonl`) and re-practised with the fix as cycle 252. Analysis counts 25R as the retrieval arm's round R (`round_cmp.py`, `finish.py`; `headline.py` already takes 200–299); round 3 uses solved cycles `0,201..,251..`.

## 1. The claim (the user's framing, 27 Dec)
Only Anthropic can train Opus. But Opus can be given a decent open prover that it trains *itself*:
- Opus writes plans ("ladders": 3–10 `_stepN` lemmas plus an assembly proof, all checked by Lean);
- the prover practises the steps (expert iteration on its **own** verified proofs);
- Opus re-plans the steps that stay stuck (teach2: sub-ladders).

The claim: **training together, the setup proves theorems that could not be proved before**, repeatedly, on independent problem sets. The part that matters is B: *targeted practice on Opus's plans makes the system stronger*. "Opus + an untrained helper beats Opus" (A) is fine but not the point. The goal is paper-worthy evidence.

## 2. OLD results: VOID (made with the checker that accepted `sorry`, see §0; kept for the record)

**S1 (`runs/bp/det1`): New/Determinant files 15–28, 163 theorems Opus failed (2 rounds), 158 valid ladders.**
- Step level, trained helper vs frozen helper with 16 samples each on the same steps:
  - cycle 1: **313 vs 247** of 875 steps (only-trained 105, only-frozen 39, p < 0.001);
  - cycle 2: **103 vs 35** of 570 (fair set, steps neither solved before: 79 vs 13).
- Whole theorems: **trained arm 39 vs frozen arm 10** (only-trained 29, only-frozen 0).
  - **Caveat 1:** each cycle's step set was "unsolved by the trained arm", so the frozen arm never got further attempts on steps the trained arm solved early. It got ≤ the attempts an independent run would get. Needs a top-up (§4 step 5) before this number is final.
  - **Caveat 2:** the jump from 6 to 39 needs an audit of `det1/system.jsonl` (§4 step 6).
- At cycle 0 (untrained helper) there were 6 audited whole-theorem proofs. 3 of them no Opus setup ever solved (2 rounds + 3 one-call library arms = 5 Opus calls per theorem, against the system's ~1.7), which already serves as the equal-Opus-budget control for S1.

**Transfer to unseen files.** m1 (trained on S1 step proofs only) on whole theorems of Determinant files 1–14: **67/287 vs frozen 45/287** under identical conditions (only-m1 30, only-frozen 8, p ≈ 0.0005).

**Carry-over to new problem sets.** The helper trained on S1 only (`bpapp2` = det1 m2; cycle 300, counted in no arm) vs the frozen prover (cycle 0), 16 samples per step each:

| set | carry-over helper | frozen prover |
|---|---|---|
| S2 det2 (Determinant files 1–14) | **312/578 (54%)** | 216 (37%) |
| S3 der1 (Derivatives, analysis) | **269/496 (54%)** | 201 (41%) |
| S4 con1 (Congruences, number theory) | **302/594 (51%)** | 226 (38%) |

Skill from practice transfers across areas of mathematics.

**New problem sets: Opus baselines and ladders (all at `high` effort).**

| set | region | Opus solved | targets | valid ladders | whole theorems at cycle 0 (frozen) |
|---|---|---|---|---|---|
| S2 det2 | Determinant files 1–14 (det1 baseline reused) | — | 115 | 105 | 0 |
| S3 der1 | Derivatives, first 10 files | 203/286 | 83 | 80 | 4 |
| S4 con1 | Congruences, first 15 files | 174/292 | 118 | 107 | 3 |

**Round 1 of the global helper (`g1`, trained on 2,373 own proofs from all 4 sets) is INVALID** except the frozen arm.
- The Mac had no tunnel to wsp3:8308, so every trained-arm attempt got no output.
- The retrieval arm's server (wsp:8305) was dead because **wsp lost its GPUs** ("No devices were found").
- Both kinds of attempt were recorded as ordinary failures ("banned/none"), not INFRA.
- Frozen-arm records c101 (det2/der1/con1) and c103 (det1) are valid.

**Other.** The Opus-effort pilot found `medium` ladders as provable as `xhigh` at ~40% of the cost. Default is now `high` (`runs/opus_effort`; ~$0.20/call for planning, ~$0.34 for proving).

## 3. Infrastructure (older notes; the current GPU map and pipeline are in §0)
- **Workspaces (all on node rh-h100-11).**
  - wsp: **no GPUs** (lost); Lean works. Relaunch it (`minic stop wsp && minic launch wsp --gpus 2`) or work without its GPUs.
  - wsp2: 1 H100, serving `bpapp2` (det1 m2) on :8301.
  - wsp3: 2 H100s. GPU0 serves `bpbase3` (base prover) on :8307; GPU1 serves `bpg1` on :8308. Lean project at `/scratch/lean → ~/lean_root`.
  - rhbuild: stopped (its dependency-cone job finished; output `~/depcone_all.tsv` there).
  - swarm: not mine, leave it.
- **Tunnels (Mac):** `~/bin/tun.sh HOST PORT`, running for 8301 (wsp2), 8307 and 8308 (wsp3), and 8305/8306 (wsp, now dead). Check with `curl -s localhost:PORT/v1/models`.
- **Lean safety (all must stay).**
  - `bpwake.check` needs exit 0 or real errors; a dead batch is halved until the culprit is found.
  - Crash strings force a failure ("INTERNAL PANIC", "libc++abi").
  - `lean -j $LEAN_THREADS` (2): `LEAN_NUM_THREADS` is ignored, and ~100 threads per check overloaded the node.
  - `lean -M 16000`.
  - Watchdog `scripts/lean_watchdog.sh` on wsp/wsp2/wsp3: kills a check above 12 GB anonymous memory and marks it a memory hog. Restart it with `~/wd_restart.sh` on each host.
  - Per-host slot pools: `BP_SLOTS`, ≤ 24 per host.
  - **No `ulimit -d`** (it broke heavy files).
- **Resource watcher:** `bash scripts/watch_minic.sh 300 85 85` in the background (disk, memory, OOM). **Also check node load** (`/proc/loadavg`). The watcher exits on an alert, so restart it after acting.
- **Opus budget:** $1,000 granted 26 Dec; $900 hard cap for experiments in `runs/opus_budget.json`, ledger `runs/opus_ledger.jsonl`, report with `python3 scripts/opus_spend.py`. **Spent: $441 experiments + $17.5 chat = $459** (S3/S4 baselines $287, S2 ladders $49, teach2 $20, pilot $7). Remaining experiment budget: ~$459.
- **Code** (`proofcomp/rh/`): `bpteach.py` (teach / teach2 / practice / assemble `--arm app|frozen|retr` / data / audit / report; `--teach-file`, `--steps-file`, `--sample`, `--retrieve K --retrieve-data F`; `meta.json` per run for the region, files and lib), `bpwake.py` (checker, opus wrapper with ledger and effort, driver with `name@port` arms), `bptransfer.py`.
- **Arm cycle numbers:** app 0..99 (cycle 0 = frozen helper, shared); frozen control 100+c; retrieval 200+c; carry-over 300.
- **Scripts** (`scripts/`): `stage0.sh RUN`, `global_round.sh R RUNS...`, `replicate2.sh` (stage 0 + 3 global rounds), `effort_pilot.sh`, `opus_spend.py`, `lean_watchdog.sh`.
- **Analysis:** `/tmp/pc/miss/cycle_cmp.py C RUN` (step level, "all" and "fair"), `/tmp/pc/miss/whole_cmp.py RUN` (whole theorems per arm). **These live in /tmp: copy them into `scripts/analysis/` first.**
- **Shell gotcha:** the Mac shell is zsh, which does not word-split `$VAR`. Use `for p in $(pgrep ...)` directly. Never pkill a pattern that matches your own ssh command; use bracket patterns or script files.

## 4. OLD next steps (superseded by §0; steps 1 and 2 are done)
1. Copy `/tmp/pc/miss/{cycle_cmp,whole_cmp,effort_cmp}.py` and `/tmp/pc/{lean_watchdog,wd_restart}.sh` into `scripts/analysis/`. /tmp is not durable.
2. **Fix the code.**
   - `practice()`: if every prover output is empty or None, record `why="INFRA: no prover output"`, so the step is retried.
   - `global_round.sh`:
     - start `tun.sh wsp3.minic 8308` if missing, and **exit** if the helper is not reachable;
     - skip training if `bpg$R` is already served;
     - **independent arms**: the frozen control uses its own solved cycles (`0,101..100+c`) and the retrieval arm its own (`0,201..`);
     - run the retrieval arm only on det2/der1/con1;
     - abort if an arm has 0 proved of > 50 steps;
     - serve the retrieval base on a live GPU, e.g. replace `bpapp2` on wsp2:8301 with the base model (carry-over is done), or relaunch wsp.
3. **Delete the invalid round-1 records** from `steps.jsonl`, keeping a backup: det1 cycle 3 and 203; det2/der1/con1 cycles 1 and 201. Keep c101/c103.
4. Re-run round 1 (`g1` is already trained and served on wsp3:8308), then rounds 2–3, with `global_round.sh` on det1 det2 der1 con1.
5. **det1 frozen-arm top-up** (fixes caveat 1): `practice 102 --arm <base>@<port> --solved-cycles 0,101,102`, the same for 103, then `assemble --arm frozen` and `whole_cmp.py det1`.
6. **Audit det1's 39 whole-theorem proofs** (`bpteach.py det1 audit` handles the SYSTEM records with their imports). Also audit the der1/con1 system proofs.
7. **Headline table for the paper**, per set: targets, ladders, whole theorems after K rounds for the trained / frozen / retrieval arms, only-trained vs only-frozen (sign test), and Opus $ per theorem. Plus the transfer and carry-over results.
8. Optional, if budget remains: a second open prover (e.g. Goedel-Prover-V2-8B) for generality, and a public benchmark subset.
9. Keep LEAP.md, this file, `docs/research-log.md` and the vault note updated. Report to the user in plain, short language.

## 5. Bugs found and fixed in this session (for the methods section; do not reintroduce)
1. OOM-killed Lean counted as a pass. Fix: rc check.
2. teach2 parser filed a `_stepN` target as a step.
3. A doc comment left between the context and the ladder steps (double doc comment). Fix: `bpteach.context` strips it.
4. The audit checked system proofs without imports.
5. `lean -M` does not bound memory, and `ulimit -d` breaks heavy files. Fix: watchdog.
6. Lean ignores `LEAN_NUM_THREADS`. Fix: `-j`.
7. Missing tunnel to a new server.
8. Dead servers (wsp GPUs lost) recorded as failures.
9. zsh word-splitting broke kill loops.
10. The frozen arm's step set was keyed on the trained arm's progress. Fix: independent arms (`global_round.sh`); teach2 `--arms` re-plans steps stuck for any arm.
11. **The `sorry` warning regex** (straight quotes vs Lean's backticks): `apply?`, `stop` and `hint` stubs counted as proofs, and the trained helper learned to write them. Fix: ``[`']sorry[`']``, a full re-audit, re-sampling and retraining (§0).
12. A dead server returned "" for every sample, which was recorded as a failure. Fix: `practice()` writes `INFRA: no prover output` (retried), checks that the server is up first, and aborts after 2×par empty replies in a row.
13. `check()` confirm-alone run: an ssh failure marked a real pass as *failed* (not INFRA). Fix: INFRA unless memory.
14. One ssh control connection per host vs sshd MaxSessions 10: "Session open refused". Fix: a connection per 4 Lean slots, retry on exit 255.
