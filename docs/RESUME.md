> **2026-12-29: the active work is the teacher–apprentice practice project.** Read `docs/self_extension/HANDOFF.md` first (setup, minicloud, watchers, gotchas, plan), then `docs/self_extension/STATE.md` §−1 (live state). Do NOT run `scripts/resume.sh`: it restarts the older H12/H13/skills experiments.

# RESUME — state of the parametric wake–sleep work (updated 2026-12-25 15:10 EST)

**Repo:** `~/frontier-math/wake-sleep` (https://github.com/akashgit/parametric-wake-sleep).
**Fresh session (the only thing you need to do):** paste
> Resume the parametric wake–sleep work: run `bash ~/frontier-math/wake-sleep/scripts/resume.sh`, then read ~/frontier-math/wake-sleep/docs/RESUME.md and the latest entries of the vault note Ideas/Parametric Wake–Sleep, check the in-flight experiments, and continue autonomously.

`scripts/resume.sh` is idempotent and does everything:
- restores `/tmp/pc` after a reboot;
- starts the GPU workspace if needed;
- serves the newest skills model and opens the tunnel;
- relaunches any unfinished experiment that isn't running (drivers skip finished files);
- sets up remote Lean on the minicloud workspace if the switch file is on and `/scratch` was wiped (node move);
- relaunches the H13-lite quick test (`scripts/fq_dream.sh`) if unfinished;
- refreshes the durable state copy.

**Policy (Akash, 2026-12-25):** heavy GPU **and CPU** work runs on minicloud (`minic`), not the Mac (other processes run there). Manage workloads without asking. Watch minicloud storage (`df -h ~ /scratch` on wsp).

The rest of this file is reference.

## Remote Lean (since 2026-12-25 15:00)
- **Every Lean build/compile runs on wsp**, including `subtree.check`, the Opus agents' `rcx check`, the driver's acceptance check, and the `dream.py` / skills post-pass compiles. The Mac only ships files (tar over a multiplexed ssh) and runs the Opus `claude -p` drivers.
  - **Switch:** `~/frontier-math/wake-sleep-state/lean_remote` (contains `wsp.minic`; env `LEAN_REMOTE` overrides). Delete it to go back to local Lean.
  - **Remote layout:** `~/.elan` (Lean v4.35.0); `/scratch/lean/grh`, the base project fully built (5 GB; Mathlib from cache); `/scratch/lean/sb/<basename of local sandbox>`, per-run sandboxes (own `src` + copy of the base build ≈1.5 GB; packages symlinked), created on first use.
  - **Slots:** 16 concurrent remote Lean jobs (`/tmp/pc/locks/rlean*`); wsp sshd `MaxSessions 64`.
  - **Setup / after a node move** (`/scratch` is node-local): `bash scripts/wsp_lean_setup.sh` (~10 min; resume.sh does it automatically).
  - **Parity verified:** frames1c0's final state gives the same verdict and size remotely (390,892), and a broken proof is rejected with the same error.
- `scripts/restart_at_boundary.py RUN...` restarts drivers right after their current chunk, to pick up code changes without killing an Opus session mid-file.
- **Resume fixes (2026-12-25):**
  - `rhrun` sets aside a killed session's `.checks` (they used to eat the new session's budget; frames3cap's Lengths got 3 checks instead of 4 after the reboot).
  - `online_sleep.py` never starts a duplicate cycle; the remote chain survives a dropped ssh.
  - Clean-up is measured against the cycle's starting model (`--init` passed to clean too).
  - `resume.sh`'s GPU `pgrep` no longer matches its own shell.

## Where things live
- **Code:** `proofcomp/rh/` (this repo).
  - `rhrun.py`: Opus compression driver. Modes `c0`, `text`, `full`. Flags:
    - `--budget N`, `--files a,b`, `--state-from DIR`, `--tools grep,ask`;
    - `--libcap N` (capped `library.md`);
    - `--skill URL,MODEL,ROUNDS` (skills post-pass);
    - `--sleep-every K` (online sleep via `online_sleep.py`).
  - `skill_data.py`: builds (long proof → Opus's shorter proof) pairs.
  - `csleep_train.py`: Opus's recipe (`sleep`, then `clean`).
  - `dream.py --mode shorten`: prover rewrites proofs, Lean-verified.
  - `online_sleep.py`.
- **Runs (results):** `runs/proofcomp_rh/<run>/<task>/` (`chunks.json`, transcripts, `final_src.tar.gz`, `score.json`).
- **Agent workspaces (Mac, durable):** `~/agent-ws/rh-<run>-<task>/`. Contents: `state/`, `chunk_*/`, `library.md`, and `opus/` (Opus's accepted versions, the sleep data).
- **Scratch:** `/tmp/pc/` is WIPED ON REBOOT. A durable copy (minus sandboxes) is at `~/frontier-math/wake-sleep-state/pc/`, which is private and not in git. After a reboot run `rsync -a ~/frontier-math/wake-sleep-state/pc/ /tmp/pc/`.
  - Sandboxes `/tmp/pc/sb-*` are APFS clones of `~/frontier-math/proofcomp/rh/grh-lean/grh`, recreated by `rhrun.py` automatically.
  - For `dream.py`, clone a sandbox where the state has been built (`cp -cR`).
- **GPU box** (`gpu-host`, workspace "wsp", 2×H100):
  - `~/wsp/pc/` holds `models/` (DeepSeek-Prover-V2-7B, Goedel-8B), `skill/c1/comb` (skills model c1), `skill_h/c1/{comb,grad}` (Frames-held-out skills model) and `online/<run>/cK/` (online-sleep cycles, newest comb only);
  - `serve.sh GPU PORT NAME MODEL` launches vLLM;
  - `cs2/general_snap.jsonl` = general traces for the KL term (keep).
  - Stop with `minic stop wsp`, start with `minic launch wsp`.
- **Tunnels:** `~/bin/tun.sh gpu-host PORT` (8102 = skill, 8103 = skillh).

## Experiments in flight (at 15:10)
1. **Overflow experiment (H13).** Frames, 22 files, budget 4. Both arms use the `text` mode with `--budget 4 --libcap 8000`:
   - `frames3cap`: no extra flags.
   - `frames3capskill`: adds `--skill http://localhost:8102/v1,skill,2 --sleep-every 4`, with env `SKILL_GPU=0`.
     - The seed cycle c1 (71 Bessel pairs) was training at 13:45.
     - Every 4 accepted files it re-sleeps on seed + its own Opus edits (`--init` previous comb).
   - `frames3rag` (added 15:35): `text --budget 4 --librag 8000`. Uncapped archive; each file sees the BM25-top 8k of its `##` sections (`rhrun.rag`). This is the text-retrieval baseline that capskill must beat.
   - `frames3ragskill` (added 16:15): rag + skills post-pass with online sleep on **GPU1:8104** (model name `skillr`, `SKILL_GPU=1`). Its c1 is a copy of capskill's c1 (identical seed data). With it, H13 is a 2×2: {cap, rag} × {no prover, prover}.
   - `resume.sh` serves each skill run's newest finished cycle on its own port/GPU (EXPS field `PORT:GPU:NAME`).
   - References: frames1c0 0.773, frames1text (uncapped) 0.666.
   - **Restart (resume-safe, skips `done` files):** `cd proofcomp/rh && python3 rhrun.py ~/frontier-math/proofcomp/rh/tasks/frames <run> text --budget 4 --libcap 8000 [skill flags]`.
     - For capskill: start the tunnel `tun.sh gpu-host 8102` first, and make sure the latest `~/wsp/pc/online/frames3capskill/cK/comb` is served on 8102 (`cd ~/wsp/pc && bash serve.sh 0 8102 skill online/frames3capskill/cK/comb`). Finished cycles have `/tmp/pc/online/frames3capskill/cK/done.json`, so they are skipped.
2. **DONE 16:07: quick test (H13-lite)**: the prover closes 15.8% of the c0→text gap (see research log). The skillh server is stopped; `skill_h/c1/comb` is kept on wsp (14 GB; delete if space is needed).
   Original description: **Quick test (H13-lite)**, now `bash scripts/fq_dream.sh 3`: resume-safe, 3 rounds per arm, state in `~/frontier-math/wake-sleep-state/fq/` (durable), log `/tmp/pc/logs/fq_dream.log`. Restarted at 15:00 on remote Lean (the reboot killed the first attempt). The skills model trained with Frames files 12–22 held out (`skill_h/c1/comb`, done) rewrites frames1c0's output on files 12–22 (gap c0 0.751 vs text 0.635), with frames1text's output as control.
   - `dream.py ~/frontier-math/proofcomp/rh/tasks/frames /tmp/pc/fq_c0 /tmp/pc/sb-fq-c0 /tmp/pc/fqd/c0_r1 --files $(cat /tmp/pc/frames_hold.txt) --url http://localhost:8103/v1 --model skillh --k 4 --mode shorten`;
   - same with `fq_text` / `sb-fq-text`.
3. **H12 replication: DONE 08:20 Dec 26.** c0 0.760 vs text 0.712 (text shorter on 15/22, p = 0.13; the advantage did not grow with files). Frames1 was 0.773 vs 0.666 (21/22). `frames2c0` and `frames2text` (budget 4, uncapped). Restart: `python3 rhrun.py .../tasks/frames frames2c0 c0 --budget 4` (and `frames2text text --budget 4`).

## Key results so far (details in research-log.md)
- **H11:** an Opus-designed contrastive usage memory beats BM25 on a hidden test (R@10 0.56 vs 0.405).
- **H5:** that memory doesn't improve compression. 0 new development lemmas are introduced by any arm: compression = restructuring.
- **Frames1:** text skills memory 0.666 vs no memory 0.773 (21/22 files).
- **Skills memory in weights:**
  - the prover slept (Opus recipe) on 296 Opus edits shortens 24/48 unseen proofs (base 1/48);
  - 3 rounds: 59,299 → 56,526;
  - clean-up costs no skill.

## Meta-sleep and the original proof (2026-12-25 evening)
- **Memory-forms test done:** `docs/meta_sleep/forms/COMPARISON.md` (A memory, B log, C raw, D summary, E weights). The plan for the original problem is §4 there.
- **Original 17M-line proof:** `/scratch/rh_orig` on wsp (node-local; the backup tarball is `~/data/rh_orig/rh_orig_lean.tgz`). Lean v4.33.1, Mathlib `0df444a3`, which differ from grh's. Not built yet (estimate 5–10 h on 64 cores).
- **Census scripts:** `proofcomp/rh/census_orig.py` (sizes, exact repeats, uses), `census_near.py` (alpha/numeral near-repeats), `census_defs.py` (duplicate defs; ignore its "theorems mentioning" field, since short-name matching makes it meaningless), `census_names.py` (name overlap with grh). Results are in `runs/census/` and `/scratch/census/` on wsp.
- **Form E memory model:** `~/data/pmem/qwen3-8b-research-record` (+ Q/A, trainer). wsp2 is **stopped**; relaunch with `minic launch wsp2 --gpus 1 --class H100` if needed. Its home holds 58 G; the 32B test files are symlinked into `~/data/wsp2_archive/pc/`.
- **Known brief bug (not fixed, so the in-flight runs stay comparable):** `BRIEF_CHUNK` in `rhrun.py` says "Score: non-whitespace characters" without "outside comments". Fix it before any new run family.

## Self-extension night (2026-12-26, 00:00–09:00 EST) — state and restart commands
Goal: frozen Opus + external trainable prover, wake–sleep, permanently extends Opus. Thesis + design: `docs/self_extension/README.md`.
- **BP 2×2 (running):** `runs/bp/det1` (frozen 8301/sleep 8302 on wsp2) and `runs/bp/det1s` (study 8303/studysleep 8304 on wsp3, `--opus-from det1`). Report: `python3 proofcomp/rh/bpreport.py det1 det1s`.
  - Restart (resume-safe; resumed files no longer wait for Opus): `cd proofcomp/rh && nohup python3 bpwake.py det1 New/Determinant --n 8 --rounds 2 --sleep-every 40 --opus-par 28 --prov-par 40 >> ../../runs/bp/det1/driver.log 2>&1 &` and `nohup python3 bpwake.py det1s New/Determinant --arms study,studysleep --opus-from det1 --n 8 --sleep-every 40 --prov-par 40 >> ../../runs/bp/det1s/driver.log 2>&1 &`. Tunnels: `tun.sh wsp2.minic 8301/8302`, `tun.sh wsp3.minic 8303/8304`.
  - Opus records now keep failed attempts (`att`: proof + Lean errors) from 03:52 on. Lean slot pool: `BP_SLOTS` (default 40), locks `/tmp/pc/locks/bplean*`.
- **Fill pass ("Opus sketches, module fills"; `proofcomp/rh/bpfill.py`):** per Opus failure: one more Opus call (baseline), then cut each failing step of Opus's attempt into a hole (`extract_goal using bphole_K; sorry`), the prover fills holes, splice, check whole. Output `runs/bp/det1/fill.jsonl`, log `fill.log`. Restart: `python3 bpfill.py det1 --arms frozen,study --n 8 --par 16` (resume-safe; rerun later to pick up new Opus failures).
- **Fill-sleep test:** `proofcomp/rh/bpholes.py` turns verified proofs into (step goal → step tactics) pairs (+ whole proofs). Wake = files 1–14 → `runs/bp/fillsleep/holes_f14.jsonl`. `runs/bp/fillsleep/train_fill.sh` trains on wsp3 GPUs 2/3: `fw` (base + whole only, control) 8305 `bpfw`, `fh` (base + whole + holes) 8306 `bpfh`, `fsh` (studied + whole + holes) 8307 `bpfsh`. Test = fill on Opus failures in files 15–28: `python3 bpfill.py det1 --from-fill fill.jsonl --out fill_sleep.jsonl --arms bpfw@8305,bpfh@8306,bpfsh@8307 --skip-files 14`.
- **Alien lab** (Opus at ceiling; data quantity drives the module; replay ≫ incremental, p≈0.002): `runs/alien/REPORT.md`.
- **rhbuild:** original proof build. Tries 1–3 died on ~170 deep modules: Lean 4.33 mmaps 3 files per imported module (~21k imports → >65,530 mappings) and `vm.max_map_count`=65530 can't be raised in the container (sysctl denied; wsp is the same). Fix: `~/nommap/nommap.so` (LD_PRELOAD shim that makes mmap of `.olean*` fail, so Lean reads them into memory: 21k mappings, ~15 GB RSS per deep module). Try 4 relaunched 12:50 UTC Dec 26 with `JOBS=12` (`rhbuild_setup.sh` exports the shim); `rhbuild_cone.sh` runs DepCone (with the shim) after; check `ssh rhbuild.minic 'tail ~/rhbuild.log ~/rhbuild_cone.out ~/depcone.log'`.
- **Index ratchet (lemma index in weights; 05:00):** data prep `/tmp/pc/idx2/prep.py` (rebuilt `index.json`/usage pairs on the current grh with `recog_data.py`; train = library outside New/Determinant 11,450; wake = Opus-verified proofs of files 1–14 → used lemmas, 85 goals; oracle = original proofs of files 1–14, 186; test = original usage of files 15–28, 210 goals; `rank_goals.jsonl` = 262 BP tasks in files 15–28). Trainer `idx_train.py` (H11 be1 recipe) on wsp3 `/scratch/idx` GPU3; queue `run_sleeps.sh` (idx0r, s_ctl, s_wake, s_oracle, zs; 400 s sleeps from idx0, lr 5e-5, wake 25% of each batch). Results: `grep EVAL /scratch/idx/runs/*.log`. idx0 test R@10 0.424 (BM25 0.347; region lemmas 0.556 vs BM25 0.541; outside 0.239 vs 0.160).
  - Opus A/B on failures: `python3 proofcomp/rh/bpidx.py det1 ARM --ranked runs/X/ranked_goals.json` (copy from wsp3) or `--bm25wide`; output `runs/bp/det1/idx_ARM.jsonl`; control = fill pass `opus3_ok`.
- **Fill fix (05:10):** `extract_goal` output often did not re-elaborate (true step proofs accepted 5/11). HOLE now sets `pp.coercions false` and `pp.fieldNotation false` (8/11). `fill_v2.jsonl` = all earlier sketches reprinted and filled by frozen, study, bpfw, bpfh, bpfsh.
- **det1s PAUSED at 05:20** (wsp Lean overloaded, load ~520 on 160 cores). Its servers were stopped to free wsp3 GPUs 0/1 for the index runs. To resume: `ssh wsp3.minic 'cd /scratch/bp && bash serve_bp.sh 0 8303 bpstudy studied; bash serve_bp.sh 1 8304 bpstudysleep $(cat /scratch/bp/run/det1s_studysleep/current)'` (current = m3), then restart the det1s driver (command above).
- Index sleeps now use a fixed step count (`--steps 67`), because time-capped training gave unequal steps under GPU contention.
- **09:10: det1 DONE; wsp2 and wsp3 STOPPED** (state shipped to cloud storage; relaunch with `minic launch wsp2` / `minic launch wsp3`). Archived first to the data bucket (`~/data` on any workspace): `~/data/bp/det1_sleep` (slept prover m6 + sleep data), `~/data/bp_wsp3/{idx,studied,det1s_studysleep (data only),fill (data only)}`, `~/data/alien/{c0_tbig4k,code_data}`. Not archived (rebuildable from saved data): fill modules fw/fh/fsh, studysleep m3, alien models other than T. det1s would need wsp3 + re-serving to resume.
- Still running: H13 (wsp), rhbuild build → cone, and the fresh Opus A/B (`bpidx.py det1 fresh_idx|fresh_bm25|fresh_union --fresh`; union = BM25 interleaved with the index, same k; Opus + wsp Lean only).

- **Added Dec 26 (morning):** tactic-portfolio fill (`bpfill.py --arms portfolio` → `runs/bp/det1/fill_portfolio.jsonl`: 0/53 holes, 0/30 well-formed); retrieval analyses `/tmp/pc/miss/{miss,uptake,rare,holes_valid}.py`; new-domain pilot `patternboost/pb.py` (wsp `/scratch/pb`, done, negative: elite restarts beat transformer seeds). See `docs/self_extension/README.md` §5.7, §5.8, §7 and `MORNING.md`.

## Teacher–apprentice experiment (started 2026-12-26 ~14:00 EST; design `docs/self_extension/LEAP.md`)
- **Code:** `proofcomp/rh/bpteach.py` (teach / practice C / assemble / data C / report). State: `runs/bp/det1/{teach,steps,system}.jsonl`, logs `teach.log`, `practice0.log`.
- **Targets:** 163 theorems of blueprint files 15–28 that Opus failed in its original 2 rounds. The teacher sees the same 12 whole-library BM25 statements as `idx_fresh_bm25`.
- **Teacher (Opus):** a ladder of 3–10 `_step` lemmas plus the assembled proof, checked with the steps as `sorry`. At most 2 calls per theorem.
- **Apprentice:** DeepSeek-Prover-V2-7B base served on **wsp2** (relaunched with 1 H100, GPU 0, port 8301, name `bpfrozen`; tunnel `~/bin/tun.sh wsp2.minic 8301`).
- **Loop:** `/tmp/pc/teach_loop.sh` reruns practice cycle 0 while ladders arrive, then assembles.
- **Next steps:**
  1. Control: frozen, `practice 100 --solved-cycles 0` (16 extra samples).
  2. `data 0` → `train_bp.py` on wsp2 (stop `bpfrozen` first) → serve as `bpapp1` on 8301 → `practice 1 --arm bpapp1@8301 --solved-cycles 0`.
  3. Compare cycle 1 against the control.
  4. Transfer test: `bpapp1` vs frozen on whole theorems of files 1–14.
- **Opus-retry control** (2 library-wide proving rounds on the 163) only if the teacher route shows a signal. Reference: 1 library-wide call solved 21 of 163; three different calls together solved 29.
- **Update ~15:40 EST:** apprentice Lean checks moved to **wsp2** (`LEAN_REMOTE=wsp2.minic`, `LEAN_THREADS=6`; `/scratch/lean/grh` and `~/.elan` were copied from wsp via `~/data/xfer/lean_grh.tar.gz`). H13 capskill finished (0.741, worse than cap alone at 0.701); its server was stopped, and wsp GPU0 now serves the base prover as `bpfrozenw` on port 8305 (tunnel `tun.sh wsp.minic 8305`) for the in-parallel control. The chain `scripts/teach_chain.sh` (log `/tmp/pc/logs/teach_chain.log`) runs: wait for cycle 0 → `teach_cycle.sh 1` → `teach2 --max-left 2` → `teach_cycle.sh 2`.
- **H13 DONE (20:20 Dec 26):** cap 0.701, capskill 0.741, rag 0.732, ragskill 0.726 (22/22 files each). The skill servers are stopped, so wsp GPU1 is free; GPU0 serves `bpfrozenw` for the teacher-apprentice control.
