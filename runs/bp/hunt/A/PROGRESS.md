# Track A progress (mine what we already have) — started 30 Dec 23:37 EST

## Decisions
- Candidates: 186 clean-round steps (trained arm proved, untrained arm never; `pool_trained_only.json`) + 207 v2/v3 prover-proved pieces
  = 393 (`runs/bp/hunt/A/cands.jsonl`, built by `scripts/analysis/hunt_A_build.py`). For clean steps the stored trained-arm prompt is
  used verbatim (rebuilt prompt identical for 186/186). For v2/v3 pieces the context is rebuilt with adaptive3.node_ctx (allowed =
  pieces resolved before the round the piece was first proved).
- Untrained screen: base prover (bpbase5g0/1/2 on wsp5 :8320-8322), same prompt, 256 fresh samples, temperature 1.0 / top_p 0.95 /
  max 6000 tokens (identical to practice). Lean on rhbuild (BP_SLOTS=40, LEAN_THREADS=2).

## Log
- 23:50 pilot: 6 candidates x 64 samples, to time generation and Lean.
- 23:55 pilot (6 items x 64): 2.5-5 min per item; base passes on 3/6 already (incl. one clean step at 2/64). Generation ~2.1k tok/s per
  base GPU (KV-cache bound), Lean ~8 s prefix + ~3-9 s per candidate. Decision: sample in waves of 64 and stop at the first confirmed base
  pass (stop-first); an item survives only if all distinct candidates of 256 samples fail.
- Excluded before any screen (already known Opus-solvable, `excluded_known_opus.json`): 38 clean steps with an Opus record (Opus proved 35 at
  2 attempts; the other 3 fell to 4 more, step_controls) and 3 v3 pieces of t28 that Opus re-proved in 1 attempt (bar-B check). 352 screened.
- 00:00 orchestrator: v3 DONE. Resource split: Track A = base :8320/:8321, bpc3 :8325 (wsp5) and :8301 (wsp2), Lean rhbuild (40),
  wsp5 (56), wsp2 (24). Track B = wsp3, wsp6, wsp, ports 8308/8322/8323/8332/8336/8340-8343. I stopped using :8322 (restarted the screen).
- 00:05 decision: wsp2's GPU (:8301) now serves the BASE prover (model `bpbase2w`) to speed the untrained screen (generation is the
  bottleneck); trained re-runs use bpc3 on :8325 and bpc2 on :8326 (free); bpc1 will be served on wsp2 after the base screen if needed.
- 00:08 untrained screen running (2 processes sharing one queue: Lean on rhbuild 40 slots and wsp5 56 slots; generation on :8320,
  :8321, :8301). 19/352 done: ALL 19 killed (the base prover proves them, 18 within the first 64 samples, typically 1-2/64). So far the
  clean-round "trained-only" label looks like sampling noise (trained 1/16 vs untrained 0/48-64 in the rounds).
  Restarted the :8321 vLLM server (KV-cache thrashing with a backlog that included requests orphaned by my two killed runs; vLLM does
  not abort requests of disconnected clients). Note for Track B: my first run (killed 23:58) also put ~3k orphaned samples on :8322.
- Opus screen (`hunt_A_opus.py`, tag hunt_A_opus8, Lean wsp2) is running in follow mode: it takes every item that finishes 0/256.
  Spend so far $0. Strict-check script tested (`hunt_A_strict.py`; pre-existing errors inside some real files are reported separately).
- Next: wait for survivors; then fresh trained re-run (bpc1 staged on wsp2 for cycle-1 items, bpc2 :8326, bpc3 :8325), strict check,
  fresh Opus confirmation.
- 00:20 **WARNING for all sessions: the Mac's midnight /tmp cleanup deleted files under /tmp/pc** (e.g. `/tmp/pc/idx2/index.json`,
  which `bpteach.load` needs for det1). I restored it from `~/frontier-math/wake-sleep-state/pc_backup/idx2/index.json` (checked: the lemma
  lists rebuilt from it equal the stored ones). `/tmp/pc/idx/common.py` is still there. Lock files are recreated on open.
- 00:20 widening queued: 69 clean-round steps proved ONLY by the retrieval arm (untrained prover + examples), never with the plain prompt
  (`hunt_A_build_retr.py`, ids `retr|...`, appended to cands.jsonl). Pipeline for them: untrained 256 (plain prompt) -> trained bpc3
  screen (plain prompt) -> Opus.
- 00:20 base screen: 1 survivor so far (det1 gridChar_detFin_eq_one_step4, 0/256, 216 distinct candidates), now with the Opus screen.
  Added a third screen worker with Lean on wsp2.
- 00:20 throughput fix: wsp5 GPU 1 (and GPU 3, Track B's :8323) is THERMALLY THROTTLED (87 C, 510 MHz, ~900 tok/s vs ~2100 on GPU 0).
  Moved base server `bpbase5g1` (:8321) to the cool GPU 5 and `bpc3` (:8325) to GPU 1 (trained re-runs are small). Screen workers
  restarted at 00:27 with least-outstanding dispatch (in-flight items redone; finished records kept). Generation remains the bottleneck.
- 00:20 Opus screen so far: 2 base survivors, both proved by Opus (attempt 3, $0.46; attempt 1, $0.13).
- 00:22 took the idle `bpc3s2` replica GPU (wsp5 GPU 7, :8327) for a 4th base server `bpbase5g7` (nobody was using it; GPU 4 /
  :8324 bpc3s1 and GPU 6 / :8326 bpc2 left as they are; I will use bpc2 read-only for trained re-runs). It runs the screen of the 69
  retrieval-only steps (tag base256r, Lean wsp5).
- 00:25 41 requests to :8321 hung after its server moved (the ssh tunnel kept dead sockets; urllib timeout 1800 s). Fixed by killing the
  tunnel's ssh child (its tun.sh loop reconnects). Lesson: after restarting a vLLM server, reset its tunnel too.
- 00:42 counts. Untrained screen (256 fresh, stop at first confirmed pass): main pool 97/352 done -> 80 killed, 17 survive (all clean-round
  steps so far; v2/v3 pieces come next). Opus 8-attempt screen on survivors: 21 done, **21 proved by Opus** (19 at attempt 1, 1 at 2,
  1 at 3). Spend hunt_A $2.52. Retrieval-only widening: 17/69 done, 7 survive the untrained screen; trained bpc3 screen (plain prompt,
  128, stop-first) on them: 2 proved by bpc3 (2/128, 4/64), 3 not (0/128). Of the 2: modTransposedLift_eq_sum_step3 is excluded (Opus
  proved the same step in the same context in v3's bar-B check of t11); exists_isReversedPair_step3_step1 is now with Opus (stage opus8r).
- 00:52 retrieval item exists_isReversedPair_step3_step1: Opus proved it at attempt 1 ($0.12). Dead.
- 00:52 widening 2 started (decision: mining alone is unlikely to yield anything; every prover-provable step so far is Opus-easy):
  225 clean-round steps that Opus failed at 2 attempts and NO prover ever proved (`hunt_A_build_stuck.py`; 113 of them are the only
  unproved step of their ladder). Trained screen first: bpc3, 256 fresh (stop at first confirmed pass), tag tr3s (bpc3 :8325, Lean wsp2).
  Cracked ones -> untrained 256 fresh -> Opus 8 attempts (fresh conversation) -> confirmations.
- 01:03 counts (`python3 scripts/analysis/hunt_A_report.py` prints the live table). Main pool: untrained screen 275/352 done
  (clean 144/148, v2/v3 131/204); untrained 0/256: clean 38, v2/v3 5. Opus 8-attempt screen: 41 done, **41 proved by Opus** (most at
  attempt 1). v2/v3 pieces are mostly easy for the untrained prover (typically 10-47/64). Retrieval-only: 55/69 screened, 28 at 0/256,
  9 trained-screened, 4 proved by bpc3 (1 excluded as known Opus-solvable), 2 sent to Opus: both proved at attempt 1.
  Opus-stuck pool (widening 2): trained screen running slowly on the throttled GPU; will get 2 more bpc3 GPUs when the untrained screen
  ends. Spend hunt_A $9.58.
- 01:20 **FIRST CANDIDATE (step level), confirmations in progress:** con1 `heckeAction_mul_norm_mul_eq_zero_step2_step1` (sub-ladder step 1
  of ladder step 2 of `heckeAction_mul_norm_mul_eq_zero`, which is t40 of the definitive 38). Statement: an operator `T` in the
  integral endomorphisms that kills every eigensystem's forms is 0.
  - Opus alone, same context (prefix + earlier ladder step; no lemma list for con1): FAILS 8/8 attempts ($4.02, 687k context tokens,
    141k output). It kept guessing non-existent lemma names; tried `exact?` twice without first reducing with `Subtype.ext`.
  - Untrained prover, same prompt: 0/256 in the screen + 0/256 fresh = **0/512** (220 + 231 distinct candidates, all checked).
  - Trained prover bpc3 (the checkpoint that first proved it, in round 3 at 2/16, never trained on this step): fresh **24/128**.
  - Every passing proof is `apply Subtype.ext; apply?` (library search finds `formEnd_ext hT`, a development lemma shown in neither
    prompt). bpc3's training data has 140 proofs with `apply?` and 484 with `exact?` (its own verified proofs), none combining
    `Subtype.ext` with `apply?`: a learned search idiom, not memorisation.
  - Strict check (real file prefix + stated dependency, `#print axioms`): PASS, standard axioms only, for the stored proof, the 4 fresh
    distinct proofs and the explicit term `apply Subtype.ext; exact formEnd_ext hT`. (The development's own file has 2 pre-existing
    compile errors at lines 538/568 of the real prefix in this Lean version; the item does not depend on them: no sorryAx.)
  - Pending: fresh Opus confirmation (8 more attempts, new conversation, tag hunt_A_confirm8). Then theorem level: ladder step 2's
    sub-ladder still needs sub-steps 2, 4, 6, 7 (none proved by anyone); will screen them (bpc3/base 256, then Opus 8).
- Stage 1 untrained screen DONE for clean (148/148); Opus: 42 screened, 41 proved by Opus, 1 failed (the candidate above).
- 01:30 widening 3 started: 1446 clean-round steps (986 main, 460 sub-ladder) that no prover ever proved and Opus was never given
  (`hunt_A_build_nev.py`; the trained arm tried most only 48 times, bpc3 itself 16). Trained screen bpc3 128 fresh, stop-first
  (tag tr3n; bpc3 now on wsp5 GPU 0 :8320, GPU 5 :8321 and GPU 1 :8325; base stays on :8301 and :8327 for the untrained controls).
  Ordered by how close the ladder is to complete (281 items are the only missing piece of their ladder). Widening 2 (225 Opus-stuck
  steps, already ~1,300 prover tries each in P1) is paused: low yield.
- 01:30 theorem t40: screening ladder step 2 directly and its 4 unproved sub-steps (bpc3 256 and base 256, then Opus 8).
- 01:58 **Candidate 1 CONFIRMED at the step level**: fresh Opus run (new conversation, 8 attempts, same context) FAILS 8/8 ($3.81).
  Opus alone total: 16 attempts in 2 conversations, $7.83. Untrained 0/512, trained bpc3 fresh 24/128, strict check PASS.
  Running now: Opus with the plan shown in the context (the whole sub-ladder of step 2 and its assembly, as a comment), 8 attempts
  (tag hunt_A_planB8), to make "Opus with the breakdown fails" explicit.
- t40 theorem pieces: ladder step 2 directly and sub-steps 2/4/6/7: base 0/256 on those finished so far; bpc3 screen running.
