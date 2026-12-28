# Dream W (2026-12-25)

## 1. Diagnosis

Parametric memory has two clean wins. One is declarative knowledge: verify-then-consolidate gives 96–100% on reversal and two-hop, composes with new documents, and Opus read-back scores 60/60. The other is a usage index (R@10 0.56 vs BM25 0.405). The overflow claim is being tested in proof compression instead, where every memory effect is small: the skills post-pass closes 16% of the gap, retrieval memory is flat, H3/H8 are flat. The testbed and the memory's role don't fit. Hidden assumptions:

1. **Compression is limited by memory.** The evidence says it is limited by restructuring and by checks. Cross-chunk headroom is ≤30%, no arm introduced a new development lemma, and c0 beats full view. The library mostly holds checker know-how for a 4-check budget. The 116k-character library fits in context; the "overflow" comes only from the 8k cap, which reviewers will call manufactured.
2. **The memory must act.** In proofs, the weights were judged by what a 7B model that proves ~5% of the codebase can generate. In facts, the weights only stored the knowledge and Opus composed it.
3. **Weights should beat text at item lookup.** Text wins whenever lookups are keyed by words: BM25, grep, Opus's guesses at names. Weights won only on relations that no single passage contains: usage statistics, verified closure, transformations.
4. **Opus will ask.** Given both tools, it asked the memory once per file and grep 9–14 times. When Opus has to request it, the memory goes mostly unused.
5. **Overflow starts only when the window is full.** No one has measured whether Opus reasons worse over a long corpus that still fits.

Single seeds with ±15% per-file noise hide 1–2% effects.

## 2. Seven leap hypotheses

**L1. Machine-named mathematics: when names mean nothing, weights are the only index.**
- *Claim:* Rename every grh-internal lemma and def to a consistent random identifier (Mathlib untouched). Opus with grep then mostly fails to restore deleted proofs, and a usage memory retrained on the renamed corpus restores that ability.
- *Leap:* AI-generated developments at the 17M-line scale need not have meaningful names. Text retrieval and Opus's name guessing fail by construction. H11's index would become a reasoning outcome, which H5 never achieved.
- *Experiment:* Rename and rebuild grh on the 160-core box, and retrain the Exp E pipeline. Delete every proof in held-out Bessel files 9–12, keeping statements; used-lemma labels exist for 39 goals. Arms: {original, renamed} × {grep, mem, both}, 10 checks per file. Metric: proofs Lean accepts.
- *Failure:* Opus re-proves from Mathlib without codebase lemmas, as in the "0 new lemmas" finding, so retrieval doesn't matter.
- *Cost:* ~1 day; ~3 GPU-h plus serving; ~24 Opus sessions.

**L2. Complementary learning systems: text for items, weights for structure.**
- *Claim:* Past the context window, Opus with slept memory beats Opus with retrieval on answers spread over many passages: closure, reversal, and aggregates such as "how many of X's mentees' mentees are botanists". Retrieval keeps winning on single-passage lookups.
- *Leap:* It replaces "memory helps on overflow", which RAG defeats for item lookups, with a falsifiable law. The archive is the hippocampus, the weights are the neocortex, and sleep is offline computation over the whole corpus.
- *Experiment:* Build prose facts worlds of ~50k, 500k and 2M tokens. Run wake in chunks. Opus-written consistency programs build closure and aggregate targets. Sleep a 7B model with the combo recipe. Ask 600 questions (item/closure/aggregate). Arms: BM25 passages, memory, or both, with an equal 150-call budget and no shell access to the corpus.
- *Failure:* Opus's iterative retrieval already handles 2–3 hops, and a 7B model may not hold ~50k facts plus their closures.
- *Cost:* ~1.5 days; ~15 h on 2×H100; ~12 Opus sessions.

**L3. Soft overflow: weights beat the whole corpus in context before the window fills.**
- *Claim:* At 200k–800k tokens, Opus with the memory beats Opus with the entire corpus in its prompt on closure and aggregate questions.
- *Leap:* The payoff comes whenever context is long, not only once it runs out. Precedent: verified sleep beat its teacher (reversal ~98% vs 14%), and slept ⊛ plus in-context ◇ beat both definitions in context (78.7 vs 34.7%).
- *Experiment:* Add an arm with the whole corpus in the prompt to L2's worlds at 200k, 500k and 800k tokens.
- *Failure:* Opus is strong at long context, and storage errors of 1–3% cap the memory arm.
- *Cost:* ~6 long-context Opus sessions on top of L2.

**L4. Entity-keyed construction: compositional sleep in seconds.**
- *Claim:* Gradient-free writes keyed on the *entity representation* at layers 13–17, spread over layers 15–23 (where combo diagnostics place gradient storage), compose with new documents: ≥50% mixed CoT, vs 0% for E5 and 93% for gradients.
- *Leap:* E5 may have failed because it keyed on layer-23 question states, not because it used construction. Opus could then write memory as cheaply as a file, with read-after-write inside one session. That is optimizer-free, model-authored consolidation: the original thesis.
- *Experiment:* E5 protocol on the 2× world with the key site required. Control: closed-form writes reproducing g2's entity-position deltas, to test whether location suffices. Demo: Opus writes 50 new facts and queries them in the same session.
- *Failure:* The teacher never enriches the subject token, so without gradients there is nothing to write there. MEMIT-style edits are known to fail multi-hop.
- *Cost:* ~8 h of an Opus agent; ~4 GPU-h.

**L5. A memory of the checker.**
- *Claim:* A model slept on every Lean outcome so far (dream candidates, plus Opus's checks with their errors) predicts pass/fail well enough that 2 real checks plus unlimited predictions match 4 real checks.
- *Leap:* What the library records is "patterns that PASSED/FAILED" under scarce checks (H12). That knowledge describes how the checker behaves and grows without bound. Its value scales with verification cost; at RH scale, builds take hours.
- *Experiment:* Train a 7B LoRA classifier and gate on held-out AUROC ≥ 0.8 before spending any Opus sessions. Then run Frames 12–22 with the capped library at budget 2, budget 2 plus the critic, and budget 4.
- *Failure:* Multi-declaration edits pass or fail for distant reasons, and dream candidates don't resemble Opus's edits.
- *Cost:* ~1 day; ~3 GPU-h; ~33 Opus sessions (0 if the gate fails).

**L6. Codebase-scale dreaming compiles the library into weights.**
- *Claim:* Expert iteration with the skills prover over all ~14M characters of grh (Lean-filtered shortenings, file-level helper inlining, 2–3 combo cycles) raises the share of the Frames 12–22 gap it closes from 15.8% to ≥40%.
- *Leap:* 296 edits is a tiny dataset, so the skills memory may be short of data, not capacity. The library applied across 100× more code than any context holds is knowledge text can't store. Sleep would then exceed wake, as it did for facts.
- *Experiment:* Hold out Frames and Bessel 9–12. Generate ~60k proofs × k=4 with vLLM and verify them with Lean on the 160-core box. Evaluate with the H13-lite protocol.
- *Failure:* 84% of the gap is restructuring across declarations, and self-training may only reinforce local golf.
- *Cost:* ~1.5 days; ~30 GPU-h; ~10 h of 160-core Lean; 0 Opus sessions.

**L7. Weights notice, Opus acts: a pushed recognizer.**
- *Claim:* A model slept on Opus's file-level diffs predicts *where and which* transformation applies (inline helper X, merge these `have`s, factor this sub-argument). Pushing those hints into Opus's prompt recovers more of the gap between capped and uncapped text memory than the post-pass does, including the cross-declaration part.
- *Leap:* It separates recognition, which weights can do, from execution, which only Opus can do. That sidesteps the weak-memory-model bottleneck behind H3/H8/DREAM. It also tests push against pull: the memory interrupts the reasoner.
- *Experiment:* Mine ~5k diff hunks from all runs, holding out Frames 12–22. Train a span tagger on a 7B model. Arms: capped, with or without hints, with or without the post-pass, plus a pulled-hints arm.
- *Failure:* The hints are too generic, or the checks are what limit Opus, not ideas.
- *Cost:* ~1 day; ~3 GPU-h; ~44 Opus sessions.

## 3. Ranking

1. **L2**: Directly answers the PI where sleep is proven; likely positive on closure and aggregates, and a loss on items is informative.
2. **L1**: The cheapest strong test. It reuses Exp E and the harness, and text retrieval fails by construction.
3. **L3**: Near-free add-on to L2 with the biggest payoff; lower odds against Opus's long context.
4. **L6**: No Opus cost, existing pipeline; probably improves H13 but local rewrites cap it.
5. **L7**: The right interface, aimed at the 84% residual. Moderate odds and cost.
6. **L5**: A cheap gate kills it early; check scarcity is partly artificial with 16 remote Lean slots.
7. **L4**: The most important for "Opus authors weights", but the lowest odds and the weakest link to overflow.

Run every arm with ≥2 seeds.
