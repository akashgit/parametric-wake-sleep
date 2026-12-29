Paste this to start the next session:

---

We're resuming the teacher–apprentice practice project in `~/frontier-math/wake-sleep` (git branch `teacher-apprentice`).

1. Read `docs/self_extension/HANDOFF.md` first: setup, minicloud, servers, Lean checks, watchers, gotchas, and the plan. Then read `docs/self_extension/STATE.md` §−1 (the live state and numbers) and `docs/self_extension/PAPER_PLAN.md` (claims and the pivot). Do NOT run `scripts/resume.sh`; it's for older experiments.
2. Health check before any work:
   - `minic workspaces`: if GPUs show `idle`, run `minic resume NAME`;
   - tunnels and servers: `curl -s localhost:PORT/v1/models` for the ports in HANDOFF §3;
   - after a Mac reboot, restore `/tmp/pc/idx` from `~/frontier-math/wake-sleep-state/pc_backup/`;
   - start `scripts/watch_minic.sh 300 85 85 12 320` in the background.
3. Finish E8:
   - `python3 scripts/analysis/beyond_opus.py RUN --report` for RUN = det1 der1 con1 (re-run the script for any theorems still unchecked);
   - strict-audit any Opus-alone successes;
   - record the result in STATE, the research log and the vault.
4. Then start the pivot (HANDOFF §2): **practice past the point where Opus is stuck**.
   - P0: grow the pool of stuck ladders with E7 after round 3.
   - P1: on the Opus-stuck steps, at equal samples with paired tests, compare:
     - retrying (base prover with more samples);
     - one practised apprentice (bpc3);
     - a population of apprentices with different biases (seeds, area specialists, a second base prover if downloadable);
     - per-problem test-time training on a local curriculum, against its in-context version.
     Plot steps cracked against compute.
   - P2: theorems beyond Opus, with the E8 controls and the strict audit.
   Design the details yourself, sanity-check on a small slice first, then scale up.
5. Opus budget: check `python3 scripts/opus_spend.py`. The cap is $900 for experiments; I'm OK with a little more if needed, but ask me for a number before exceeding $1000 in total. Prefer GPU-heavy, Opus-light designs. Use high effort for Opus calls.

How to work:
- Work autonomously, without asking permission for research steps.
- Use heavy compute on minicloud, not the Mac.
- Keep the watchers running and **re-arm every watcher right after it fires**.
- Run paired tests before any claim.
- Give me short, plain-language updates.
- Keep STATE.md §−1, LEAP.md, PAPER_PLAN.md, docs/research-log.md and the Obsidian note updated.
- Commit and push to `teacher-apprentice` at milestones.
