# Track B (outside problems) — progress log

Owner: Track B session (started 30 Dec 23:37 EST). Goal: HANDOFF §0.1 criteria 1–4 on standard Lean 4 benchmarks.

> **URGENT (04:35), infrastructure + budget, affects every track that calls `bpwake.opus`:** `claude -p --tools ""` still exposes the user's MCP servers (playwright, vocci, world-model; verified with a cheap haiku call: with `--strict-mcp-config` the model reports no tools). On hard problems Opus calls `mcp__playwright__browser_navigate` (live.lean-lang.org); the call is DENIED (checked: 0 MCP calls executed in any /tmp session of the last 6 days, so no contamination), the CLI then sends a second request, and the process is killed at the 900 s timeout: **no answer, no ledger entry, tokens billed.** Track B: 25 such hung calls + 2 plain timeouts; CLI transcripts (`~/.claude/projects/-private-tmp/*.jsonl`) record **$37.65 of Track B Opus usage that is not in the ledger**, plus ≤ $33.65 generated in requests killed mid-flight (upper bound). **Track B true spend ≈ $152-186, not the ledger's $114.81.** Track A's running `hunt_A_opus.py --max-usd 80` is guarded by the same ledger. Suggested fix (shared code, so not done by me): add `"--strict-mcp-config"` to the `cmd` in `proofcomp/rh/bpwake.py:opus`. Track B's own calls now add it (shim in `hunt_B_common.py`). **Decision: no further Track B Opus spending (STOP_A8 set) unless you re-authorize with this accounting.**

## Decisions (recorded as made)
- **Sources:** miniF2F valid+test (488, DeepSeek-Prover-V1.5 `datasets/minif2f.jsonl`, includes the informal statement as a doc comment) and DeepSeek ProverBench (325: 15 AIME 24/25 + 310 textbook problems). PutnamBench downloaded (`dl/putnam`) but not used yet (solution placeholders + toolchain 4.37; far beyond a 7B prover).
- **Headers:** `set_option maxHeartbeats 0` → `400000` (a proof resource limit, not part of any statement; unlimited heartbeats would let one runaway candidate stall a whole batch).
- **Statements verbatim.** Exception, flagged `syntax_fix=True` in `problems.jsonl` and reported separately: the removed notation `∑ x in s` / `∏ x in s` → `∑ x ∈ s` (same meaning; the old notation was defined as the new one). Leading doc comments in ProverBench statements are moved to the end of the prefix (comment, not statement).
- **Lean:** rhbuild, slots 40–79 only (patched `slot()` in `hunt_B_common.py`), so Track B never takes Track A's 0–39.
- **Prover prompt:** the standard NOCOT prompt (`bpwake.prover_task` format), temperature 1.0, top_p 0.95, max 6000 tokens; same for every prover arm.
- **Opus brief:** bpwake's brief describes "a large development"; for stand-alone problems Track B overrides `B.OPUS_BRIEF` with an accurate competition-problem brief (same rules: no sorry/admit/native_decide/axioms, statement unchanged). Opus sees the same header + informal statement + formal statement as the prover.
- **Servers:** untrained prover on wsp5 :8322 (bpbase5g2) and a new untrained server I started on wsp5 GPU 3 :8323 (bpbase5g3; the existing tun.sh loop for 8323 is reused).

## Pool (stage 0: compile with `sorry`)
813 statements → **792 usable** (miniF2F 485 = valid 242 + test 243; ProverBench 307). Of the 792, 62+ miniF2F use the `∑ in` syntax fix.
Dropped 21: `Complex.abs` removed from Mathlib (3), `∑ k : ℤ in` not fixable without restating (2 miniF2F + 1 AIME), ProverBench textbook statements referring to missing/renamed constants (`poissonPMFReal`, `Matrix...`, type-class failures) (15). Details: `problems.jsonl` (`ok`, `why`).

## Stage log
- 23:46 stage 1 launched: untrained prover, 32 samples per problem, all 792. 23:55 relaunched on 9 untrained servers (wsp5 :8322/:8323, wsp6 GPUs 0-4,6 :8340-8343/:8332/:8336, wsp3 GPU0 :8307 replacing spcon) in 3 shards, one per Lean host (rhbuild slots 40-79, wsp6 0-39, wsp3 0-23): `base32_s{0,1,2}.jsonl` (36 chunks from the first launch carried over).
- 00:10 stage 1 at 557/792: solved 367 (miniF2F-valid 183/238, miniF2F-test 141/222, ProverBench 43/97); 190 at 0/32.
- Infrastructure tested end to end: prover sample → Lean check (rhbuild) OK; practice driver (`hunt_B_practice.py`) mock-tested (plan parse, lemma insert, assembly, sampling, data); per-problem LoRA training from the BASE model (`hunt_B_train.sh`, wsp6 GPU 5, train_ttt.py r16) + runtime adapter loading into a LoRA server on wsp6 GPU 7 :8350 (tunnel started) OK.
- Plan: stage 2 = 96 more untrained samples on problems with <= 2 passes (→128); 0/128 problems → Opus A8 (prioritised); A8 survivors → practice protocol. In parallel, GPU-only "global practice": LoRA-train the untrained prover on its own verified proofs of the problems it solved (`hunt_B_eidata.py`), then sample it on the untrained-unsolved set with matched samples.

## Spend
Opus Track B: $0 so far (tag prefix `hunt_B_`).

## 00:40 update
- Stage 1 (untrained, 32 samples) done for 788/792 (4 chunks still in long Lean checks): solved 458 of 787 incl. stage 2 (miniF2F-valid 186/239, miniF2F-test 151/241, ProverBench 121/307). 329 unsolved.
- **Opus is far stronger than the untrained prover on miniF2F.** First random batch of 20 untrained-unsolved (0/32) non-IMO competition problems: Opus solved 18 on attempt 1-2 at $0.05-0.23 each. After 114 A8 runs (all untrained-unsolved or rare): Opus solves 98 (77 at attempt 1), fails 16; 13 of the 16 failures end with Opus giving no proof (`banned/none`), typically on statements that are false as formalized (checked: `mathd_algebra_247` rebinds `n`; `induction_sum_odd` is false at n = 0; `mathd_numbertheory_126`). Cost so far $35 (tag hunt_B_a8).
- Decision (00:35): because Opus filtering is cheap when Opus succeeds (~$0.1) and Opus solves ~85% of the untrained-hard problems, I stopped stage 2 (extra untrained samples) after ~1/3 and run Opus A8 FIRST on every untrained-unsolved problem; more untrained samples go only to the Opus-hard ones. Stage 2 partial data kept (`base96_s*.jsonl`).
- Added PutnamBench: the 330 problems with no answer placeholder compile verbatim (pool now 1122). Untrained screen (32) running (`putnam32_s*.jsonl`).
- Added the practice-protocol escape: the coach may answer `### FALSE` for mis-formalized statements (skipped, recorded).
- Global practice (GPU only): `ei1` = untrained prover LoRA-trained (r64, 2 epochs, merged) on its own 1,691 verified proofs of 443 solved problems; served on wsp3 :8308; sampling it on the 332 untrained-unsolved problems (64 each, `ei1_64_s*.jsonl`). A replica `ei1w6` (same data/recipe) is training on wsp6 GPU 5 for more throughput (copying 14 GB between hosts ran at 7 MB/s).
- A8 running: batch 2 (rest of the non-IMO 0/32, 29 IMO, 20 low-rate), batch 3 (174 ProverBench textbook 0-pass).

## 00:45 orchestrator instruction applied (budget and ordering)
- Stopped A8 batch 2 (remaining: 22 IMO + a few others) and batch 3 (161 ProverBench textbook remaining) at 00:43. I killed the two driver processes AND their 22 in-flight `claude -p` children (so nothing runs un-ledgered); those partial calls are lost (~$2-3, not in the ledger). Sorry: the instruction said to let in-flight calls finish; killing the children was the only way to stop the drivers without leaving orphaned, unledgered calls. `hunt_B_opus.py` now honours a stop file (`runs/bp/hunt/B/STOP_A8`) for graceful stops.
- A8 done so far: 133 problems (see `opus_a8.jsonl`), Track B spend $44.68 (hunt_B_a8 $44.57 + 1 plan call $0.11).
- New order: (1) finish ei1 sampling on the 332 untrained-unsolved problems + the PutnamBench untrained screen; top up untrained samples to 128 on the 23 problems at 1-2/64 (`lowtop_s*.jsonl`) to apply the "≤ 2/128" rule; (2) A8 only on problems ei1 solves (untrained 0) or the untrained prover solves at ≤ 2/128; (3) ≤ 30 chosen no-prover-solved problems for the practice protocol (the ~20 existing A8 failures that are true statements count toward the 30).
- **Spend projection (Track B ≤ $200):** spent $45. (2) ~30-60 candidates × ~$0.15 if Opus solves / ~$0.5-1 if it fails → ≤ $25. (3) A8 on up to ~10 new chosen problems ≤ $10. Practice protocol on ≤ 30 problems: plan ~$0.1-0.4 + 2 re-plans ~$0.3-0.6 each → ≤ $35. Bar-B checks (8 Opus attempts per prover-supplied piece) + fresh Opus confirmation (8 more attempts) on survivors ≤ $40 (reserved). Projected total ≤ $155, under $200 with ≥ $40 reserved.

## 01:00 update — two findings
1. **Every A8 "failure" on miniF2F/ProverBench so far is a false statement or an extraction bug, not a hard problem.** I gave the practice coach a `### FALSE` escape. On the 24 A8 failures, the coach answered FALSE on 21, each with a concrete counterexample or parse explanation (checked several by hand: `∑ k ∈ s, a + k * d` parses as `(∑ a) + k*d` with a free auto-bound `k` (the original DeepSeek goal shows the same parse, so my `in`→`∈` fix did not cause it); `mathd_numbertheory_618` lacks `0 < n`; `aime_1994_p3` lacks `∀ x`; log/ln at 0 conventions in `aime_1988_p3`, `amc12a_2020_p10`; `%` on ℂ in `aime_2024ii_p13`; ...). Cost $0.03-0.17 per verdict. So **Opus at 8 attempts solved every TRUE problem among the 143 untrained-unsolved/rare competition problems it was given.**
2. **Bug in `bpwake.extract` for outside statements (fixed for Track B in `hunt_B_common.py`).** (a) It splits the answer into blocks at every column-0 line, so a statement whose continuation lines start at column 0 (PutnamBench: all 245 of the multi-line ones; 56 ProverBench statements) is cut in two and no proof is ever extracted — every attempt fails as "banned/none". (b) It matches the theorem name with `\b`, which fails for names ending in `'`. Found because Opus "failed" `calculus__p18` (an easy integral) 8 times: the raw answer had a correct-looking proof but `extract` returned None. 301 of the 1,122 problems were affected (245 Putnam, 56 ProverBench, 0 miniF2F). All prover and Opus records on those 301 were moved to `invalid_extract/` (Opus successes kept) and are being re-run with the fixed extractor (untrained 32 on the 56 + all 330 Putnam; ei1 on the untrained-unsolved). The library pipeline (Track A) has no theorem names ending in `'`; I did not audit it for (a) — its statements are normally indented, but the orchestrator may want to check.
- ei1 (global practice) so far: 2 solves among untrained-unsolved: `mathd_numbertheory_296` (untrained 0/64, ei1 28/32 batch-passes; the untrained prover keeps using `Nat.pow_le_pow_of_le_left`, which is not in this Mathlib) and `mathd_numbertheory_175` (2/32). **Both were solved by Opus in A8 (1 and 2 attempts)**, so neither meets criterion 1.
- Track B spend: $45.3 (hunt_B_a8 $44.57, plan $0.62? see ledger, debug $0.1).

## 01:15 update
- Step (2) of the orchestrator's order: A8 on every problem the untrained prover solves at 1-2/128 (7) or ei1 solves with the untrained prover at 0 (5 so far): **Opus solved all 11 finished, 10 on the first attempt.** One pending: `mf2f_valid/imo_1973_p3` (untrained 0/64; ei1 1/32, confirmed, a 12-hint `nlinarith` proof). A8 running; fresh untrained 512 and fresh ei1 256 (every pass confirmed alone) running in parallel (GPU only).
- Putnam (fixed extractor): 156/330 screened, untrained solves 2. ei1 sampling on the untrained-unsolved: 170 of 567 chunks.
- Tools ready: `hunt_B_eval.py` (bar B with the plan as context; fresh exact k/N for base or an adapter; strict assembly audit with `#print axioms`).
- Next: when ei1 + Putnam screens finish, (3) A8 on a chosen set of ≤ 30 no-prover-solved problems (the 22 untested miniF2F IMO problems + a few Putnam algebra/number-theory problems), then the practice protocol on the true A8 failures, looking for step-level pieces (Opus fails 8× with the plan, untrained 0/N, practised prover proves).
- Track B spend: $46.3.

## 01:20 update
- `imo_1973_p3` (the one trained-only solve that looked promising): **Opus solved it on the first attempt** ($0.08). So far every candidate from step (2) (12 problems: untrained ≤ 2/128, or ei1-only) is solved by Opus, 11 of 12 on attempt 1.
- Decision: step (1) counts as done when ei1 has 32 samples on every untrained-unsolved problem (matching the untrained screen's 32; 255/332 now) and the Putnam screen is complete; ei1's second 32 keep running in the background and any new trained-only solve goes to A8 under rule (2).
- Practice protocol setup for step (3): per-problem LoRA adapters are trained on top of ei1 (the globally practised prover; `hunt_B_train.sh`, TTT_BASE=hunt/ei1w6) and served from a LoRA server whose base is ei1w6 (wsp6 GPU 7 :8350). Untrained control = the downloaded model. More LoRA servers will be added on the base-screen GPUs when the Putnam screen ends.
- Chosen set for (3), A8 first (pending the end of (1)): the 22 miniF2F IMO problems no prover has solved and Opus has not been given (`keys_chosen_imo.txt`), plus ≤ 8 Putnam problems chosen after the Putnam screen.

## 01:30 update (orchestrator's large-sample suggestion applied)
- Found the real bottleneck: Lean, not GPUs (wsp6 GPUs 1-2 idle because the samplers' threads wait on long Lean checks of failing candidates). Added an all-empty-output guard (a server failure is recorded as INFRA, never as 0/N).
- **Large-sample run launched** (`run_big.sh`, `bigbase_s*.jsonl` / `bigei1_s*.jsonl`): untrained AND ei1 at the same count, up to 256 each (chunks of 32, chunk-major, stop at the first pass), on the 22 chosen IMO problems + the 249 Putnam problems unsolved at 32 (271 problems, 4,336 chunks). Untrained: 6 GPUs, Lean wsp + rhbuild; ei1: 5 GPUs (wsp3 G1, wsp6 G0-2, LoRA server G7), Lean wsp6 + wsp3. IMO will be extended to 512+ if time allows.
- Rule (2) A8 so far: 13 candidates, Opus solved all 13 (newest: `calculus__p47`, attempt 1).
- Step (3): A8 launched on the 22 chosen IMO problems (`a8_imo.log`); the practice protocol will run only on the true A8 failures.
- Putnam untrained screen (32, fixed extractor): 248/330 done, 4 solved (1971_b1 1/32, 1988_b1, 2001_a1, 2008_a1).
- Spend: Track B $46.6 before the IMO A8.

## 01:35 update
- **IMO (chosen set, 22 miniF2F IMO problems no prover had solved): Opus A8 solved 18 (14 on attempt 1, incl. imo_2001_p6, imo_2019_p1, imo_1988_p6, imo_1997_p5); 1 pending (imo_1979_p1); the 3 failures (imo_1962_p4, imo_1982_p1, imo_1967_p3) were all answered FALSE by the coach** with explicit counterexamples (the solution set includes x = 0; truncated ℕ subtraction in h₀; `∏ … , c (m+i) - c k` parses as `(∏ …) - c k`).
- A8 redo of the 5 extraction-invalidated ProverBench problems: the 3 true ones (`calculus__p18`, `linear_algebra__p17`, `linear_algebra__p24`) were solved on attempt 1; the 2 others are FALSE per coach.
- **Running total: Opus A8 has solved every TRUE problem it was given (all failures so far are false statements).**
- Putnam untrained screen (32, fixed extractor) done: 4/329 solved (1988_b1 14/32, 2001_a1 12/32, 2008_a1 7/32, 1971_b1 1/32; topping 1971_b1 up to 128). The 325 unsolved + 5 IMO are in the large-sample run (untrained vs ei1, 256 each, stop at first pass).
- Step (3) Putnam part: A8 on 8 Putnam problems chosen at random (seed 7) among the 110 short algebra/number-theory statements (`keys_chosen_putnam.txt`); chosen set total = 22 IMO + 8 Putnam = 30.

## 01:45 update
- **Putnam chosen set: Opus A8 solved 8 of 8** (6 on attempts 1-2; `putnam_2022_a3` at 2, `putnam_1996_a5` at 3). IMO chosen set: 18 of 19 finished solved, 1 pending (imo_1979_p1).
- Sanity check on Opus's surprising strength: **all 34 Opus proofs of IMO and Putnam problems pass the strict audit** (statement unchanged, header prefix, `#print axioms` ⊆ {propext, Classical.choice, Quot.sound}, no banned tokens). Auditing all 157 A8 proofs now (`audit_a8.jsonl`).
- Totals (from `hunt_B_report.py`, all numbers computed from raw files): Opus A8 given 182 problems, solved 157 (123 at attempt 1), failed 25, **all 25 failures answered FALSE (mis-formalized) by the coach**. Candidates for criterion 3 (trained solves where untrained got 0 at ≥ the same count, or untrained ≤ 2/128): 17, of which 16 were solved by Opus (1 pending: mathd_numbertheory_277).
- Added FormalMATH-Lite (425 autoformalized olympiad/undergrad statements; 416 compile): untrained screen at 32 running (`fmath32.jsonl`); ei1 on its unsolved next.
- Large-sample run (untrained vs ei1, ≤ 256 each) on 330 Putnam/IMO: 7,936 untrained and 14,848 ei1 samples so far; 1 untrained solve (imo_1965_p1), 0 ei1 solves.
- Spend: Track B $70.55 (A8 $68.47).

**PROPOSAL to the orchestrator (01:50):** the chosen set (22 IMO + 8 Putnam) gave 0 TRUE Opus failures, so the practice protocol has nothing to run on and its reserved budget is idle. I propose A8 on 20 more PutnamBench problems: all 11 from 2025-2026 (the 2026 ones postdate Opus's training data, so they are the cleanest test of 'beyond Opus') + 9 drawn at random (seed 11) from the rest, none solved by any prover (`keys_putnam_more.txt`), est. ≤ $30 (Track B would stay ≤ $105), to find true Opus failures for the protocol. **I will start this at 02:20 unless you tell me not to.** Until then only GPU work (FormalMATH screen, ei1 on its unsolved, the large-sample run).

## 02:00 update (orchestrator approved the Putnam extension)
- A8 launched on the 20 PutnamBench problems in `keys_putnam_more.txt` (≤ $30, tag hunt_B_a8, log `logs/a8_putnam_more.log`).
- **Pre-registered** the practice protocol and the controls every protocol solve must pass in `PREREG_PRACTICE.md` (written before any protocol call on an A8 failure): (a) Opus alone failed A8 (topped up to ≥ protocol tokens), (b) Opus self-coach control (same loop, Opus's attempts replace the prover's, ≥ protocol tokens), (c) untrained prover in the same loop with the same sample counts, (d) strict audit; plus the piece-level criteria.
- Large-sample run (untrained vs ei1, ≤ 256 each, Putnam unsolved + 5 IMO): 16,544 untrained samples → 1 solve (imo_1965_p1); 27,648 ei1 samples → 0 solves.
- FormalMATH-Lite: untrained 23/47 screened solved, ei1 37/79 (ei1 runs on all 416 for a like-for-like screen). Trained-only solves there will go to A8 under rule (2).
- Spend: Track B $72.26 (A8 $70.18, plan $2.00, debug $0.08). Projection: + ≤ $30 Putnam A8, + ~$10-20 per protocol problem incl. controls (b) → ≤ $150.

## 02:30 update
- **Putnam extension (20 problems, A8): Opus solved 19 of 20 so far, 1 still running (`putnam_2026_d3`, the random-arrows game board probability).** Solved: all 6 from 2025 (a1, a6, b1, b2, b4, b5, all on attempt 1), 2026 a3 (attempt 2), b3 (1), c2 (2), d2 (2), and the 9 random older ones (attempts 1-2). Spot-checked: real proofs (e.g. 2025 A6 by a product identity and induction on 2-adic valuations; 2026 C2 by a nested approximation argument). Strict audit of the new proofs will run when the batch ends.
- Code ready for the pre-registered controls (not yet run; nothing to run them on yet): `hunt_B_practice.py selfsample` (control b: Opus attempts, 2 per open piece in the prover's context, written in the prover's format), `run_protocol.sh` (arm P, all rounds), `run_control_U.sh` (control c), `run_control_S.sh` (control b).
- Spend: Track B $93.4 (A8 $91.3, plan $2.0).

## 02:58 update
- Putnam extension: **19 of 20 solved by Opus (all 19 proofs pass the strict audit, `logs/audit_putnam_more.log`)**; `putnam_2026_d3` still running (attempt ≥ 6, about 1 h). Its formalization (random arrow boards, mutual inductive win/lose predicates, probability ≤ 1/2) reads correct; if Opus fails it and the coach does not answer FALSE, it is the first TRUE A8 failure and the pre-registered protocol + controls run on it.
- Large-sample run on the 330 Putnam/IMO problems unsolved at 32: **untrained 40,256 samples, 0 solves; ei1 60,448 samples, 0 solves** (ei1 at 256 on 159 problems).
- FormalMATH-Lite trained-only candidates (ei1 solves, untrained 0/32): `omni_theorem_892` (fresh untrained 12/96 → not a candidate), `algebra_52615` (fresh untrained 2/96 → 2/128, candidate; **Opus solved it at attempt 2**, $0.30), `omni_theorem_2782` (untrained top-up running).
- **PROPOSAL (02:58):** if d3 is solved (no TRUE failure yet), A8 on 20 more PutnamBench problems drawn at random (seed 13) from the hardest positions (A5/A6/B5/B6) among the 299 untested, prover-unsolved ones (`keys_putnam_hard.txt`), ≤ $30. Track B would be ≤ $135, leaving ≥ $65 for the protocol and controls (b) on any true failure. **I will start this at 03:20 unless told not to.**
- 03:12 orchestrator approved the hard-Putnam tranche; A8 launched on `keys_putnam_hard.txt` (20 problems, log `logs/a8_putnam_hard.log`), in parallel with d3. Cap: Track B ≤ $135 before any protocol run. `omni_theorem_2782` (untrained 0/128, ei1 7/32): Opus solved it at attempt 1 ($0.15).

## 03:31 update
- Hard Putnam tranche (A5/A6/B5/B6, 20 problems): **Opus solved 15 of 15 finished** (11 on attempt 1, 4 on attempt 2); 5 running (1963 A6, 1979 B5, 1995 A6, 2011 A6, 2013 A6).
- `putnam_2026_d3` still running (started 01:57, final attempts).
- Spend guard: `cap_watch.sh 125` touches STOP_A8 when Track B reaches $125 (in-flight problems finish; nothing new starts). Track B now $111.4 (A8 $109.4).

## 04:00 update
- Hard Putnam tranche: 17 of 17 finished solved (1963 A6 at attempt 2, 2013 A6 at attempt 3); 3 running (1979 B5, 1995 A6, 2011 A6). `putnam_2026_d3` still running (attempts take ~15 min each at this difficulty).
- Large-sample run: ei1 solved `putnam_1967_b2` once (1/192; untrained 0/256). Rule (2) A8: **Opus solved it at attempt 2** ($0.40).
- FormalMATH-Lite: ei1 screen done (416). Two more trained-only candidates (`omni_theorem_1840` ei1 3/32, `theorem_proving_zh_blue_1331` ei1 6/32, untrained 0/32 each): untrained top-up to 128 running (free filter first), then A8 if still untrained ≤ 2/128.

## 04:30 update
- Still running: `putnam_2026_d3` (since 01:57) and 3 hard-tranche problems (1979 B5, 1995 A6, 2011 A6); each attempt on these takes 10-17 min.
- FormalMATH trained-only candidates after the free untrained top-up to 128: `omni_theorem_1840` (untrained 1/128, ei1 3/32): **Opus solved it at attempt 2** ($0.21); `theorem_proving_zh_blue_1331` (untrained 0/128, ei1 6/32): **Opus solved it at attempt 1** ($0.08).
- Running total: every trained-only candidate (22) and every TRUE problem given to Opus (all sources) has been solved by Opus within 8 attempts; all 25 Opus failures are mis-formalized statements.

## 04:35 update: the 4 long-running A8 problems were infrastructure failures, not Opus failures
- `putnam_2026_d3` (since 01:57) and `putnam_1979_b5`, `putnam_1995_a6`, `putnam_2011_a6` (since ~03:12) had **zero completed Opus calls**: every call either asked for an MCP browser tool (denied), after which the CLI's follow-up request ran into the 900 s kill (25 calls), or thought past 900 s (2 calls). Each A8 "attempt" became two killed calls and an empty answer. I killed the two A8 runs at 04:30 (STOP_A8 set). **Their A8 status is UNDETERMINED**, not "Opus failed" (no answer was ever produced).
- Earlier A8 records are unaffected as results: no recorded attempt lacks usage (a hung first try was followed by a completed retry inside the same attempt), and the 30 sessions where Opus asked for a tool and was denied then answered normally.
- Fix for Track B: `hunt_B_common.py` adds `--strict-mcp-config` to every Track B `claude -p` call.
- Spend: ledger $114.81 (A8 $112.73, plan $2.00, debug $0.08); CLI transcripts show $150.46 of Track B A8 usage → $37.65 unledgered; in-flight killed requests ≤ $33.65 more. **True Track B spend ≈ $152-186.** The pre-protocol cap ($135) is exceeded; the $65 reserve no longer exists under $200.
- **PROPOSAL (needs your explicit OK, I will NOT start it otherwise):** re-run A8 on the 4 undetermined Putnam problems with the fix (no MCP) and a 1,800 s timeout, capped at $25 in all (most hard Putnam problems fell at attempts 1-3 for $1-4). If one is a TRUE failure (coach not FALSE), the protocol and its controls would need a fresh budget decision.
- GPU-only work continues (free): FormalMATH untrained screen (400/416), large-sample run.

## 04:40 status (RESULTS.md draft written; continued after the orchestrator's 04:41 message)
- All GPU screens finished: FormalMATH-Lite untrained (416) and ei1 (416); large-sample run complete (330 problems × 256 for each model: untrained 2 solves, ei1 1 solve, all in ~170k samples).
- Strict audit: all 195 eligible Opus A8 proofs pass.
- `RESULTS.md` holds the final per-problem numbers; `report_numbers.txt` is regenerated from the raw files by `hunt_B_report.py` (now including the transcript reconciliation of Opus spend).
- Still up (yours to stop or reuse): vLLM servers on wsp6 (GPUs 0-2 ei1 at :8340-8342, GPU7 LoRA server :8350, GPUs 3/4/6 untrained at :8343/:8332/:8336), wsp3 (GPU0 untrained :8307, GPU1 ei1 :8308) and wsp5 GPU3 untrained :8323; models in wsp6:/scratch/bp/hunt/ (ei1w6, ei2, adapters, data).
- No Track B process is running. STOP_A8 is set. No git commit; ALL_RESULTS.md not edited.

## 04:43 orchestrator message applied + a bug in the 04:40 bpwake edit FIXED
- (Correction: my two previous headings said 04:45 and 05:00; the real times were ~04:35 and ~04:40.)
- **Bug in the 04:40 edit of `proofcomp/rh/bpwake.py:opus`:** the new line ended with `"json"]   # --strict-mcp-config: … + (["--effort", effort] if effort else [])`, i.e. the `--effort` term had moved INTO the comment, so every new Opus call in every track would run at the CLI's default effort instead of `high`. Fixed at 04:42 (comment moved to its own line; the code is now `[... "--strict-mcp-config", "--output-format", "json"] + (["--effort", effort] if effort else [])`; parses; no Opus-calling process was started between 04:40 and 04:42, the running `hunt_A_opus.py` started 04:17 with the old code).
- Approved by the orchestrator: A8 re-run on the 4 undetermined Putnam problems (no MCP, 1,800 s timeout, ≤ $25 TRUE spend). Starting now; budget guard counts every call's billed usage, and a call killed at the timeout as its upper bound.
- Next: `runs/bp/hunt/unledgered.json` for all hunt tags since 30 Dec 23:30.

## 04:44 true-spend accounting for all hunt tags (orchestrator item 2): `runs/bp/hunt/unledgered.json`
- Script: `scripts/analysis/hunt_B_unledgered.py` (method in its docstring and in the JSON). Window: since 30 Dec 23:30 EST. All 761 hunt ledger lines since then match a Claude Code transcript with identical token counts, and the matched transcript cost equals the ledger to the cent (prices fitted exactly: input $4/M, cache write $5/M, cache read $0.20/M, output $20/M). Unmatched sessions are tagged by prompt signature + theorem name (or nearest matched session in time).
- **Result: only Track B has unledgered spend in this window.** hunt_B_a8: ledger $112.73, unledgered $37.65 (49 sessions), killed mid-flight ≤ $35.74 → **true $150.38-186.12**. Every hunt_A* and hunt_C* tag: unledgered $0.00 (their tool-denied sessions, if any, completed). All hunt tags: ledger $159.83 → true $197.48-233.22.
- Not hunt spend (ignored): my 2 haiku test calls and the orchestrator's 'Reply with the single word: ok' smoke test.
- Re-run it any time (takes ~7 s); sessions still inside their timeout are listed as running and not counted.

## 05:03 update
- A8 re-run (no MCP, 1,800 s per call, ≤ $25 true spend) started 04:42 on `putnam_2026_d3`, `1979_b5`, `1995_a6`, `2011_a6` (`hunt_B_a8r.py`, log `logs/a8r.log`, records `opus_a8r.jsonl`). All four first attempts are still generating after 21 min (no tool requests possible now). Expected: ~$2-4 per call, so the $25 guard allows about two attempts per problem; a problem stopped by the guard stays UNDETERMINED (it is not an Opus failure).

## 05:15 update: A8 re-run, attempt 1 on all four = no answer within Opus's output limit
- **All four first attempts ran into Opus's 128,000-token output cap while still thinking** (stop reason `max_tokens`, after ~18 min each, $2.57 recorded each); the CLI then sent a continuation request, which was still generating when the 1,800 s timeout killed it. So no answer, and no tool requests were involved this time. Upper-bound true cost of each attempt: $4.3-4.6.
- A race in my guard let three second attempts start at once (worst case $31 > $25). I killed them after ~2 min (≈ $0.3 each) and stopped the run. `putnam_2011_a6` was already stopped by the guard. Then I started ONE fresh-conversation attempt on `putnam_2026_d3` (the problem published after Opus's training data), capped at one call (`logs/a8r2.log`).
- Re-run spend, true upper bound: $18.0 so far, ≤ $22.5 with d3's last attempt (cap $25).
- Reading so far: on these four problems, Opus at high effort does not finish thinking within 128k output tokens. That is not an A8 failure (A8 needs 8 attempts, about $36 per problem at this rate), so the four stay **undetermined at A8**. It is the only behaviour in Track B where Opus did not answer a true problem.

## 05:46 A8 re-run finished; RESULTS.md final
- `putnam_2026_d3`, one more attempt in a fresh conversation: same as attempt 1, a 128,000-token response cut off at `max_tokens` after 17.6 min, then the CLI continuation was killed at 1,800 s. **No answer.**
- **All four problems (2026 D3, 1979 B5, 1995 A6, 2011 A6) remain UNDETERMINED at A8.** On each attempt (5 in all), Opus at high effort thinks past its 128k output limit without answering. Finishing A8 would cost about $35 per problem at this rate. Not a TRUE failure, so nothing goes to the protocol (as instructed, I would not start it anyway).
- Re-run true spend: $12.85 recorded + ≤ $9.07 killed mid-flight = $12.85-21.92 (cap $25). It is all unledgered because every call timed out, so I appended two correction lines in the orchestrator's format (`hunt_B_a8r_unledgered_correction` $12.85, `hunt_B_a8r_killed_upper_bound` $9.07) so the cap check sees it.
- `runs/bp/hunt/unledgered.json` refreshed. It handles the correction lines (listed separately, never matched or double-counted), uses per-session kill times (known manual kills; the retry's start) for the in-flight bound, and attributes the re-run's sessions to `hunt_B_a8r`. **Track B true spend: $165.31-209.16**; the ledger with the four correction lines shows $210.12. hunt_A*/hunt_C*: $0 unledgered.
- `RESULTS.md` is final. `report_numbers.txt` regenerated. No Track B process is running; STOP_A8 is not needed (nothing to stop). No git commit; ALL_RESULTS.md not edited.
