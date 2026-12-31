# Track B, outside problems: results (31 Dec 2026, written 04:55 EST)

All numbers are computed from the raw files by `python3 scripts/analysis/hunt_B_report.py` (output: `report_numbers.txt`). Running log: `PROGRESS.md`. Pre-registration of the practice protocol and its controls: `PREREG_PRACTICE.md`.

## Answer
**No example was found.** No problem in the standard Lean benchmarks met criterion 1, "Opus alone fails 8 attempts with Lean feedback on a TRUE statement". Opus was given 225 problems and solved every one whose statement is true: 200 solved, 150 of them on the first attempt. Its 25 failures are all mis-formalized statements; the coach gave a concrete counterexample or parse error for each. So the pre-registered practice protocol had nothing to run on, and no protocol, self-coach or untrained-loop run was made. Four hard Putnam problems are **undetermined**, not failures, because of an infrastructure fault (section 5). Every trained-only success (22 candidates) was a problem Opus also solved, at attempt 1 or 2.

## 1. Pool (statements kept only if they compile unchanged with `sorry`)
| source | statements | usable | dropped (reason) |
|---|---|---|---|
| miniF2F test + valid (Lean 4 port) | 488 | 485 | 3 (`∑ k : ℤ in` cannot be rewritten without changing the text's meaning) |
| ProverBench | 325 | 307 | 18 (removed constants `Complex.abs`, `Matrix.dotProduct`, `poissonPMFReal`; instance failures) |
| PutnamBench (the 330 problems without a `_solution` placeholder) | 330 | 330 | 0 |
| FormalMATH-Lite | 423 | 416 | 7 |

- **Only syntax change:** the removed notation `∑ x in s` was rewritten to `∑ x ∈ s` (87 statements, flagged). The same meaning holds.
- **Header change:** `maxHeartbeats 0` → `400000`.
- **Ineligible problems:** 94 ProverBench problems declare `axiom`s in their header, so a proof of them cannot pass the strict audit. They were screened but cannot meet criterion 4.
- **Extraction bug fixed (31 Dec 00:55):** the shared proof extractor cut multi-line statements at column-0 lines. This hit 245 Putnam and 56 ProverBench problems. They were re-extracted and every affected record re-run; the voided records are kept in `invalid_extract/`.

## 2. The small prover (DeepSeek-Prover-V2-7B; T = 1.0; standard non-chain-of-thought prompt; every pass confirmed alone in Lean)
| set | problems | untrained: solved (samples) | trained ("ei1"): solved where untrained failed |
|---|---|---|---|
| miniF2F test | 243 | 151 (11,680) | 4 |
| miniF2F valid | 242 | 186 (10,048) | 3 |
| ProverBench | 307 | 136 (14,176) | 3 |
| PutnamBench | 330 | 4 at 32 each; +1 (1977 A5, 1/288) in the large run | 1 (1967 B2, 1/192; untrained 0/288) |
| FormalMATH-Lite | 416 | 215 (13,792) | 2 (untrained 0/128 after a top-up) |

- **The trained prover ("ei1"):** the untrained model after one round of expert iteration on its own 1,691 verified proofs of 443 benchmark problems (LoRA r64, 2 epochs).
- **Large-sample run (complete):** on the 330 Putnam/IMO problems unsolved at 32, both models got the same cap of 256 samples each, stopping at the first pass; 329 of 330 problems reached the full 256 for each model.
  - Untrained: 84,864 samples, 2 solves (imo_1965_p1, putnam_1977_a5).
  - Trained: 84,992 samples, 1 solve (putnam_1967_b2).
- **Criterion-3 candidates:** 22 in all, counting both trained solves with the untrained model at 0 and problems the untrained model solves at ≤ 2 of 128. Opus solved all 22, at attempts 1-2 (list in `report_numbers.txt`).
  - Clearest training effect: `mathd_numbertheory_296`, trained 28/32 vs untrained 0/64. The untrained model keeps calling `Nat.pow_le_pow_of_le_left`, which is absent from this Mathlib; the trained model learned to avoid it. Opus solved this problem at attempt 1.
  - `putnam_1977_a5` (untrained 1/288, trained 0/256) was not given to Opus. Because the trained model fails it, it cannot meet criterion 3.

## 3. Opus alone, 8 attempts with Lean feedback
- **Method:** `bpwake.opus_task`, high effort, stopping at the first success. Opus gets the same header, informal statement and formal statement as the prover.
- **Ordering (cheapest filter first, as instructed):**
  1. every trained-only or near-miss prover solve;
  2. a chosen set: the 22 miniF2F IMO problems no prover solved, plus 8 random short Putnam algebra and number-theory problems;
  3. after approval, 20 more Putnam problems: all 11 from 2025-26 plus 9 random;
  4. 20 random Putnam problems from the hardest positions (A5/A6/B5/B6).

| group | solved / given | Opus $ (ledger) |
|---|---|---|
| miniF2F test | 67 / 76 | 17.06 |
| miniF2F valid | 35 / 42 | 9.71 |
| miniF2F IMO | 27 / 30 | 19.25 |
| ProverBench | 22 / 28 | 12.81 |
| PutnamBench before 2025 | 35 / 35 (+3 undetermined) | 32.52 |
| PutnamBench 2025-2026 (released after Opus's training data) | 10 / 10 (+1 undetermined: 2026 D3) | 14.43 |
| FormalMATH-Lite | 4 / 4 | 0.74 |
| **total** | **200 / 225** (attempt 1: 150, 2: 43, 3: 5, 5: 2) | 106.53 |

- **All 25 failures are mis-formalized.** The coach answered FALSE for every one, with a reason. Examples:
  - `imo_1982_p1`: truncated ℕ subtraction.
  - `imo_1967_p3`: `∏ …, c (m+i) - c k` parses as `(∏ …) - c k`.
  - `amc12a_2020_p10` and `aime_1988_p3`: `Real.log 0 = 0`.
  - `mathd_numbertheory_618`: missing `0 < n`.
- **Strict audit:** all 195 eligible Opus proofs pass. The audit checks:
  - the header prefix;
  - the statement unchanged;
  - `#print axioms` ⊆ {propext, Classical.choice, Quot.sound};
  - no banned tokens.

  The 5 other proofs are of axiom-header problems. The audited proofs include all 10 Putnam 2025-26 proofs; for example, 2025 A6 via a product identity and 2-adic induction, and 2026 C2 via a nested approximation argument.

## 4. Practice protocol and controls
- **Pre-registered before any protocol call** (`PREREG_PRACTICE.md`):
  - (a) Opus alone fails, topped up to the protocol's tokens;
  - (b) Opus self-coach control, with the same loop but Opus's own attempts replacing the prover's;
  - (c) the untrained prover in the same loop with the same sample counts;
  - (d) strict audit.
- **Code is ready and was mock-tested:** `hunt_B_practice.py` (incl. `selfsample` for control b), `run_protocol.sh`, `run_control_U.sh`, `run_control_S.sh`, `hunt_B_train.sh` (per-problem adapters on the trained prover), `hunt_B_eval.py` (Opus with the plan, fresh k/N, assembly audit).
- **Nothing was run on any problem**, because no TRUE A8 failure exists. The coach's round-1 calls on the 25 A8 failures served only as the FALSE check.

## 5. Infrastructure fault found (affects every track that uses `bpwake.opus`)
- **What happens:**
  - `claude -p --tools ""` still exposes the user's MCP servers. On hard problems Opus sometimes calls `mcp__playwright__browser_navigate`, aiming at live.lean-lang.org.
  - The call is denied. Checked: no MCP call was executed in any /tmp session of the last 6 days, so no result is contaminated.
  - The CLI then sends a follow-up request, and the process is killed at the 900 s timeout. There is no answer and no ledger entry, but the tokens are billed.
- **Effect on results:**
  - `putnam_2026_d3`, `1979_b5`, `1995_a6` and `2011_a6` got **zero completed Opus calls** in 1.3-2.5 h: 25 such hangs and 2 plain timeouts. I stopped them at 04:30. Their A8 status is undetermined, not "Opus failed".
  - Earlier records are valid. No recorded attempt lacks usage, and 30 other sessions where Opus was denied a tool went on to answer normally.
- **Effect on spend:**
  - Track B's ledger says $114.81: A8 $112.73, plan $2.00, debug $0.08.
  - Claude Code's own transcripts record $150.46 of Track B A8 usage, so **$37.73 is unledgered**.
  - Requests killed mid-flight add at most about $34 more.
  - **True Track B spend is about $152-186**, over the $135 pre-protocol cap. I stopped all Track B Opus spending (STOP_A8). There were also 2 untagged haiku test calls ($0.04).
- **Fix:**
  - Track B's calls now add `--strict-mcp-config` (`hunt_B_common.py`); tested, the model then has no tools.
  - Suggested for everyone: add the same flag to `proofcomp/rh/bpwake.py:opus`, and reconcile each track's spend against `~/.claude/projects/-private-tmp/*.jsonl`.

## 6. What is and is not shown
- **Shown, on standard benchmarks:**
  - With 8 attempts and Lean feedback, Opus (high effort) proves every TRUE problem it was given: 200 of 200, across miniF2F, ProverBench, PutnamBench (including 10 problems from 2025-26) and FormalMATH-Lite. Every one of its proofs passes the strict audit.
  - Every one of its failures was a false formalization.
  - The 7B prover, untrained or after global practice, solves a subset of what Opus solves. On the 330 hard Putnam/IMO problems it gets 3 solves in about 170k samples.
  - Global practice (ei1) does switch on some problems the untrained prover never solves (e.g. 28/32 vs 0/64). Each of these is easy for Opus.
- **Not shown:** whether the practice protocol can extend Opus on outside problems. No outside problem beyond Opus was found to test it on. The 4 undetermined Putnam problems are the only open candidates. Re-running them with the fix (no MCP tools, 1,800 s timeout) would cost about $25 at most. This was proposed in PROGRESS.md and needs explicit approval, because the budget is exhausted.
- **For comparison:** the only confirmed example so far (ALL_RESULTS #36, Track A) is a step inside the project's own development. There, practice taught a search idiom (`apply Subtype.ext; apply?`) that the untrained prover never finds. The outside benchmarks contain no such items that Opus cannot already do.
