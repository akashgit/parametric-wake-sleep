# Three anonymized lists of leap hypotheses (lists X, Y, Z; order and labels are random)

The lists were written independently, in different styles and levels of detail. Judge the IDEAS, not the prose or the amount of detail.


---
## List X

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


---
## List Y

### L1. A crossover law on a theory nobody has seen
- **Claim:** On a private Lean theory whose size can be dialled, text in context wins small and weights + Opus win large, crossing where the library stops fitting. A usage-keyed weight memory beats agentic grep + dense RAG on multi-hop proofs.
- **Leap:** Turns the PI's ask into a measured scaling law with clean ground truth, free of the policy confound and pretraining leakage.
- **Experiment:** Auto-generate a fresh theory (renamed structures, lemmas proved by automation) at 200 / 2k / 20k lemmas (~0.1M / 1M / 10M chars), with 20 target theorems per size. Each needs 3–5 lemmas, and choosing the first requires knowing a later one exists. Arms, matched in Lean checks and wall-clock: (1) full library in context, where it fits; (2) grep + off-the-shelf dense RAG; (3) Qwen-32B slept with the Exp E contrastive objective (goal state → lemma used), exposed as a `suggest` tool; (4) RAG + `suggest`. Pre-register: at 20k, `suggest` beats RAG by ≥15 points of solve rate.
- **Why it might fail:** Agentic search can turn multi-hop into a sequence of single hops (after each rewrite the next lemma becomes findable). The model may learn the theory's generator rather than its content.
- **Cost:** ~1.5 days; ~20 GPU-h; ~200 short Opus sessions.

### L2. Recognition beats generation: decision memory read as scores
- **Claim:** A 7B slept on the outcomes of Opus's own attempts (did this inline or rewrite pass Lean?), read through log-probs or a probe at L15–19 rather than text, predicts which candidate edits will pass better than Opus does. It cuts failed checks enough to improve final ratios.
- **Leap:** The first weight memory to improve Opus's end result. A scorer needs no generation ability, so it sidesteps A2. Its content is one fact per helper, so it is the first memory here whose volume grows with the corpus instead of collapsing to a policy.
- **Experiment:** Mine the 60+ transcripts for (candidate edit, context, pass/fail). Offline: compare held-out-file AUC of a LoRA scorer, an Opus-designed probe, Opus's stated confidence and a size/use-count heuristic; stop if AUC < 0.72. Online: Frames at 4 checks; Opus proposes 8 variants per check, ranked by `score` vs by Opus itself; 2 seeds.
- **Why it might fail:** Labels are few and noisy, and the scorer may only rediscover that smaller edits are safer.
- **Cost:** offline 4 h, 3 GPU-h, no Opus; online ~90 sessions, 1 day.

### L3. Weights know what recurs: abstraction appears only at overflow scale
- **Claim:** On the 1.83M-char `New.Spanning` task (~0.5M tokens), scored by description length (a shared definition counts once), compression flips from removal to abstraction. Only an arm with a model slept on the whole corpus finds the cross-file abstractions, because what recurs across 91 files is a statistic no single grep returns.
- **Leap:** Explains A6 ("removal, not abstraction") as an artefact of small scale, and shows weights doing what search cannot in the one natural overflow regime.
- **Experiment:** Pre-check (2 h): count chunks identical up to renaming across files, via model embeddings vs grep; stop below ~30 clusters. Otherwise sleep Qwen-32B on same-shape chunk pairs plus chunk → lemma usage, exposed as `similar(chunk)` with counts. On 40 files (whole corpus greppable, 16 Lean slots), compare text library (30k cap) + grep against the same + `similar`. Metrics: shared lemmas with ≥3 cross-file uses; corpus description-length ratio.
- **Why it might fail:** Lean proofs are lexically repetitive, so grep finds duplicates anyway; or cross-file redundancy is scarce.
- **Cost:** ~1.5 days; 8 GPU-h; ~100 Opus sessions.

### L4. Opus-authored closed-form writes can be appended
- **Claim:** Keyed closed-form writes designed by Opus (entity/role keys at L19; values solved under a covariance constraint protecting earlier keys) store 10^4 items with retention, composition and no GSM8K leak. Sequential LoRA overwrites and gated modules leak (A9).
- **Leap:** Weights become an append-only memory like a text file, which any growing overflow memory requires.
- **Experiment:** Qwen-7B, 20 batches of 500 lemma-usage facts from `New.Spanning`. After each batch: batch-1 retention, 2-hop composition, unseen phrasings, GSM8K at full length. Arms: Opus-designed, MEMIT, sequential LoRA, gated; 2 seeds.
- **Why it might fail:** At 10^4 items interference is a fitting problem, where optimizers beat Opus (C1).
- **Cost:** 1 day; 15 GPU-h; ~10 Opus sessions.

### L5. An exchange rate between context tokens and rank
- **Claim:** A behaviour that k tokens of context induce in Qwen-32B folds into an edit of rank r(k), with r sublinear in k. Twenty folds stack; ablating one makes it regrow when its context returns (E2).
- **Leap:** Gives the overflow argument a currency: if r(k) is sublinear, weights win at large k by construction.
- **Experiment:** 20 behaviours, from 50-token rules to a 30k-char library, each first confirmed to help the awake model (A2). Opus reads the with-vs-without-context activation difference at answer positions (L11–23) and folds it in as a steering-vector edit. Sweep r to 90% gain retention; stack; ablate.
- **Why it might fail:** Long contexts may act as lookup, not as a direction, and so may not fold at low rank.
- **Cost:** 1 day; 10 GPU-h; ~8 Opus sessions.

### L6. Weights generalize: inventing the missing lemma
- **Claim:** A 32B slept on (use sites → helper statement), the inverse of inlining, proposes held-out helpers with ≥3 uses that Lean verifies and that pay for themselves in description length. Opus + grep recovered 0/10 (Step 0).
- **Leap:** Producing items never stored separates weights from a text store; a positive result opens the DSL leg.
- **Experiment:** Hold out and inline 30 multi-use helpers; sample 32 statements each; Opus proves them; score description-length gain. Baseline: Opus + grep + use sites, compute-matched.
- **Why it might fail:** Abstraction needs joint reasoning over all use sites, which Opus already does better.
- **Cost:** 0.5 day; 6 GPU-h; ~15 Opus sessions.

### L7. Compile, don't store: install a missing capability
- **Claim:** With zero examples, the E0c loop installs in Qwen-7B a procedure it fails even with the algorithm and examples in context (e.g. a custom Lean simp normal form, or 12-digit base-7 addition).
- **Leap:** Refutes A2. Weights become compiled reasoning, not only memory, and "the DSL is the calculus" becomes buildable.
- **Experiment:** A fixed budget of accuracy checks (removing the E0c confound); contrastive reads → hypothesis → low-rank edit → re-read. Report how many examples LoRA fine-tuning needs to match.
- **Why it might fail:** Real-LM circuits are distributed; E0c's success relied on a tiny model.
- **Cost:** 1 day; 1 GPU; ~15 long Opus sessions.


---
## List Z

1. **Self-improving dream loop (no Opus):** prover dreams shortenings, Lean-verified wins become new sleep data, re-sleep, repeat
   (expert iteration). Does the skill compound beyond Opus's edits?
2. **Opus designs the skills consolidation** (Exp E, but for skills): Opus agent with a GPU and the edit data, objective = prover's
   Lean-verified shortening on held-out files. It may choose DPO (shorter vs longer), RL against Lean, whole-file targets, etc.
3. **Whole-file sleep:** train on (file -> Opus's compressed file) instead of per-proof pairs, so weights learn cross-declaration
   restructuring (the ~84% the per-proof prover can't reach).
4. **Prover as Opus's tool** (`skill shorten <decl>`) inside the session, verified, free of the check budget; Opus offloads local golf
   and spends its budget on restructuring.
5. **Skills read-back:** a model slept on the library notes regenerates the notes relevant to the current file (vs BM25 rag).
6. **Bigger skills prover** (32B, same recipe on edits): is the 16% ceiling capability-bound?
7. **Context distillation of the library into the prover** (teacher = prover with library.md in context, student without).
