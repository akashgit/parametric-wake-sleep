# HANDOFF — teacher–apprentice practice project (rewritten 30 Dec 2026, 18:15 EST)

**A new session reads, in order:** this §0 → `ALL_RESULTS.md` (every result so far, with the fixed definitions of "beyond Opus") → `STATE.md` §−1 (live numbers) → the pre-registration of whatever is running (`PREREG_ADAPT3.md`, else `PREREG_ADAPT2.md`). Sections 1–2 below are HISTORY (29 Dec plans); sections 3–7 are the infrastructure reference and still hold.

**Do NOT run `scripts/resume.sh` or follow `docs/RESUME.md`** (older H12/H13/skills experiments).

---

## 0. START HERE

### 0.1 Priorities (the user, 29–30 Dec)
1. **Main contribution = the adaptive practice protocol**: Opus coaches a small prover (DeepSeek-Prover-V2-7B; `bpc3` = the version practised in clean rounds 1–3), steering what it practises where it is stuck, so that together they prove theorems Opus cannot prove alone. Second theme: context offloading (Opus's context stays small because the prover does the retries).
2. **The test is ONLY on theorems that Opus definitively cannot prove: it failed 8 attempts with Lean feedback.** That set exists: `runs/bp/adapt2/main/definitive38.json` (38 theorems; md5 of sorted keys 4a3ddb5f72fdb068529c59e68de20afa). Never run the protocol on items that only survived fewer attempts. Never re-measure Opus on items already beyond that bar. If a new set is ever needed, run the Opus filter FIRST, then the protocol only on its survivors (the user, 30 Dec 18:00: "I don't want to hear the same excuse again").
3. **Fairness in every comparison.** Same theorems for every arm. Matched prover attempts between prover arms. Same information in prompts. Opus-alone gets at least the Opus dollars the protocol spent on that theorem before a solve counts as beyond Opus. Token and dollar accounting for every Opus call.
4. **Investment scaling, not retries.** Report solves against cumulative Opus dollars and tokens (the protocol vs Opus alone). The user's point: coaching + GPU practice should make Opus money go further than retries.
5. **Specialists are reset, not accumulated.** A per-theorem LoRA, retrained from `bpc3` every round on that theorem's prover proofs only. The user does not accept "untrained beats trained" as a conclusion: narrowing comes from accumulating, so reset.
6. **Opus reads the prover's exploration** (attempts, Lean errors, proved neighbours) and may prove a piece itself or re-route. This is part of the method.

### 0.2 Standing rules (the user; also in the memory files)
- Before any summary, re-read `ALL_RESULTS.md` and reconcile with ALL earlier results. Add new results there FIRST. Keep one fixed bar per claim and scope claims to it.
- Explain results in full: claim → setup and history → method → numbers → proven / not proven → decision. No internal codes.
- Paired tests on the same items for every comparison. Strict audit for every whole-theorem claim.
- Act without asking for research steps, but ask the user for a number before exceeding the Opus budget. Use high effort for Opus calls.
- Heavy compute runs on minicloud, never on the Mac. ALWAYS `--dedicated`, never spot. Clean up re-creatable data; big keepers go to `~/data`.
- Monitoring is a duty. Keep `watch_minic.sh` running, plus a per-run watcher and the health watcher. Re-arm every watcher right after it fires. Check by hand every 30 min while runs are live.
- Commit and push to `teacher-apprentice` at milestones. Keep STATE §−1, LEAP, PAPER_PLAN, `docs/research-log.md` and the vault note updated.

### 0.3 Where things are
| what | where |
|---|---|
| every result, bars A (Opus alone, N attempts) and B (Opus proves the same plan's pieces) | `docs/self_extension/ALL_RESULTS.md` |
| live state, history log, paper plan | `STATE.md` §−1, `LEAP.md`, `PAPER_PLAN.md` |
| protocol v2 code (modes: select coach practice solve data opusalone audit barb noexplore report) | `scripts/analysis/adaptive2.py` |
| v2 driver, watchers, one-shot status | `scripts/adaptive2_run.sh NAME FROM TO`, `scripts/watch_adapt2.sh NAME PID`, `scripts/watch_adapt2_health.sh NAME DRIVER_PID O_PID\|0`, `scripts/adapt2_status.sh` |
| v2 state | `runs/bp/adapt2/main/`: `targets.json` (48), `tree.json` (plan trees), `res.jsonl` (practice), `solved.jsonl`, `coach.jsonl` (with Opus usage per call), `prompts/` (coach prompts), `opusalone.jsonl` (O arm), `audit/barb/noexplore.jsonl` |
| per-theorem specialists | wsp6 `/scratch/bp/train_ttt.py`, `serve_ttt.sh GPU PORT DIR` (bpc3 + all adapters; request with model=`S{tid}_{R}`) |
| Opus spend | `python3 scripts/opus_spend.py`; cap in `runs/opus_budget.json` |
| v1 protocol (40 single steps, 29–30 Dec night) | `scripts/analysis/adaptive.py`, `runs/bp/adapt/tonight/`, `MORNING_2026-12-30.md` |

### 0.4 Live state (30 Dec, 18:15 EST)
- **v2 (pre-registered, `PREREG_ADAPT2.md`)** on 48 theorems that survived 4 Opus attempts. Round 4 of 4 is in practice and should end ~19:15.
  - After round 3: protocol 3/48 (general prover and specialist alike), fixed plan 1/48. Opus alone with 4 more attempts: **10/48**. All 3 protocol solves are among those 10, so v2's 48 were the wrong test set: 10 were not Opus-proof.
  - The 38 that survived all 8 Opus attempts = `definitive38.json`. On them the protocol has 0 after round 3; round 4 may add t28 (see below).
  - Diagnosis on the 38 (after the round-4 coach): 466 plan nodes, 71 proved by the prover. Coach item outcomes: 220 splits, 32 proved by Opus itself, 53 failures. 3 theorems (t15, t23, t29) got no valid split in any round. Trees reach depth 4.
  - Exploration control: Opus proves 23 of 25 items again WITHOUT the prover's exploration, so seeing the attempts rarely mattered at the item level.
- **Bug found (fix before reuse):** `check_item` computes an assembly's dependencies with the regex `(?<![\w.])NAME`, which misses namespace-qualified uses (`Ns.NAME`). The assembly is then stored with `deps: []`, treated as Opus's own proof, fails in the whole-file solve, and is dropped. It only ever loses solves (t5's round-1 split), never fakes them; the final compile and the audit stay sound.
- **Structural limit of v2:** ladder steps are fixed. The coach can split a stuck step but never replace it, so a false or wrong-route step blocks the theorem forever.
- **Budget:** cap $1438.55 (the user added $200 at 18:00 for the run on the 38). Experiments $1147 at 18:10.

### 0.5 Next: v3 on the 38 only (`PREREG_ADAPT3.md`, written before launch)
See the pre-registration for the fixed design: test set `definitive38.json`, continuing from v2's trees, a re-route option for the coach, the dependency fix, fair arms, and the matched-dollar Opus control on every solve.

## 1. HISTORY (29 Dec): the research question and where we were

**Setup.** Opus (API only, cannot be trained) is the *teacher*. For a Lean theorem it failed to prove, it writes a *ladder*: 3–10 lemmas `NAME_stepK` with `sorry` proofs, plus the proof of the theorem from them. DeepSeek-Prover-V2-7B is the *apprentice*.
- The apprentice practises the steps: 16 samples each, Lean-checked.
- It is LoRA-trained on its own verified proofs (expert iteration) and retries.
- Opus re-plans stuck steps as sub-ladders (`teach2`).
- A theorem is proved when every step is proved and Opus's assembly compiles.

**The clean replication is done.** Rounds 0–3 on 4 problem sets (479 targets Opus failed in 2 rounds), with three independent arms at equal samples:
- *trained*: the helper is retrained each round;
- *frozen*: the base prover;
- *retrieval*: the base prover with the 4 most similar verified proofs in the prompt.

Practice clearly beats equal-sample frozen at the step level (p = 1e-10). Whole theorems after round 3 (strict): trained 23, retrieval 20, frozen 17. Full numbers are in `STATE.md` §−1 and `RESULTS.md`.

**The decisive control (E8, `beyond_opus.py`).** Opus with up to 8 retries, OR Opus proving every step of its own ladder, also proves almost every theorem the system proved. At the 13:00 check: 0/12 det1 (7 still pending), 1/7 der1 (`coe_sqrtNegDInE` is beyond every Opus control), 0/5 con1. So far, what extends Opus is decomposition, not the apprentice.

**PIVOT (agreed with the user, 29 Dec).** The paper is about *practice as a different axis of test-time scaling*. There is a point where retries and in-context learning give up. Decompose the problem; then practise *with weights*: one apprentice, or a *group* of apprentices with different biases or specialisations. The aim is to get past steps where Opus itself is stuck. "With training we can": that is the claim to show.
- The capability claim, not cost: Opus doing finishing work is part of the method.
- The user allows a little more Opus budget if needed. Ask for a number before going past $1000 in total spend.

## 2. HISTORY (29 Dec plan; P4 became the main contribution, see §0)

**Pool of Opus-stuck steps.** These are steps where Opus failed with 2 rounds of Lean feedback (`opus_steps.jsonl`, `ok: false`, non-INFRA). Today there are 214 of 420 Opus-attempted steps (E6 random sample; E7 leftovers; E8 own-ladder steps). Only 7 of the 214 were proved by any apprentice arm so far (trained 6, frozen 3, retrieval 4). The goal is to raise this, with tests.

**P0. Grow the pool where it matters.** Run E7 after round 3 on the union of arms (`finish.py RUN --upto 3`): Opus attempts the 1–2 steps left in nearly-done ladders.
- Ladders whose ONLY unproved steps are Opus-stuck are *stuck ladders*: one cracked step = one theorem beyond Opus's own ladder.
- Cost about $40–60 (most of the steps are already cached).

**P1. Practice protocols on the Opus-stuck steps,** at EQUAL samples per step with paired tests. All of these are GPU and Lean only, no Opus.
- **(a) retry baselines:** the base prover with N samples (e.g. N = 64 or 128); also cite Opus's own 2–8 rounds.
- **(b) one practised apprentice:** `bpc3` (archived at `~/data/bp_clean/c3`).
- **(c) a population of K apprentices with different biases,** each with N/K samples. Options:
  - different seeds and data orders on the same data;
  - *specialists*, each trained on one area (Determinant, Derivatives, Congruences);
  - a second base prover (Goedel-Prover-V2 or Kimina-Prover; check that minic hosts can download from Hugging Face; only DeepSeek-Prover-V2-7B is on disk).

  Last night's data already hints this works: on main steps at equal samples, the union of the 3 arms after 1 round beats the same model after 3 rounds (91:41, p = 2e-5).
- **(d) per-problem practice (test-time training):** for each stuck step, build a local curriculum: its teach2 sub-ladder (or a new one from Opus), easier variants, and the apprentice's verified neighbours in the same ladder or file. Practise it, train a small LoRA on the successes (batch many problems per training run, e.g. per file), and retry the stuck step.
  - Compare against the in-context version: the same successes in the prompt.
  - Iterate a few rounds.
- **Metric:** Opus-stuck steps cracked, per protocol, at equal samples. Plot steps cracked against compute (samples + training GPU-hours) for retry, in-context, one apprentice and a population: the test-time scaling figure.

**P2. Theorem level.** Assemble every stuck ladder whose stuck steps got cracked, using the apprentice's and Opus's step proofs. Then run the E8 controls on each such theorem: Opus alone up to 8 rounds (Opus's own ladder already failed by construction), and the strict audit (`audit_system.py`; it needs a mode for these records). Each survivor is a theorem beyond Opus, the paper's headline.

**Status at the end of 29 Dec (details in STATE §−1 and LEAP).** P0–P2 are done. P1: practice makes reachable stuck steps near-certain, but without new help from Opus it does not get the small prover past its own limit on never-solved steps (base 3 vs practised 2 of 224 at 128 tries). P2: both assembled theorems turned out not to be beyond Opus (Opus proves all of their steps itself within 6 attempts). Long-session test: offloading failed steps to helpers and returning only their proofs matches retrying in Opus's context at 56% lower cost and 61% less context.

**P4. Adaptive practice protocol: THE MAIN CONTRIBUTION (the user, 29 Dec 20:15). Design and test it in the next session.** Opus acts as a coach. It watches where the small prover is stuck and keeps changing what it practises, round after round, so that it makes continuous progress: it adjusts the ladder. The protocol is the contribution: how do we design practice so that it really makes progress?
- **Loop**, per stuck target (a step or a theorem):
  1. The small prover practises on the current targets (N samples each); Lean checks; verified proofs go into its training data; LoRA update once per round, batched over many targets.
  2. Opus gets a SHORT progress report per target: pass rates, the best failed attempts with Lean's errors, and which sub-steps are solved. Use a short report, not the whole history, so Opus's context stays small (long-session result).
  3. Opus adjusts: split a failing step further; write easier warm-up variants; restate the step in a more provable form; or switch route (a different ladder). It can also drop targets that are solved or hopeless.
  4. Repeat for R rounds, or until the target is solved.
- **Arms** (same targets, equal GPU samples, Opus spend matched where possible):
  - adaptive + practice (the protocol);
  - static + practice: one Opus breakdown at the start, never changed (what the rounds did with teach2);
  - adaptive without training: the same Opus adjustments, but the small prover only samples. This isolates practice in weights from Opus's re-planning;
  - Opus alone with the same Opus budget (retries and its own ladders): the beyond-Opus control.
- **Targets:** about 40–60 of the 224 never-solved stuck steps, plus stuck theorems. Pilot on ~5 targets first.
- **Measures:** targets solved per round (progress curves); how deep in the ladder the small prover succeeds; Opus tokens and context; GPU-hours. Paired tests; strict audit and Opus-alone controls for every claimed success.
- **Watch-outs:**
  - Opus may make sub-lemmas so small that it is in effect proving the step itself. Check that Opus alone, with the same breakdown, cannot finish it.
  - Count transfer separately from reproducing proofs the prover was trained on.
  - "Opus-stuck" = 2 failed attempts is soft. Prefer targets that also survive 4 more Opus attempts.
- **Budget:** about $0.3–1 of Opus per target per round, so 50 targets × 4 rounds ≈ $60–200. Total spend at the end of 29 Dec is ~$941; ask the user for a number first.
- **Reuse:** teach2 (Opus sub-ladders), `bpteach.py` practice, `train_bp.py`, `stuck_practice.py`, `step_controls.py`, `session_pilot.py` (token logging; `claude -p` costs are cumulative over resumed sessions).

**P4 first run: DONE (30 Dec night).** Code: `scripts/analysis/adaptive.py` (modes select / coach / practice / copy / solve / data / opusctrl / audit / report), driver `scripts/adaptive_run.sh NAME FROM TO`, watcher `scripts/adaptive_watch.sh NAME STALL MAX`, analysis `scripts/analysis/adaptive_analysis.py NAME`. State: `runs/bp/adapt/tonight/`. A skip file `runs/bp/adapt/NAME/skip_coach_R` makes round R practice-only. Results and next design: `MORNING_2026-12-30.md` and PAPER_PLAN "First full test". Watch-outs that came true: the targets did not survive 4 more Opus attempts (4 of 7 solves), and Opus alone finishes the rest given the plan.

**P3 (later; the user wants it).** Other domains, to test generality.

**Rules that still hold.**
- Every comparison is paired on the same items with a sign test, per set and pooled (memory: claims-need-paired-evidence).
- Strict audit for every whole-theorem claim.
- Keep the notes updated: STATE §−1, LEAP, research-log + vault, PAPER_PLAN.

## 3. Infrastructure

### Machines (minicloud, CLI `minic` at `~/.local/bin/minic`)
- `minic workspaces` lists NAME / STATE / NODE / GPUS. Hosts are `NAME.minic` via `~/.config/minic/ssh_config` (proxy `minic ssh-proxy`).
  - **wsp** (GPU 0,1), **wsp2** (GPU 6), **wsp3** (GPU 2,3) share ONE node, rh-h100-11: 160 CPUs between them, though each container's `nproc` says 160.
  - **wsp5** = 8×H100 on its own node, rh-h100-07 (160 CPUs, 1.6 TB RAM), created 28 Dec.
  - **swarm** is not ours: leave it.
- **Idle GPUs are released after ~12 h** without GPU use: GPUS shows `idle`, and `nvidia-smi` says no devices. Fix with `minic resume NAME`, or `minic launch NAME --gpus N --class H100`. New workspace: `minic workspace create NAME`.
- Storage:
  - `/scratch` is node-local and fast; it is wiped if the workspace moves.
  - `~` is fixed size (250 G).
  - `~/data` is a shared rclone bucket, unlimited.
- **Bucket gotcha.** Other nodes see a new bucket file only after its upload and their directory-cache expiry (minutes). wsp5 lagged behind wsp3. Wait for the full size before copying (`global_round2.sh` does).

### Per-host layout (each GPU host)
- `/scratch/bp/`:
  - `models/DeepSeek-Prover-V2-7B`;
  - `serve_bp.sh GPU PORT NAME MODEL_DIR [UTIL]` (vLLM via `~/wsp/.venv`, log `serve_NAME.log`);
  - `train_bp.py BASE DATA OUT` (LoRA r64/alpha128, all projections, 3 epochs, lr 1e-4, batch size 4; merged; ~1 h for 3k examples on one H100);
  - `run/clean/cR` holds the helpers.
- Lean: `/scratch/lean/grh` (Lean v4.35 project, `lake env lean`), elan in `~/.elan`. A watchdog `scripts/lean_watchdog.sh` runs on each Lean host and kills a check above 20 GB.
  - On a fresh host, copy `lean_root`, elan, the venv and the model via `~/data/xfer/` tars (as done for wsp5), then start the watchdog.

### Servers (30 Dec: plain bpc3 on :8325 wsp5, :8308 wsp3, :8301 wsp2, :8332 and :8336 wsp6; per-theorem specialists on :8340–8343 = wsp6 GPUs 0, 1, 3, 4; wsp6 GPUs 5, 7 train specialists). Older table from 29 Dec:
| port (Mac tunnel) | host / GPU | model |
|---|---|---|
| 8308 | wsp3 GPU1 | bpc3 (trained helper, round 3) |
| 8301 | wsp2 GPU0 | bpc3 |
| 8325 | wsp5 GPU5 | bpc3 |
| 8326, 8327 | wsp5 GPU6/7 | bpc2 (free, e.g. for the bpc3 transfer test) |
| 8307, 8306, 8320, 8321 | wsp3 GPU0, wsp GPU1, wsp5 GPU0/1 | base prover (frozen arm) |
| 8305, 8322, 8323, 8324 | wsp GPU0, wsp5 GPU2/3/4 | base prover (retrieval arm) |

- **Tunnels.** `~/bin/tun.sh HOST PORT` (persistent `ssh -L`); start with `nohup ~/bin/tun.sh wsp5.minic 8320 &`.
- **Check servers.** `curl -s localhost:PORT/v1/models`.
- **Stop the server on GPU g.** Find the `vllm serve` process whose `/proc/PID/environ` has `CUDA_VISIBLE_DEVICES=g` (nvidia-smi shows worker PIDs, not the server).

### Running Lean checks (from the Mac)
- `proofcomp/rh/bpwake.py` / `subtree.py` run checks over ssh. Environment variables:
  - `LEAN_REMOTE=wsp5.minic` (the default is in `~/frontier-math/wake-sleep-state/lean_remote`);
  - `LEAN_THREADS=2`, which passes `lean -j 2`. ALWAYS set it: without `-j`, each check takes ~100 threads;
  - `LEAN_MEM=16000`;
  - `BP_SLOTS`.
- **`BP_SLOTS` is a GLOBAL per-host pool of file locks on the Mac** (`/tmp/pc/locks/bplean_HOST_i`), shared by all processes. A process with `BP_SLOTS=80` can use slots 56–79, which processes with 56 never take.
  - Usual values: wsp5 56 (80 for extra workers); wsp/wsp2/wsp3 24 each.
  - At 56 slots wsp5 was slot-bound at load ~100/160; with 80 it reached load ~138.
- One ssh ControlMaster per 4 slots (`/tmp/pc/ssh-%C-gN`), because sshd MaxSessions is 10.
- Remote checks run under `timeout -s KILL 1180`. A timed-out candidate fails as "excessive time"; a timed-out batch is re-checked per candidate in parallel.
- **`/tmp/pc` holds runtime state:** logs, locks, ssh sockets, and **`/tmp/pc/idx/common.py` (the BM25 used by retrieval)**. It is backed up in `~/frontier-math/wake-sleep-state/pc_backup/` (`idx`, `a` = script backups, `rounds_v2.log`). After a Mac reboot, restore: `mkdir -p /tmp/pc/logs /tmp/pc/locks && cp -r ~/frontier-math/wake-sleep-state/pc_backup/idx /tmp/pc/`.

### Opus
- `bpwake.opus()` calls `claude -p` at high effort and logs every call to `runs/opus_ledger.jsonl`, tagged by the `OPUS_TAG` env var.
- `python3 scripts/opus_spend.py` shows spend against the cap in `runs/opus_budget.json`. At 13:00: experiments $742 of the $900 cap, chat $70.
- Typical costs:
  - step attempt (2 rounds): ~$0.15/call;
  - ladder: ~$0.35–0.45/target;
  - Opus-alone round: ~$0.3–0.5.

## 4. Pipeline, scripts and data

### Round pipeline
`scripts/rounds_v2.sh FIRST LAST` runs `scripts/global_round2.sh R det1 det2 der1 con1` for each round. Per round:
1. Build data: the trained arm's verified proofs (`bpteach.py RUN data`), giving `runs/bp/clean/data_R.jsonl`.
2. Start the frozen and retrieval practice early (they don't need the helper).
3. Train `bpcR` on wsp3 GPU1 and serve it on :8308.
4. Copy it to the bucket `~/data/bp_clean/cR`, then serve it on wsp2 :8301 and wsp5 :8325.
5. Trained-arm practice: pass 1 sharded by a stable hash (`--shard i/k`), pass 2 unsharded.
6. `health`: arm_health plus the round errors file.
7. `teach2`: Opus re-plans steps stuck in any arm, in ladders with ≤ 2 steps left.
8. Sub-step practice.
9. Assemble per arm.
10. Strict audit, then `cycle_cmp` / `whole_cmp`.

`scripts/boost_app.sh R` adds reverse-order workers for the trained arm on wsp5 GPU6/7 (it was used in round 2).

### Cycle numbers (in `steps.jsonl`)
| arm | cycles |
|---|---|
| shared cycle 0 | 0 |
| trained | 1..99 |
| frozen | 101..199 |
| retrieval | 201..299; **25R = redo of round-R records voided by the leak (bug 17)** |
| carry-over (old) | 300 |

- The round-R cycle file is `runs/bp/clean/roundR_RUN.cyc`.
- **Analysis counts the FIRST non-INFRA attempt per (cycle, step)**: a rare duplicate attempt is ignored.

### Data per run (`runs/bp/RUN/`)
| file | contents |
|---|---|
| `tasks.json`, `meta.json` | targets |
| `teach.jsonl` | ladders (`ok`, `steps`, `assembly`) |
| `teach2.jsonl` | sub-ladders |
| `steps.jsonl` | every step attempt, with prompts (big, gitignored; bucket backup `~/data/backup/ws_runs_2026-12-29.tgz`) |
| `steps_slim.jsonl` | the same without prompts (committed) |
| `system.jsonl`, `system_frozen.jsonl`, `system_retr.jsonl` | assembled whole theorems per arm, with `round` (`% 50` for 25R) |
| `audit_system.jsonl` | strict audit (arms app/frozen/retr/opus2) |
| `opus.jsonl` | Opus baseline (2 rounds) |
| `opus_more.jsonl` | E2 |
| `opus_steps.jsonl` | Opus step attempts, a shared cache. E6 = records with no `src`; `src=finish` is E7; `src=beyond` is E8 |
| `finish_ARM_rR.jsonl` | E7 |
| `beyond_opus.jsonl` | E8 |
| `void_leak.jsonl` | records voided by bug 17 |

`runs/bp/transfer2/*.jsonl` holds E4.

### Analysis (`scripts/analysis/`)
| script | what it does |
|---|---|
| `headline.py [--strict]` | whole theorems per arm per round, pooled sign tests |
| `round_cmp.py R` | paired steps (main / sub / all) |
| `audit_system.py RUN [--opus-more]` | strict whole-theorem audit: real file prefix, `#print axioms`, unchanged statement, ladder statements, banned tokens |
| `opus_alone_more.py` | E2 |
| `opus_steps.py RUN [--compare]` | E6 |
| `finish.py RUN [--upto R] [--report]` | E7 |
| `beyond_opus.py RUN [--report]` | E8 |
| `transfer2.py NAME@PORT [--retrieve 4 --retrieve-data D --tag T]`, `--compare A B` | E4 |
| `reward_hack.py`, `old_paired.py` | E5 |
| `progress.py R` | live practice progress |
| `scripts/paper_tables.sh R` | writes every table to `docs/self_extension/RESULTS.md` |

`proofcomp/rh/bpteach.py` practice options: `--arm NAME@PORT`, `--n 16`, `--par 12`, `--solved-cycles`, `--shard i/k`, `--reverse`, `--steps-list FILE` (only these key/step pairs), `--retrieve K --retrieve-data D` (never returns the step's own proof), `--no-sub`, `--teach-file`, `--steps-file`.

## 5. Monitoring (a standing duty; the user has called out lapses twice)
- `bash scripts/watch_minic.sh 300 85 85 12 320`: disk / memory / OOM / node available memory / load alerts for every workspace.
- `bash scripts/stall_watch.sh STALL_MIN LOG`: exits on a new stage line, on a stall (no new records), or on a remote Lean older than 40 min.
- `bash scripts/health_watch.sh R MAX_MIN`: exits on round errors, on an arm with > 25% INFRA, or as a heartbeat with the progress table.
- **Every watcher exits once it fires. Re-arm it IMMEDIATELY after handling the alert.** On 29 Dec a watcher was not re-armed at 05:48, and nothing woke me until the user wrote at 11:57.
- Run them as background tasks; while anything is in flight, always keep one long heartbeat running as well.

## 6. Gotchas (each one cost hours)
1. **`sorry` regex.** Lean 4.35 prints ``declaration uses `sorry` `` with BACKTICKS. Match ``[`']sorry[`']``. `apply?`, `stop` and `hint` admit goals silently. Expert iteration on a checker that missed this learned to exploit it (fake share 25% → 50%).
2. **Never edit a running bash script in place.** bash reads it incrementally. Python `open(p, "w")` rewrites the same inode, so the running script reads garbage. Write `p.new` and `mv p.new p` (new inode, safe); `sed -i` also makes a new inode.
3. **zsh (the Mac shell) does not word-split `$VAR`**, so `E="env A=1"; $E cmd` fails. Put multi-command launches in a bash script file.
4. **`pkill -f PATTERN` or `pgrep -f` inside `ssh host '...'` matches its own bash -c command line.** A waiter that greps `pgrep -f name` matches itself. Use `pgrep -x`, or bracket tricks like `[n]ame`.
5. **Remote processes.** `ps etimes` is broken in the containers; use `lstart`. If the process has exited, `lstart` is empty and `date -d ""` gives midnight, which is a false "old" process. Skip empty values.
6. **ssh exit 255 can be Lean's own exit code.** Retry 255 only when Lean printed nothing. Killed ssh sessions used to leave remote leans running for hours, hence the remote `timeout`.
7. **Killing a practice process during a round** writes "exited" to `runs/bp/clean/roundR_errors`, and the round's `health` then aborts. Remove those lines right after a deliberate kill.
8. **Retrieval leak (bug 17).** A retrieval database built from another arm's proofs contains proofs of the very steps being tried. Exclude the step's own statement. Check any new memory or retrieval arm for this.
9. **Mac aliases:** `ls`, `diff -q` and others are aliased (delta, eza). Use `command ls`, `cmp`, `command diff`. Mac bash is 3.2.
10. **Cumulative logs** (`assemble_*.log`, `audit_system.log`) include old runs. Count from the jsonl files.
11. **Strict audit vs pipeline.** A few proofs compile against the elided prefix the models saw but not after the real file prefix. Report strict numbers and say so. Theorem names can end in `.` (from `.{u}`): strip it before `#print axioms`.
12. **minic rate limits** can empty the watcher's host list (it falls back to wsp wsp2 wsp3). The per-container memory % is misleading because the cap exceeds node RAM: watch node available memory and load.
13. **Duplicates.** Several processes on the same run and cycle can attempt one step twice. Practice dedupes steps finished meanwhile, and analysis counts the first attempt.
14. **Slow con1 steps.** Some candidates hit the 1180 s cap; per-candidate parallel re-checks keep a step under ~40 min.

## 7. Budget
- Opus cap: `runs/opus_budget.json`, experiments since 27 Dec 03:17Z. The cap is $1438.55 after the user's additions (+$200 on 30 Dec morning, +$200 on 30 Dec 18:00). Spend: `python3 scripts/opus_spend.py`.
- `bpwake.opus()` stops the whole process (exit 3) when the cap is reached. Plan runs so that the cap cannot cut a control short.
- Typical costs: coach call ~$0.25–0.5 per theorem per round (rises as plans grow); Opus-alone attempt ~$0.3 (rises with history); Opus piece proof ~$0.15–0.3.
- GPU time is free (dedicated hosts): prefer GPU-heavy, Opus-light designs.
