# Track B practice protocol on outside problems: pre-registration (written 31 Dec 2026, ~02:00 EST, before the first protocol call on any A8 failure)

Code: `scripts/analysis/hunt_B_practice.py` (protocol), `hunt_B_train.sh` (per-problem adapters), `hunt_B_eval.py` (bar B, fresh k/N, strict assembly audit), `hunt_B_opus.py` (Opus alone). State: `runs/bp/hunt/B/practice/` (arm P), `practice_U/` (control c), `practice_S/` (control b).

## Which problems
Only problems that (i) Opus alone failed in 8 attempts with Lean feedback (`opus_a8.jsonl`, `ok=false`), and (ii) the coach does NOT answer `### FALSE` for (a mis-formalized statement is skipped and reported). No problem Opus solved enters the protocol. Problems whose header declares an `axiom` are excluded (they cannot pass the strict audit).

## The protocol (arm P), fixed in advance
- Up to 3 coach rounds per problem. Round 1: Opus writes 2-5 lemmas + a proof of the problem from them + 6-10 practice problems (PLAN prompt). Rounds 2-3: Opus reads the prover's attempts and Lean errors on the blocking pieces and proves / splits them, and may add ≤ 6 practice problems (REPLAN prompt, one repair call if its answer fails Lean). Opus high effort. Tag `hunt_B_practice` / `hunt_B_plan`.
- Each round: (1) the untrained prover samples 64 per open piece (blocking pieces + the problem itself) and 32 per practice problem with < 2 proofs; (2) a LoRA adapter (r16, 4 epochs, ≥ 30 steps) is trained, per problem, on top of ei1 (the untrained prover after one round of expert iteration on its own verified benchmark proofs) on ALL the prover's verified proofs of that problem's pieces and practice problems so far (never Opus's proofs, never a proof of the target itself unless the prover found it); (3) the adapter samples 64 per open piece + the problem and 32 per unsolved practice problem.
- A piece is proved when some recorded proof (prover's or Opus's) checks in its context (prefix + earlier pieces as `sorry` facts) and every earlier piece it mentions is proved. The problem is solved when its proof from its pieces is proved.

## Controls every protocol solve must pass (the orchestrator's list, 31 Dec 02:00)
- **(a) Opus alone** already failed A8. If the protocol used more Opus tokens on the problem (context read incl. cache + output, all calls) than the A8 run, Opus alone gets further attempts in a new conversation until it has used at least the protocol's tokens.
- **(b) Opus self-coach control:** the same loop, prompts and rounds, with Opus's own attempts replacing the prover's: each round every open piece (≤ 10, incl. the problem) gets one `opus_task(..., 2)` in the prover's context; the coach sees those attempts and errors in the same format. Run until it solves or has used at least the protocol's Opus tokens (more rounds if needed). If the self-coach solves, the protocol solve does NOT show that the prover mattered.
- **(c) Untrained prover in the same loop with the same samples:** an independent run of the identical loop (own coach calls) in which every prover sample comes from the untrained model (no adapter), with exactly the same sample counts per round. If it solves, training was not necessary.
- **(d) Strict audit** of the final proof: header prefix, statement unchanged, `#print axioms` ⊆ {propext, Classical.choice, Quot.sound}, no banned tokens (`hunt_B_eval.py assemble`).

## Piece-level (step-level X) claims
A piece the practised prover proved and the untrained prover did not is reported as a step-level X only if: (1)+(2) Opus fails it in 8 attempts with the plan as context (`hunt_B_eval.py barb`) at ≥ the protocol's Opus tokens on that problem's tree; (3) the untrained prover fails it with ≥ as many FRESH samples as the practised prover used on it (minimum 256), while a FRESH practised re-run (128) proves it (every pass confirmed alone); (4) its proof passes the audit with its stated dependencies.

## Reporting
Every problem that enters the protocol is reported (solved or not), with Opus tokens/$ per arm, prover samples per arm, and the piece table. Selection is post hoc, so any candidate gets fresh confirmations before it is reported as a result.
