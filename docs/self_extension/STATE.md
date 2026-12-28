# STATE — teacher–apprentice replication (consolidated 2026-12-28 15:45 EST)

This is the single source of truth for the active work. The running log with every detail is `LEAP.md` (same folder).
`docs/RESUME.md` and `scripts/resume.sh` describe the **older** experiments (H12/H13, skills models). **Do not run resume.sh**: it would relaunch obsolete jobs.

## 1. The claim (the user's framing, 27 Dec)
Only Anthropic can train Opus. But Opus can be given a decent open prover that it trains *itself*:
- Opus writes plans ("ladders": 3–10 `_stepN` lemmas plus an assembly proof, all checked by Lean);
- the prover practises the steps (expert iteration on its **own** verified proofs);
- Opus re-plans the steps that stay stuck (teach2: sub-ladders).

The claim: **training together, the setup proves theorems that could not be proved before**, repeatedly, on independent problem sets. The part that matters is B: *targeted practice on Opus's plans makes the system stronger*. "Opus + an untrained helper beats Opus" (A) is fine but not the point. The goal is paper-worthy evidence.

## 2. Results so far (all with the fixed checker; caveats in bold)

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

## 3. Infrastructure (as of now; NOTHING is running)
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

## 4. Next steps (in order)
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
10. The frozen arm's step set was keyed on the trained arm's progress. Fix: independent arms.
