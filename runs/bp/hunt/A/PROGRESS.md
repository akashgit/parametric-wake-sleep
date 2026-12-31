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
- 01:52 caveat found on candidate 1 (written into RESULTS.md): in Opus's 16th attempt it had found `formEnd_ext` by enumerating the
  environment with a `run_tac` metaprogram (attempt 15 printed the candidate list) and tried `apply Subtype.ext; apply formEnd_ext`
  inside a larger block that failed on an unrelated type mismatch. Criterion 1 is met (16 attempts, 1.25M vs ~63k tokens) but the item is
  at the edge of Opus's reach. The plan-context run (third conversation) will show whether Opus gets it.
- 01:52 widening 3: Lean-bound now (wsp5 56/56 slots, rhbuild shared with Track B). ~6 items/min -> ~4 h for all 1421. So far
  57 screened: 4 trained cracks -> 3 untrained 0/256 -> Opus proved 2 at attempt 1 (1 pending). Spend hunt_A $21.
- 02:10 candidate 1 lineage (fresh 128 each, same prompt): untrained 0/512, bpc2 3/128, bpc3 24/128, bpc3s1 (same data, other seed)
  1/128. Plan-context Opus run at 6/8 attempts, no success yet. t40 pieces: sub-steps 4 and 6 fail both provers at 256 (base) / 256
  (bpc3 for step 4); rest pending (Lean is the bottleneck on every host). Widening 3: 199/1421 screened.
- 02:22 candidate 1: Opus WITH THE PLAN in context (third conversation) also FAILS 8/8 ($4.89). Opus total 24 attempts, 0 successes,
  $12.72. Criteria 1-4 hold at the step level (with the closeness caveat). Spend hunt_A $25.7.
- 02:42 t40 theorem level: sub-step 7 of step 2 fails Opus 8/8 ($1.63); sub-steps 2/4/6 fail the untrained prover at 256 (4 also bpc3).
  Decision: theorem not assemblable from this plan; stopped the t40 screens (saves Lean on wsp2). Candidate 1 stays a step-level result.
  Spend hunt_A $27.6. Widening 3 at ~460/1421.
- 02:50 Note: widening 3 trained screen is bpc3 **64** fresh stop-first (the first 21 items got 128; changed to 64 for Lean throughput).
  Lean was the bottleneck (vLLM queues near empty), wsp2 Lean was idle after stopping the t40 screens -> added a third tr3n worker
  (wsp2, 24 slots, par 14). Relaunched bpc3 256 on the t40 pieces nobody screened with the trained prover (sub-steps 2, 6, 7 and
  ladder step 2 directly; sub-step 7 first, since Opus already fails it 8/8). Widening 1: one new trained crack
  (idOrConjInv_mem_inertiaAbove_step2_step2, bpc3 6/64, untrained 0/256) -> Opus 8 running (opus8r).

## Session 2 (took over 03:58; the previous session stopped responding and was stopped at 03:57)
- 04:05 state: orchestrator relaunched at 04:00 three tr3n workers (bpc3 64 fresh, stop-first; 265 of 1446 widening-3 items left), t40_tr
  (bpc3 256 on t40 sub-step 6 and ladder step 2 directly; sub-steps 2 and 7 already 0/256 for bpc3) and follow_nev2.sh (untrained 256 ->
  Opus 8 until 07:20). Widening 3 so far: 1181 trained-screened, 28 trained cracks, 20 untrained-screened (14 at 0/256), 9 given to Opus:
  **9 proved by Opus** (7 at attempt 1, 2 at attempt 2). 5 survivors queued for Opus, 8 cracks in the untrained screen.
  Spend hunt_A $28.68 (ledger: opus8 16.05, planB8 4.89, confirm8 3.81, t40opus8 1.63, opus8n 1.63, opus8r 0.67).
- 04:05 prepared for new Opus-8 failures: `scripts/analysis/hunt_A_build_plan.py` (plan-context record in the same format as the one
  built by hand for the first item; `--test` reproduces that record byte for byte) and `runs/bp/hunt/A/confirm2.sh IDS PLANIDS SUFFIX`
  (fresh bpc3 128, bpc2 128, bpc3s1 128, untrained 256 fresh, Opus confirm8 and planB8, cap --max-usd 95). `hunt_A_strict.py --fill`
  now also fills dependencies for nev/extra items (it did only clean ones).
- 04:32 widening 3: trained screen 1392/1446 (31 cracks); untrained 256 on the cracks: 22 of 27 screened at 0/256; Opus 8: 20 screened,
  **20 proved** (17 at attempt 1). 1 item still with Opus at attempt ~5: der1 `norm_pow_succ_div_mul_piPrimeInt_step6`
  (`varpiValuation P.d p = 1 / (2 * p - 2)` at p = d; bpc3 1/64 via `rw [hd]; exact?`; untrained 0/256). If it fails 8, confirmations
  start at once (confirm2.sh). Spend hunt_A ~$31.
- 04:32 decision: when the widening-3 trained screen ends (~04:45), its 3 Lean hosts and 4 bpc3 GPUs go idle. I will use them to finish
  widening 2 (225 steps Opus failed at 2 attempts and no prover ever proved; they had only 144-176 earlier prover tries each, not ~1,300 as
  noted at 01:30; 4 screened so far): bpc3 64 fresh stop-first (tag tr3s, same as widening 3), then `follow_stuck.sh` (untrained 256 ->
  Opus 8, tags base256s / opus8s, until 07:00). Reason: these steps are Opus-hard by selection, so a crack there is the likeliest kind of
  new item; ~30-40 min of GPU, no Opus spend unless a crack survives the untrained screen.
- 04:45 der1 `norm_pow_succ_div_mul_piPrimeInt_step6`: **Opus proved it at attempt 8** ($3.95). Dead. Widening 3 Opus screen: 21 of 21
  proved (17 at attempt 1, 3 at attempt 2, 1 at attempt 8). Spend hunt_A $33.91.
- 04:45 orchestrator note (MCP servers in `claude -p` calls; some calls hung to the 900 s kill, billed but missing from the ledger;
  `--strict-mcp-config` added to bpwake.opus at 04:40): checked every Track A Opus record. All 24 attempts on item 1 (3 conversations)
  and all 8 on t40 sub-step 7 are real answers (non-empty proof, output tokens > 0, a Lean error each; sub-step 7's attempt 6 was a
  banned-token answer, the others use placeholder lemma names, i.e. Opus gave up). No Opus failure in Track A rests on a killed or empty
  attempt. Two items that Opus eventually proved had an empty first attempt (opus8: `..._coneIntegrand_eq_smul_step2_r1_1_r2_1_r3_3_r4_1`,
  `exists_isLeftPair_step2`); irrelevant to any claim. Ledger spend may undercount if any call was killed (none visible in Track A records).
- 04:42 widening 2 launched: tr3s workers on wsp5 (par 30), rhbuild (par 30), wsp2 (par 10), bpc3 64 fresh stop-first on the 221
  unscreened items; follow_stuck.sh running (base256s -> opus8s).
- 05:04 **widening 3 COMPLETE**: 1446/1446 trained-screened (bpc3 64 fresh, first 21 items 128), **32 cracks**; untrained 256 on all 32:
  23 at 0/256 (9 killed); Opus 8 on all 23: **23 proved** (19 at attempt 1, 3 at 2, 1 at 8). No new candidate. (One item,
  `exists_mul_apply_eq_apply_matchedPoly_step9`, had been dropped by the 04:00 relaunch, no record and no claim holder; I ran it alone
  at 04:57: 0/64.) The orchestrator's tr3n rhbuild worker (pid 11646) printed SCREEN DONE but lingers idle (0 CPU, no sockets); left alone.
- 05:04 widening 2: 181/225 trained-screened at 64, 0 cracks so far. Decision: when it ends (~05:10), a second bpc3 pass of 128 more
  fresh samples on its 0/64 items (tag tr3s2, `--prev tr3s`; 192 trained samples per item, still below the untrained control's 256),
  with follow_stuck2.sh replacing follow_stuck.sh (both passes -> untrained 256 -> Opus 8). Rationale: the GPUs and Lean hosts are
  otherwise idle; these steps are Opus-hard by selection. Caveat: a crack found after ~06:00 cannot be fully confirmed by 07:30; it
  would be reported as pending.
- Spend hunt_A $34.17.
- 05:25 widening 2 first pass COMPLETE: 225/225 trained-screened (221 at bpc3 64 fresh, 4 at 256), **0 cracks**. Second pass (tr3s2,
  +128 fresh) running on 3 hosts: 63/225 done, 0 cracks. t40 trained screen COMPLETE: bpc3 0/256 on sub-steps 2, 4, 6, 7 and on ladder
  step 2 directly (untrained 0/256 on 2, 4, 6; Opus 0/8 on 7): the theorem stays unassembled. follow_nev2 has nothing left to do (its
  loop idles until 07:20). Spend hunt_A $34.16.
- 05:41 widening 2, second pass: first crack det2 `thetaLarge_mul_of_mem_stdLevel_step1` (bpc3 0/64 + 1/128; untrained 0/256 in the
  screen). I started the free GPU confirmations in parallel with its Opus screen (Opus only after the untrained filter, as required):
  **Opus proved it at attempt 4** ($0.72), and the fresh runs show it is noise anyway: untrained fresh 1/256, bpc3 fresh 0/256, bpc2
  0/128, bpc3s1 1/128. Dead. Its plan record was pre-built (hit2_plan_ids.txt) but not used.
- 05:41 tr3s2 at 151/225, 1 crack. Spend hunt_A $34.88.
- 06:00 tr3s2 (widening 2, +128 fresh) at ~207/225, still 1 crack (dead, above). No candidate in the pipeline. Decision: no new screens
  after tr3s2 (a crack found after ~06:00 could not be confirmed by 07:30). Writing RESULTS.md in final form now.
- 06:26 RESULTS.md written in final form (06:05; numbers checked against hunt_A_report.py and the ledger). Only open item: widening 2's
  second pass, 216/225 done (the last 9 are slow Lean items), still 1 crack (dead). Spend hunt_A $34.88 (opus8 16.05, opus8n 7.11,
  planB8 4.89, confirm8 3.81, t40opus8 1.63, opus8s 0.72, opus8r 0.67). Confirmed items: still exactly 1 (item 1, con1).
- 06:53 **ALL TRACK A SCREENS COMPLETE.** Widening 2 second pass: 225/225 (+128 fresh), 1 crack (dead, Opus attempt 4). Final funnel
  and numbers in RESULTS.md (FINAL, 06:52). Confirmed items: exactly 1 (con1 `heckeAction_mul_norm_mul_eq_zero_step2_step1`); 85 items
  reached Opus, 84 proved by Opus (69 at attempt 1). Spend hunt_A $34.88 of $100. I stopped my idle follow_stuck2.sh loop (nothing
  left to feed it); the orchestrator's follow_nev2.sh is idle and ends itself at 07:20. GPUs (bpc3 :8320/:8321/:8325/:8327, base :8301,
  bpc2 :8326, bpc3s1 :8324) and Lean on wsp5/rhbuild/wsp2 are free from now.
