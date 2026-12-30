# Pre-registration: adaptive practice protocol v2 (written 30 Dec 2026, 08:00 EST, before any run)

Agreed with the user on 30 Dec. Every choice below is fixed before the run. Any later change is logged at the bottom with its reason, and the analysis reports both the planned and the changed version.

## Question
On ONE fixed test set, does the adaptive protocol prove theorems that Opus alone cannot, and does it do so at a lower Opus cost (dollars and tokens)?

The protocol has three parts:
- Opus coaches and splits only what blocks.
- A small prover practises.
- Opus reads the prover's exploration and tries again.

Separately: does a per-problem specialist prover, reset from the base each round, help over the general prover?

## Test set (fixed)
- **Pool:** whole theorems from the four sets (det1, det2, der1, con1) in E2's random sample that meet all four conditions:
  - Opus failed them in 4 rounds (2 original + 2 E2);
  - the earlier fixed-plan pipeline (rounds 0–3 with practice and sub-ladders) did not solve them;
  - they have a valid ladder;
  - at least one ladder step is still unproved.

  This gives 134 theorems (136 with a valid ladder, minus 1 with no open step, minus 1 the fixed-plan pipeline solved in a later round; E2's "system solved" flag was set after round 1, so theorems solved in any round are excluded).
- **Selection:** in each set, sort by number of unproved ladder steps (ascending), break ties by md5(key), and take the first 12. That is 48 theorems; the list is frozen in `runs/bp/adapt2/main/targets.json` (md5 of the key list dcd688de53a4cf951659492176acb11d). 66 open ladder steps in total: 30 theorems have 1 open step, 18 have 2.
- Every theorem is already beyond Opus alone at 4 attempts. The fixed-plan pipeline's step proofs from rounds 0–3 are the shared starting state for every arm.

## Arms (all on the same 48 theorems)
- **P, protocol + general prover.** The prover is the practised prover from rounds 1–3 (bpc3), never trained on these theorems' open steps.
- **S, protocol + per-problem specialist.** Each round, every unsolved theorem gets a fresh LoRA adapter trained from the base (bpc3), reset each time, on that theorem's own prover-found verified proofs:
  - pre-existing step proofs;
  - P's and S's proofs of its tree nodes.

  Opus's proofs are excluded. Recipe: 2 epochs, at least 24 optimizer steps, rank 16.
- **F, fixed plan.** The original ladder only, with no coaching. The general prover gets the same number of attempts as P on that theorem in that round, spread over the theorem's unproved ladder steps.
- **O, Opus alone.** 4 more attempts with Lean feedback (fresh conversation, the same procedure as E8 (a)), giving 8 attempts in total. Per-attempt tokens and cost are logged.

## The protocol (P and S share one coach tree)
- **Rounds:** 4.
- **Coach (Opus, high effort)**, per unsolved theorem:
  - It sees the whole plan as a tree: ladder steps, and the lemmas it split each blocking item into. Every node is marked proved or not proved, with pass counts.
  - For up to 3 work items (the deepest unproved nodes that block the plan), it sees the prover's exploration: pass counts and its 2 most recent failed attempts with Lean's errors, plus the proofs it found for nearby lemmas.
  - For each work item Opus must do one of two things:
    - (a) prove the item itself, using the exploration; or
    - (b) split it into at most 4 smaller lemmas, plus a proof of the item from them.
  - Proved nodes are never removed.
  - One repair call is allowed if Lean rejects the answer.
  - The coach follows the union of P and S: a node counts as proved if either arm proved it. Both arms get the same tree.
- **Practice:** per arm and unsolved theorem, up to 8 unproved nodes (deepest and newest first), 32 attempts each. Only nodes this arm already proved may appear in a practice prompt.
- **Solved:** every ladder step is resolvable. A node is resolvable if:
  - the arm's prover proved it, Opus proved it (a), or a pre-existing proof exists; or
  - one of its assemblies uses only resolvable nodes.

  The whole theorem must then compile with Lean, with no `sorry`. Every solve gets the strict audit afterwards: real file prefix, `#print axioms` standard only, statements unchanged.

## Outcomes and analysis (fixed)
- **Primary 1.** Theorems solved out of 48 by P, S, F and O. Paired sign tests for P vs O, S vs O, (P or S) vs O, P vs F, and S vs P.
- **Primary 2 (beyond Opus, bar A8).** Theorems solved by P or S that O does not solve with 8 attempts in total.
- **Primary 3 (cost).** Opus dollars and tokens per solved theorem, protocol (coach calls) vs O (attempt calls), plus the curve of theorems solved against cumulative Opus dollars. GPU-hours for practice and training are reported too.
- **Secondary.**
  - **Bar B on every protocol solve:** Opus proves every prover-proved node of the winning tree (2 attempts each), and the same tree then compiles.
  - **Exploration control:** for every item Opus proved after reading the exploration, Opus is asked again without it (2 attempts, same context), to test whether the exploration mattered.
  - Specialist vs general prover at item level, on items neither arm had proved before.
  - Blocking items per theorem over rounds.

## Budget
Experiments cap raised from $1,018.55 to $1,238.55 (the user approved about $200 on 30 Dec). Estimates: coach about $100, O about $60, controls about $20.

## Changes after registration
Implementation notes, written at launch (30 Dec, 12:30 EST), before any result. None changes the test set, the arms or the outcomes.
- Launched 12:26 EST: `scripts/adaptive2_run.sh main 1 4` (rounds 1-4) and the O arm (`adaptive2.py main opusalone`, Lean on rhbuild).
- The smoke-test coach call on theorem 0 (round 1, final code, same inputs) is kept as that theorem's round-1 coach call.
- Specialists for round R+1 train while the coach of round R+1 runs (they do not depend on each other). Round-0 specialists use the pre-existing proofs only; some theorems have just 1-2 such proofs (276 examples over 48 files).
- Every coach prompt is saved (`prompts/cR_TID.json`: plan and per-item exploration), so the exploration control reuses the exact plan text with the exploration removed and only the one item asked.
- Bar B counts the pre-existing ladder-step proofs as prover-found (the same prover found them in the fixed-plan pipeline), so Opus must re-prove those too. It stops at the first piece Opus fails, since bar B then fails.
- Infrastructure failures (Lean host or server errors) are retried once per round, then left out. They are counted in `infra.jsonl` and reported.
