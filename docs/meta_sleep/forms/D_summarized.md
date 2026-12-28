# Form D: summarized notes

Numbers are single-seed unless noted; per-file noise is about ±15%.

## 1. What we have learned

**a. On the RH files, compression has been removal, not abstraction.** High confidence for the files tested; medium beyond them. The gains came from inlining single-use helpers, automation, local golf, renames and notation. Step 0 re-created 0/10 deleted helpers. Exp B introduced 0 new lemmas in any arm and dropped ~60. A good retrieval memory (R@10 0.56 vs BM25 0.405) did not change compression (0.656/0.641 vs grep 0.637). No sleep we tested produced reusable abstractions.

**b. The one large effect was a text memory, and it worked as a policy, not as knowledge.** Medium confidence.
- With `library.md` the size ratio was 0.666, against 0.773 without it (21/22 files). A replication recovered ~60% of the effect.
- With notes, Opus's first draft is a full rewrite: 29% cut at the first check, against 15.5%. Final ≈ 0.08 + 0.86 × first-draft cut (r = 0.92, 60 sessions).
- The gap is the helper layer. Non-fixed helpers lost 63.8k characters while fixed proofs gained 8.7k. About 15% of the gap is cosmetic `local notation`.
- The memory arm fails *more* checks, and the gain saturates after ~7 files (~30k characters).
- In practice one workflow line carries most of the effect: rewrite fully first, inline every non-fixed single-use helper, then spend checks on errors.
- Caveats: budgets were repeatedly unmatched, some reruns saw the final library, and self-reported sizes include comments.

**c. Weight memory has not improved Opus's end result.** Medium-high confidence. A 7B prover slept on Opus's edits shortened 24/48 unseen proofs, and three rounds compounded to 0.953. But as a post-pass it recovers only ~16% of the text gap (2.4% on no-memory output, 0.7% on library output), and it never deletes a lemma. Generative sleep on finished proofs changed style, not capability (3/53 at both 7B and 32B).

**d. Sleep inherits the awake model's limits.** Medium-high confidence; several independent wins point the same way. Every real-LLM win removed an obstacle or re-routed competence the model already had awake:
- MATH-500 went from 22.4% to 57.6% when a loop direction was removed.
- ⊛ reached 99.3% on unseen phrasing by re-reading a rule the model could already apply in context.

For RH: a sleeping reasoner will consolidate what it can already do in context, not invent a proof idea it cannot find awake.

**e. We know a working way to write weights.** Medium confidence. The loop is: read activations contrastively, form a hypothesis, make a closed-form low-rank edit, then re-read the edited model. It went 4/4 in E0c. Corrected claim: execution or feedback is necessary, not activations per se. What gets consolidated, and how it is keyed, matters more than the machinery. A weight memory answers only from contexts that resemble its keys: template keys reached 10.7% on unseen phrasings, while entity/role keys reached .93 on composition.

**f. The founding hypothesis itself was never tested.** High confidence. The overflow regime never occurred: Opus read the entire 116k library in 22/22 sessions. Nothing we ran was forced to forget and consolidate. The E2 consolidation ratio (tokens needed after sleep vs before) was never measured.

**Net.** Our evidence supports a narrower founding idea: much of the excess length was removable by a one-sentence *policy* (be bold, inline, delete). Whether the remaining ~300k lines hide abstractions that a sleeping reasoner could find is still open (?).

## 2. What we missed

- **We used the wrong benchmark for the thesis.** In per-file removal, the memory's whole value is a one-line policy, so a knowledge memory can never beat context. We never ran a task where the volume of knowledge overflows context. The 1.83M-character `New.Spanning` task was built and then dropped.
- **Per-file scoring may penalize abstraction (?).** A shared lemma costs characters where it is defined and pays off only across files, which alone could explain "0 new lemmas". We never scored globally.
- **Shorter is not the same as more understandable.** The score ignores comments and rewards notation golf. We never measured readability, dependency structure or lemma reuse.
- **We dropped the method that worked.**
  - The prover's activations were never read.
  - We slept a prover that cannot use `library.md` in context, which principle A2 predicts fails.
  - Every later memory was queried in text. Read-back through weights was never tested.
- **Never tried:** H10 (full-view inlining, then per-file compression); training memory on the compression relation (proof chunk → replacing lemma or tactic); the steering-vector fold; the DSL leg; adding a capability to a non-broken LM; the co-usage graph; online sleep.
- **Assumptions we never examined:**
  - Which edition we compressed, relative to the 17M-line original (?).
  - Whether Sernau's reduction removed the same kind of redundancy we removed (?).
  - Why the machine proof was long in the first place. We took "no sleep" as given.
- **Rigor debt:** single seeds; ≥7 reversed readings; blank pre-registrations; unmatched budgets (trial copies, 128k cap, counter bugs); partly false libraries ("delete docstrings").

## 3. How I would attack the original problem now

**Strategy: split the two layers.**
- *Removal* is a solved policy. Give it to every arm in text and stop studying it.
- *Abstraction* is where a sleeping reasoner could matter. Its natural memory is a verified Lean lemma library (a DSL) built during sleep; verified content beat raw output 6% → 100%.
- Weights should carry only keying and policy, written with the activation-guided method.

**Experiment 1: the removal ceiling, at whole-codebase scale and done rigorously.**
- Task: `New.Spanning` (91 files, 1.83M characters), run on remote Lean (16 slots).
- Arms:
  1. no memory;
  2. the one-line policy only;
  3. the full `library.md`;
  4. H10: inline across the full view first, then compress per file.
- Controls: match wall-clock time and checks, count variants per check, run 2 seeds, write predictions down in advance, measure without comments.
- Also run arm 2 on a slice of the original machine certificate and compare it with Sernau's edition of the same slice.
- *What it shows:* whether one sentence of policy reproduces most of the text-memory effect (I predict ≥80% (?)), how much of Sernau's distillation is plain removal, and whether real overflow appears at this scale. It sets the removal-only baseline later experiments must beat.

**Experiment 2: can a reasoner discover cross-file abstractions? Wake and sleep in text and Lean.**
- Score globally: total characters, counting each lemma once, plus a reuse metric.
- Train Exp E's contrastive-usage pipeline on (proof chunk → replacing lemma or tactic) pairs, and use it to cluster near-duplicate chunks across files.
- Wake: Opus works through the files one at a time under a capped context.
- Sleep: after each batch, Opus turns recurring clusters into verified lemmas and definitions in a shared library that later files are compressed against.
- Measure the E2 consolidation ratio: tokens needed to re-prove a held-out file before vs after sleep. Then remove the library and check that the trace grows back.
- *What it shows:* whether the post-removal proof has structure that abstraction can exploit.
  - If new lemmas with ≥3 uses appear and global size falls below the Experiment 1 baseline, the DSL thesis holds for RH.
  - If new lemmas still don't pay under global scoring, the founding idea is mostly wrong for this proof, and removal is the whole story.

**Experiment 3: make the sleeping reasoner an open model, using the method that worked.**
- Opus's weights can't be edited, so the sleeper must be an open backbone.
- First check principle A2: does the backbone *use* the policy and library when they are in context? The Goedel backbone is one candidate (?). If no backbone can, stop here.
- Then:
  1. find the "bold full rewrite" direction by contrasting activations, as with the loop direction, and fold it into the weights (the steering-vector fold);
  2. key the library's lemmas on role, not glyph, with low-rank writes in the late full-attention layers;
  3. re-read the edited model after every write;
  4. test read-back through the weights alone, with no text library in context, on held-out files.
- *What it shows:* whether weights carry what text carried once the library no longer fits in context. Success: the model without `library.md` matches its with-library performance on held-out files.

**End state.** Iterate the wake–sleep loop over the whole development:
- Each wake re-proves the files against the current library.
- Each sleep adds verified lemmas to the library and folds policy and keys into the weights.
- After each cycle, re-prove from scratch and track three numbers: global size, the consolidation ratio, and a readability proxy (length of the top-level skeleton, lemma reuse, dependency depth (?)).

Target: a proof smaller than the compact edition (113k lines (?)) whose top-level argument reads as a short chain of named lemmas, shorter because the reasoner remembers, not just because it deletes more.
