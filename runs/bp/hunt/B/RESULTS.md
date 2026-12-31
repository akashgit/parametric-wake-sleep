# Track B, outside problems: results (final, 31 Dec 2026, EST)

All screening numbers are computed from the raw files by `python3 scripts/analysis/hunt_B_report.py` (output: `report_numbers.txt`). The true Opus spend of every hunt tag comes from `python3 scripts/analysis/hunt_B_unledgered.py` (output: `runs/bp/hunt/unledgered.json`). Running log: `PROGRESS.md`. Pre-registration of the practice protocol and its controls: `PREREG_PRACTICE.md`.

## Answer
**No example was found.** No problem in the standard Lean benchmarks met criterion 1: "Opus alone fails 8 attempts with Lean feedback on a TRUE statement".

- **Solved:** Opus was given 229 problems. It solved 200 (150 on the first attempt), and all 200 proofs pass the strict audit.
- **False statements:** Opus failed 25, and the coach judged every one of these a mis-formalized statement, giving a concrete counterexample or parse error.
- **Undetermined:** the last 4 problems are hard Putnam problems. Opus at high effort never produced an answer for them: in each attempt it hit its 128,000-token output limit while still thinking. The budget allowed only 1-2 of the 8 attempts.

So there was no TRUE A8 failure for the pre-registered practice protocol to run on. No protocol run, self-coach control or untrained-loop control was made. Every trained-only prover success (22 candidates) was a problem Opus also solved, at attempt 1 or 2.

## 1. Pool (statements kept only if they compile unchanged with `sorry`)
| source | statements | usable | dropped (reason) |
|---|---|---|---|
| miniF2F test + valid (Lean 4 port) | 488 | 485 | 3 (`∑ k : ℤ in` cannot be rewritten without changing the text) |
| ProverBench | 325 | 307 | 18 (removed constants `Complex.abs`, `Matrix.dotProduct`, `poissonPMFReal`; instance failures) |
| PutnamBench (the 330 problems without a `_solution` placeholder) | 330 | 330 | 0 |
| FormalMATH-Lite | 423 | 416 | 7 |

- **Edits:** the only change to any statement is the removed notation `∑ x in s` → `∑ x ∈ s` (87 statements, flagged); the meaning is the same. The header change `maxHeartbeats 0` → `400000` also applies.
- **Ineligible problems:** 94 ProverBench problems declare `axiom`s in their header. A proof of them cannot pass the strict audit, so they cannot meet criterion 4; they were screened anyway.
- **Extraction bug (fixed 31 Dec 00:55):** the shared proof extractor cut multi-line statements at column-0 lines. This hit 245 Putnam and 56 ProverBench problems, which were re-extracted. Every affected record was re-run; the void records are kept in `invalid_extract/`.

## 2. The small prover (DeepSeek-Prover-V2-7B; T = 1.0; standard non-chain-of-thought prompt; every pass confirmed alone in Lean)
| set | problems | untrained: solved (samples) | trained ("ei1"): solved where untrained failed |
|---|---|---|---|
| miniF2F test | 243 | 151 (11,680) | 4 |
| miniF2F valid | 242 | 186 (10,048) | 3 |
| ProverBench | 307 | 136 (14,176) | 3 |
| PutnamBench | 330 | 4 at 32 each; +1 in the large run (1977 A5, 1/288) | 1 (1967 B2, 1/192; untrained 0/288) |
| FormalMATH-Lite | 416 | 215 (13,792) | 2 (untrained 0/128 after a top-up) |

- **The trained prover ("ei1"):** the untrained model after one round of expert iteration on its own 1,691 verified proofs of 443 benchmark problems (LoRA r64, 2 epochs).
- **Large-sample run (complete):** the 330 Putnam/IMO problems unsolved at 32 samples, with both models at the same cap of 256 samples each, stopping at the first pass. 329 of the 330 problems reached the full 256 for each model.
  - Untrained: 84,864 samples, 2 solves (imo_1965_p1, putnam_1977_a5).
  - Trained: 84,992 samples, 1 solve (putnam_1967_b2).
- **Candidates for criterion 3:** 22 in all. These are the trained prover's solves where the untrained prover got 0, plus problems the untrained prover solved at ≤ 2 of 128. Opus solved all 22, at attempts 1-2; the list is in `report_numbers.txt`.
  - The clearest training effect is `mathd_numbertheory_296`: trained 28/32 vs untrained 0/64. The untrained model keeps calling `Nat.pow_le_pow_of_le_left`, which is absent from this Mathlib. Opus solved it at attempt 1.
  - `putnam_1977_a5` was not given to Opus (untrained 1/288, trained 0/256). Since the trained prover fails it, it cannot meet criterion 3.

## 3. Opus alone, 8 attempts with Lean feedback
**Setup.** `bpwake.opus_task` at high effort, stopping at the first success. Opus sees the same header, informal statement and formal statement as the prover.

**Order of runs** (cheapest filter first, as instructed):
1. every trained-only or near-miss prover solve;
2. a chosen set: the 22 miniF2F IMO problems no prover solved, plus 8 random short Putnam algebra/number-theory problems;
3. after approval, 20 more Putnam problems: all 11 from 2025-26 plus 9 random;
4. after approval, 20 random Putnam problems from the hardest positions (A5/A6/B5/B6).

| group | solved / given | Opus $ (ledger) |
|---|---|---|
| miniF2F test | 67 / 76 | 17.06 |
| miniF2F valid | 35 / 42 | 9.71 |
| miniF2F IMO | 27 / 30 | 19.25 |
| ProverBench | 22 / 28 | 12.81 |
| PutnamBench before 2025 | 35 / 35 (+3 undetermined) | 32.52 |
| PutnamBench 2025-2026 (published after Opus's training data) | 10 / 10 (+1 undetermined: 2026 D3) | 14.43 |
| FormalMATH-Lite | 4 / 4 | 0.74 |
| **total** | **200 / 225** (attempt 1: 150, 2: 43, 3: 5, 5: 2), + 4 undetermined | 106.53 |

**The 25 failures.** The coach answered FALSE for all 25 and gave the reason; examples:
- `imo_1982_p1`: truncated ℕ subtraction.
- `imo_1967_p3`: `∏ …, c (m+i) - c k` parses as `(∏ …) - c k`.
- `amc12a_2020_p10`, `aime_1988_p3`: `Real.log 0 = 0`.
- `mathd_numbertheory_618`: missing `0 < n`.

These are the coach's judgments with explicit counterexamples or parse explanations. They were not proved false in Lean.

**Strict audit.** All 195 eligible Opus proofs pass. The audit checks:
- the header prefix;
- that the statement is unchanged;
- `#print axioms` ⊆ {propext, Classical.choice, Quot.sound};
- no banned tokens.

The 5 other proofs are of axiom-header problems. The audit includes all 10 Putnam 2025-26 proofs. Examples: 2025 A6 by a product identity and 2-adic induction; 2026 C2 by a nested approximation argument.

### The 4 undetermined Putnam problems (2026 D3, 1979 B5, 1995 A6, 2011 A6)
- **First run (void):** these problems produced zero completed Opus calls in 1.3-2.5 h (25 hung calls, 2 timeouts; cause in section 5). I stopped it.
- **Re-run, approved by the orchestrator** (`hunt_B_a8r.py`; `opus_a8r.jsonl`, `opus_a8r2.jsonl`): no MCP servers, one 1,800 s call per attempt, at most $25 of true spend.
  - **Attempt 1, all four:** Opus wrote 128,000 tokens of thinking in about 18 minutes, then stopped at the output limit (`max_tokens`). The CLI's continuation request was then cut off at 1,800 s. There was no answer.
  - **Second attempts:** a race in my spend guard let three start at once. I stopped them after about 2 minutes to keep within the cap.
  - **2026 D3, one more attempt in a fresh conversation:** the same outcome: a 128,000-token response cut off at `max_tokens` after 17.6 minutes, then the continuation was killed at 1,800 s, so no answer.
- **Reading:** at high effort, Opus does not finish thinking on these four within its output limit. Establishing an A8 failure at this rate would take about 8 × $4.4 ≈ $35 per problem, so all four stay undetermined at A8. These are the only true problems in Track B that Opus did not answer.

## 4. Practice protocol and controls
- **Pre-registered before any protocol call** (`PREREG_PRACTICE.md`):
  - (a) Opus alone fails, with extra attempts up to the protocol's token count;
  - (b) Opus self-coach control: the same loop, with Opus's own attempts replacing the prover's;
  - (c) the untrained prover in the same loop, with the same sample counts;
  - (d) strict audit.
- **Code is ready and was mock-tested:**
  - `hunt_B_practice.py`, including `selfsample` for control (b);
  - `run_protocol.sh`, `run_control_U.sh`, `run_control_S.sh`;
  - `hunt_B_train.sh` (per-problem adapters on the trained prover);
  - `hunt_B_eval.py` (Opus with the plan, fresh k/N, assembly audit).
- **Not run:** no TRUE A8 failure exists. The coach's round-1 calls on the 25 A8 failures served only as the FALSE check.

## 5. Infrastructure fault and true spend
**The fault.**
- `bpwake.opus` ran `claude -p --tools ""`, which still exposed the user's MCP servers.
- On hard problems Opus sometimes asked for `mcp__playwright__browser_navigate` (live.lean-lang.org). The call was denied; no MCP call was executed in any /tmp session of the last 6 days, so no result is contaminated.
- The CLI then sent a follow-up request and was killed at the 900 s timeout. There was no answer and no ledger line, but the tokens were billed.
- Earlier A8 records are valid. No recorded attempt lacks usage, and 30 other sessions where Opus was denied a tool went on to answer.

**Fixes.**
- Track B's calls add `--strict-mcp-config` (`hunt_B_common.py`).
- The orchestrator added the flag to `bpwake.opus` at 04:40. That edit had moved the `--effort` term into a comment, so every new call would have run at the CLI's default effort. I fixed it at 04:42, before any new Opus process started.

**True spend** (`runs/bp/hunt/unledgered.json`, since 30 Dec 23:30):
- **Validation:** all 768 hunt ledger lines (real calls; correction lines excluded) match a Claude Code transcript with identical token counts, and the matched costs agree to the cent.
- **Only Track B has unledgered spend.**
  - hunt_B_a8: ledger $112.73 + unledgered $37.65 + at most $34.78 killed mid-flight = **$150.38-185.16**.
  - hunt_B_a8r: no ledger lines at all (every call timed out) + unledgered $12.85 + killed mid-flight ≤ $9.07 = **$12.85-21.92** (cap $25). I added two correction lines in the same format as the orchestrator's (`hunt_B_a8r_unledgered_correction` $12.85, `hunt_B_a8r_killed_upper_bound` $9.07), so the ledger's cap check sees this spend.
  - Every hunt_A* and hunt_C* tag: $0 unledgered.
  - The orchestrator's two correction lines in the ledger ($37.65 + $35.74, at 04:54) are listed separately in the JSON and must not be added again.
- **Track B in all:** hunt_B_a8 + hunt_B_a8r + plan $2.00 + debug $0.08 = **$165.31-209.16 true spend**. With the four correction lines the ledger shows $210.12, which is conservative because it uses the 04:54 upper bound of $35.74. My 2 haiku test calls ($0.04) are outside the hunt tags.

## 6. What is and is not shown
**Shown, on standard benchmarks:**
- With 8 attempts and Lean feedback, Opus at high effort proves every TRUE problem it answered: 200 of 200, across miniF2F, ProverBench, PutnamBench (incl. 10 problems from 2025-26) and FormalMATH-Lite. Every proof passes the strict audit.
- Every failure was judged a false formalization.
- The 7B prover, untrained or after global practice, solves a subset of what Opus solves: 3 solves in about 170k samples on the 330 hard Putnam/IMO problems.
- Global practice switches on a few problems the untrained prover never solves (e.g. 28/32 vs 0/64). Each of these is easy for Opus.

**Not shown:**
- Whether the practice protocol can extend Opus on outside problems: no outside problem beyond Opus was found to test it on.
- Whether Opus can solve the 4 undetermined Putnam problems. At high effort it ran out of output tokens before answering on 1-2 attempts each, far short of the 8-attempt bar. Testing them further would cost about $35 per problem at this rate.

**For comparison:** the only confirmed example so far (ALL_RESULTS #36, Track A) is a step inside the project's own development. There, practice taught a search idiom that the untrained prover never finds. The outside benchmarks gave no item that Opus could not already do.
