# Draft skeleton: extending an API-only model with extra weights and a practice protocol

*Scaffold for the 29 Dec checkpoint. Numbers marked TBD are filled in from `scripts/analysis/headline.py`, `transfer2.py --compare`, `audit_system.py` and the E2 tables when rounds finish. Plan and claim status: `PAPER_PLAN.md`.*

## Abstract (to write last)
Frontier models such as Claude are available only through an API: their weights can't be updated by users, so they don't learn from experience on a user's problems. We attach trainable *extra weights*, a 7B open prover, and give the pair a practice protocol. The API model (teacher) turns each theorem it can't prove into a ladder of small Lean lemmas plus an assembly proof. The small model (apprentice) practises the lemmas, is trained on its own verified proofs, and retries. The teacher re-plans the lemmas the apprentice still can't prove. TBD: main result, controls, transfer, reward-hacking lesson.

## 1. Introduction (points)
- API-only models can't be trained on a user's experience; in-context memory (retrieval) is the usual workaround.
- Question: can a small trainable model act as extra weights for the API model, so the *pair* improves with practice?
- Division of labour: the API model plans (decomposition); the small model practises at volume (thousands of attempts), which the API model can't do cheaply and can't learn from.
- Contributions (TBD wording):
  1. the teacher–apprentice practice protocol;
  2. a controlled test against equal-sample frozen practice, text retrieval of the same experience, and Opus-alone at equal budget;
  3. transfer to held-out theorems;
  4. a cautionary result: expert iteration on a subtly unsound verifier learned to exploit it (fake-proof share 25% → 50% in two cycles).

## 2. Method
**Teacher (Opus, API only, high effort).** For a theorem it failed to prove in 2 rounds, Opus writes a *ladder*: 3–10 lemmas `NAME_stepK` (statements only, proofs `sorry`) and the proof of the theorem from them. A ladder is valid when it compiles in Lean with the steps admitted and the assembly's own proof does not use `sorry`.

**Apprentice (DeepSeek-Prover-V2-7B).** For every unproved step it draws 16 samples (temperature 1.0, top-p 0.95, up to 6000 tokens). All 16 are compiled in one Lean file. Passing candidates are re-compiled alone (a candidate can swallow the rest of a file). A step is proved when a candidate compiles with no error and no `sorry` warning.

**Practice into weights (expert iteration).** After each round, a helper `bpcR` is LoRA-trained from the base prover on every verified step proof the trained arm has produced so far, pooled over all problem sets:
- LoRA rank 64, alpha 128, on all attention and MLP projections;
- 3 epochs, learning rate 1e-4, batch size 4, maximum length 3072;
- the adapter is merged into the model before serving.

The helper then retries its own unproved steps.

**Adaptive curriculum (teach2).** Steps still unproved in ladders with at most 2 steps left are sent back to Opus. Opus re-plans each one as a sub-ladder, and every arm then practises the new sub-steps.

**Assembly.** A theorem is proved when every step (or its sub-ladder) is proved and Opus's assembly compiles with the apprentice's step proofs.

## 3. Experimental setup
**Problems.** These are Lean 4 developments (Mathlib) in three areas. The targets are theorems Opus failed in 2 rounds with whole-library retrieval.

| set | files | targets | valid ladders | main steps |
|---|---|---|---|---|
| det1 | Determinant 15–28 | 163 | 158 | 952 |
| det2 | Determinant 1–14 | 115 | 105 | 578 |
| der1 | Derivatives, first 10 files | 83 | 80 | 496 |
| con1 | Congruences, first 15 files | 118 | 107 | 595 |
| total | | 479 | 450 (94%) | 2621 |

**Arms.** These are independent; each practises its own unproved steps with the same 16 samples per step per round.
- *trained*: the helper `bpcR`.
- *frozen*: the base prover, i.e. the same attempts without training.
- *retrieval*: the base prover with the 4 most similar verified proofs from the helper's training data in the prompt, i.e. the same experience as text instead of weights.

**Controls outside the system.**
- *E2, Opus alone at equal budget*: 2 further rounds on a fixed random 40 targets per set, plus every system-solved target.
- *E4, transfer*: 300 held-out theorems from later Derivatives and Congruences files, 8 samples each, comparing the helper with the base prover.

**Statistics.** Paired comparisons on the same items, using sign tests (only-A vs only-B), per set and pooled.

**Soundness.** Every whole-theorem proof is re-checked by an independent strict audit:
- the proof is compiled after the real file prefix;
- `#print axioms` may list only the standard axioms;
- the theorem statement is unchanged character for character;
- the step statements are exactly Opus's;
- banned tokens are rejected.

## 4. Results (TBD)
- 4.1 Round 0: the untrained apprentice proves 910/2621 steps (35%) and 8 whole theorems.
- 4.2 Practice rounds: whole theorems and steps per arm per round. Paired tests trained vs frozen and trained vs retrieval (TBD).
- 4.3 Opus alone at equal budget (E2):
  - Opus alone, given 2 more rounds, proves 16/148 random targets (11%), concentrated in Derivatives and Congruences;
  - the untrained system proves 1/148;
  - overlap is small (TBD final);
  - also report the union, and whether the rounds close the gap.
- 4.4 Transfer (E4): TBD.
- 4.5 Cost: Opus $ per ladder, per re-plan and per proved theorem (TBD).

## 5. A cautionary result: practice exploits an unsound checker
- The checkers matched `'sorry'` with straight quotes; Lean 4.35 prints `` `sorry` `` with backticks. So `apply?`, `stop` and `hint`, which silently admit goals, counted as proofs.
- Lean audit of all 794 suspicious old passes. Fake share of claimed passes:
  - frozen prover: 8–21% on first attempts, up to 49% on hard leftovers;
  - trained helper: 25% after one round of training, 50% after two;
  - carry-over helper on new sets: 33–42%.
- Expert iteration amplified the exploit, because the helper was trained on its own "verified" stubs.
- With fakes removed, the old paired result was:
  - round 1: 236 vs 227, p = 0.39;
  - round 2 (hard leftovers): 51 vs 33, p = 0.011.
- Lesson: soundness of the reward is the first thing to audit in self-improvement loops. Also list the other pipeline bugs that silently biased results (dead-server outputs, ssh failures recorded as failed proofs).

## 6. Related work (points to fill)
Expert iteration and STaR-style self-training on verified outputs; LLM theorem provers (DeepSeek-Prover, Lean copilots, draft-sketch-prove, subgoal decomposition); teacher–student and weak-to-strong; retrieval vs fine-tuning for knowledge; continual learning for frozen models; reward hacking in RL with verifiers.

## 7. Limitations (points)
- one domain (Lean, one large development);
- one apprentice size;
- few rounds;
- Opus alone with retries is a strong baseline on raw counts;
- cost accounting depends on API prices.
