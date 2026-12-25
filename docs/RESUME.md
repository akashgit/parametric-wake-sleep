# RESUME — state of the parametric wake–sleep work (updated 2026-12-25 13:45 EST)

**Repo:** `~/frontier-math/wake-sleep` (https://github.com/akashgit/parametric-wake-sleep).
**Fresh session (the only thing you need to do):** paste
> Resume the parametric wake–sleep work: run `bash ~/frontier-math/wake-sleep/scripts/resume.sh`, then read ~/frontier-math/wake-sleep/docs/RESUME.md and the latest entries of the vault note Ideas/Parametric Wake–Sleep, check the in-flight experiments, and continue autonomously.

`scripts/resume.sh` is idempotent and does everything:
- restores `/tmp/pc` after a reboot;
- starts the GPU workspace if needed;
- serves the newest skills model and opens the tunnel;
- relaunches any unfinished experiment that isn't running (drivers skip finished files);
- refreshes the durable state copy.

The rest of this file is reference.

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

## Experiments in flight (at 13:45)
1. **Overflow experiment (H13).** Frames, 22 files, budget 4. Both arms use the `text` mode with `--budget 4 --libcap 8000`:
   - `frames3cap`: no extra flags.
   - `frames3capskill`: adds `--skill http://localhost:8102/v1,skill,2 --sleep-every 4`, with env `SKILL_GPU=0`.
     - The seed cycle c1 (71 Bessel pairs) was training at 13:45.
     - Every 4 accepted files it re-sleeps on seed + its own Opus edits (`--init` previous comb).
   - References: frames1c0 0.773, frames1text (uncapped) 0.666.
   - **Restart (resume-safe, skips `done` files):** `cd proofcomp/rh && python3 rhrun.py ~/frontier-math/proofcomp/rh/tasks/frames <run> text --budget 4 --libcap 8000 [skill flags]`.
     - For capskill: start the tunnel `tun.sh gpu-host 8102` first, and make sure the latest `~/wsp/pc/online/frames3capskill/cK/comb` is served on 8102 (`cd ~/wsp/pc && bash serve.sh 0 8102 skill online/frames3capskill/cK/comb`). Finished cycles have `/tmp/pc/online/frames3capskill/cK/done.json`, so they are skipped.
2. **Quick test (H13-lite).** The skills model trained with Frames files 12–22 held out (`skill_h/c1/comb`, done) rewrites frames1c0's output on files 12–22 (gap c0 0.751 vs text 0.635), with frames1text's output as control.
   - `dream.py ~/frontier-math/proofcomp/rh/tasks/frames /tmp/pc/fq_c0 /tmp/pc/sb-fq-c0 /tmp/pc/fqd/c0_r1 --files $(cat /tmp/pc/frames_hold.txt) --url http://localhost:8103/v1 --model skillh --k 4 --mode shorten`;
   - same with `fq_text` / `sb-fq-text`.
3. **H12 replication.** `frames2c0` and `frames2text` (budget 4, uncapped). Restart: `python3 rhrun.py .../tasks/frames frames2c0 c0 --budget 4` (and `frames2text text --budget 4`).

## Key results so far (details in research-log.md)
- **H11:** an Opus-designed contrastive usage memory beats BM25 on a hidden test (R@10 0.56 vs 0.405).
- **H5:** that memory doesn't improve compression. 0 new development lemmas are introduced by any arm: compression = restructuring.
- **Frames1:** text skills memory 0.666 vs no memory 0.773 (21/22 files).
- **Skills memory in weights:**
  - the prover slept (Opus recipe) on 296 Opus edits shortens 24/48 unseen proofs (base 1/48);
  - 3 rounds: 59,299 → 56,526;
  - clean-up costs no skill.
