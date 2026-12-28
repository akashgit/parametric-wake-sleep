# Consolidated research memory: Parametric wake–sleep, Dec 18–25 (product of the meta-sleep phase)

Sources replayed: the full research log (R1, R2), the raw day-1 agent transcripts and code (R0), every Opus agent's own reports
(R3), and Opus's actual compression behaviour from 60+ session transcripts (R4), plus verification checks made during the sleep.
Numbers are single-seed unless stated.

## A. What we know (evidence that survived controls)
1. **Opus can write weights directly, with no gradients, when it observes activations in a loop and targets a low-rank locus.**
   - E0c v3: a tiny transformer learns subtraction from zero examples, exhaustively correct, 4/4 runs.
   - Step 4: Qwen3.5-0.8B on MATH-500 goes 22.4% → 57.6% (thinking mode) by removing a loop direction.
   - Consolidation ⊛: an in-context rule is slept into weights, with 99.3% on an unseen phrasing.
   - The winning loop: contrastive activation read → mechanistic hypothesis → closed-form edit → re-read the *edited* model.
2. **Every real-LLM win removed an obstacle or re-routed competence the model already had awake.** In Step 4, finished answers were 97.6% correct; the model just looped. In ⊛, the edit re-reads a rule the model can already apply in context. Nothing installed a capability the awake model lacked even with the context present. **Sleep inherits the awake model's limits.**
3. **What is consolidated (formulation, keying) matters more than the machinery.** Every large jump came from changing the target:
   - verified content vs raw teacher output: reversal 6% → 100%;
   - context read-out vs template: unseen phrasing 10.7% → 99.3%;
   - contrastive usage vs name generation: retrieval R@10 0.235 → 0.56, beating BM25 0.405 on a hidden test;
   - Opus's edits vs finished proofs: proofs shortened 1/48 → 24/48.

   The frozen `final_combined` recipe (facts-derived) never showed its clean-up mattering (grad ≈ comb everywhere). The one big parametric win (Exp E) came when the agent ignored it and reformulated.
4. **Where a write is keyed decides what can reach it.** Template keys → 10.7% unseen; question-state keys → 0% composition (E5); entity/role keys → composition .93. A weight memory only answers from contexts that resemble its keys.
5. **Qwen anatomy (5 agents agree):** context is read late, at the answer position, by full-attention layers 11/15/19/23. Facts are copied at L19. The loop/repeat signal lives at L15/19.
6. **Proof compression in the RH codebase is removal, not retrieval or abstraction.** It means inlining single-use helpers, automation, local golf, renames and notation.
   - Step 0 re-created 0/10 deleted helpers. Exp B introduced 0 new development lemmas in any arm and dropped ~60.
   - Retrieval memory, even a good one (H11: 0.56 vs 0.405), did not change compression (H5: 0.656/0.641 vs grep 0.637).
7. **Text memory (`library.md`) gives the only large end-to-end effect:** Frames 0.666 vs 0.773 without memory (21/22 files; frames2 replication ~60% of the effect).
   - **Its mechanism is a POLICY SHIFT IN AMBITION:** with notes, the first draft is a full rewrite (29% vs 15.5% cut at check 1). Final ≈ 0.08 + 0.86 × first-draft cut (r = 0.92, 60 sessions). The no-memory arm matches text whenever it happens to be bold.
   - **The gap is the helper layer:** non-fixed helpers −63.8k, fixed proofs +8.7k. That is 118–119% of the gap.
   - Automation counts are identical across arms. Lemma recall adds ~1.5 names per file. The memory arm fails MORE checks (0.40 vs 0.35; frames2 0.50 vs 0.23), which falsifies H12's stated mechanism ("notes about failures save trials").
   - The gain saturates after ~7 files (~30k chars of library).
   - **~15% of the gap is cosmetic `local notation`** (99 vs 42 definitions); notation-expanded ratios are 0.699 vs 0.789.
   - The libraries are idiosyncratic and partly false: both say "deleting docstrings is the biggest win", but the score ignores comments.
8. **A 7B prover slept on Opus's edits transmits local rewrite skill:** 24/48 unseen proofs shortened; 3 rounds compound to 0.953.
   - On Opus's no-memory output it saves 2.4%; on full-library output, 0.7%. That recovers ~16% of the text gap.
   - It works on helpers that the text arm deletes outright: same characters, different operation. It never deletes a lemma.
   - Generative sleep on *finished proofs* changes style (proof length 14.7× → 1.0×), not capability (3/53 at 7B and 32B).
9. **Gradient sequential sleeps overwrite earlier ones; gated modular construction keeps them but leaks into general ability at depth 2** (GSM8K 58 → 28%).

## B. Corrections the sleep produced (beliefs that were wrong or confounded)
- **"Activations are necessary"** (E0c weights-only 1/4) is confounded. The activation arm also had unlimited accuracy checks (~150 debug runs). All failing weights-only runs named the same missing quantity (layer-1 keys), which the rules forbade simulating. The supported claim is "execution or feedback is necessary".
- **H12 mechanism** ("notes about what failed save trials") is false. Text fails more checks; the effect runs through risk tolerance. Bessel at budget 4 showed ≈ no effect.
- **"Compression memory = ~200 transformation patterns"** is mostly false. One workflow line (full rewrite first, inline every non-fixed single-use helper, then spend checks on errors) carries most of the effect.
- **The overflow regime has never occurred.** Opus read the entire 116k library in 22/22 sessions. H13 simulates overflow by truncation at 8k, and that cap probably keeps the policy line.
- **Budget symmetry was broken repeatedly:**
  - 4 counter bugs;
  - Step 0's "≤30% headroom" and "per-file beats whole-view" were not compute-matched;
  - frames2 checks took 10–24 min and used "trial copies" testing 3–7 variants per check;
  - infrastructure failures and the 128k output cap ate checks.
- **Reruns that saw the final library** (frames1text Depth, FiniteShells) include the largest text gain.
- **H13-lite's "acts where the library would have"** is equally predicted by "looser code gives any golfer more slack". There was no slack-matched control.
- **Agents' self-reported sizes include comments.** Every "before" number in the libraries is inflated.

## C. Cross-cutting principles
1. **Opus's comparative advantage is diagnosis and structural design; optimizers fit numbers.** Seen in the E0a surrogate, cons_v6 as closed-form CD, the combo ("construction's best role is surgical clean-up"), and Exp E.
2. **"The bottleneck was X, not Y" happened 6+ times**, each after a negative: automation not abstraction; capability not consolidation; formulation not weights; restructuring not retrieval; data not recipe; policy not knowledge.
3. **Calibration tracks observation.** Sighted predictions are exact (60→60, 58–61→61.2); blind ones miss by 30–100 points. Agents' caveats were predictive and are the cheapest leads: "no better than text on never-used lemmas" foretold H5.
4. **Edits are coordinate-dependent. The winners re-read the edited model** (learned 3× early; later it appeared only as a bug).
5. **Weak helpers find slack only where the strong agent left it** (skills prover: 1,846 on originals vs 53 on Opus output).
6. **Judge memory by usability, not recall:** chaining, composition with new context, unseen phrasings, full-length side effects. Direct recall and short checks misled repeatedly.
7. **Scarcity forces design.** The 25-pass budget made Opus plan contrastive reads. But scarcity plus memory was not sufficient on Bessel.

## D. Where the project is stuck (diagnosis)
- **No weight memory has improved Opus's end result.** Retrieval-index weights are flat (H5). The skills prover as a post-pass recovers ~16% of a gap that is itself mostly a one-line policy.
- **The current benchmark can't show what the thesis needs.** Compression here is removal and policy, which fits in one sentence, so there is no knowledge whose volume overflows context. A memory whose value is a policy will never need weights.
- **The later phase dropped the method that worked:** activation-guided, Opus-designed writes on low-rank loci, with re-reads.
  - The prover's activations were never read.
  - A prover that can't use `library.md` in context was slept anyway, which principle A2 predicts fails.
  - Every later memory was queried in text.
- **Read-back through weights (E4 as defined)** has never been tested on a non-text channel. Read-back used text `mem ask`.
- **Rigor debt:** single seeds; ±15% per-file noise (c0 per-file SD 0.077); ≥7 reversed readings; predictions.md rows 1–6 still blank.

## E. Open threads with leverage (raised in the history, never run)
- **The 1.83M-char `New.Spanning` task** (91 files): built, then dropped for throughput before remote Lean (16 slots) existed. It is the only natural overflow regime.
- **H10/Exp D:** full-view inlining then per-file compression. The text arm's edge *is* helper inlining.
- **Train the memory on the compression relation itself** (contrastive pairs of proof chunk → replacing lemma or tactic). Exp E's pipeline was never applied to Frames, where text search structurally fails.
- **Exp E agent's untried items:** test-time consolidation of new files' statements (online sleep for an index); co-usage graph; Goedel backbone.
- **Steering-vector fold:** a vector used while awake, folded into weights in sleep ("wake–sleep in its simplest mathematical form").
- **E2 consolidation ratio:** tokens needed after sleep vs before; ablate the module and the trace should grow back.
- **The DSL leg of the thesis** ("if A builds its own DSL, that DSL *is* the calculus"). Never built.
- **"Add a capability to a non-broken LM":** every real-LM win so far is consolidation or fault removal.
- **Agent insights left unexplored:**
  - consol-1: sleep may only need to write *decision points* (p(`2`) 0.99 vs 0.11 at one token);
  - chain: key recall on role, not glyph;
  - fedit: keys exist, only values are missing;
  - crep: loop detection needs evidence integrated over time;
  - abstention as calibrated behaviour.

## F. Process lessons
- Pre-register predictions *before* any partial result (prediction 7 was written after round 1).
- Match budgets in wall-clock and checks, and count variants per check.
- Rerun every headline with ≥2 seeds before building on it.
- Check retention at full length.
- Give every arm the same harness know-how (128k cap, "Edit and check in separate turns", the score ignores comments). Otherwise the memory arm alone receives it.
