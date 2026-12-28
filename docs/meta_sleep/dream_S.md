# Dream S: leap hypotheses for parametric wake–sleep

## 1. Diagnosis

Opus can edit weights without gradients when it reads activations and re-reads the edited model, and the text memory works. But no weight memory has yet improved Opus's end result, and the current benchmark cannot produce one. Four assumptions may be wrong.

- **"The memory is knowledge."** In proof compression the value of `library.md` is one workflow line (be bold, inline single-use helpers). A policy fits in a sentence, so it never overflows: Opus read the entire 116k library in 22/22 sessions, and the gain saturates near 30k chars.
- **"Overflow means the context window."** An agent with a filesystem never overflows; it pages text in with grep. At scale, the competitor for weights is agentic search over an unbounded text store, not truncation (H13). Weights must supply what search structurally can't: corpus-wide statistics (what recurs), keys on usage rather than surface form, generalization to items never stored, and cheap recognition signals.
- **"Read-back means a small model writes text."** Sending Opus's query through a 7B's generation brings in the 7B's awake limits (A2). Recognizing is easier than generating, yet log-probs, probes and activations have never been used as the read channel.
- **"Sleep means gradients on finished artefacts."** Every win came from changing the target (A3) and from Opus-designed, activation-guided writes. The later phase dropped that method.

Rigor debt (single seeds, ±15% per-file noise, unequal budgets) means everything below needs ≥2 seeds, matched checks and variants per check, and predictions registered in advance.

## 2. Seven leap hypotheses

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

## 3. Ranking
1. **L2:** cheapest, offline stop rule, existing data, and the likeliest first case of weights improving Opus's result.
2. **L1:** the most direct answer to the PI's ask, with size and leakage under control. Costly but decisive.
3. **L3:** the natural overflow regime; run once L1/L2 tools exist, with the 2 h pre-check limiting risk.
4. **L4:** good odds of a clean positive and a prerequisite for any growing memory, but not end-to-end.
5. **L5:** cheap and quantitative, but depends on A2 holding for long contexts.
6. **L6:** cheap with a low prior (0/10), but a positive would recast compression as abstraction.
7. **L7:** boldest and least likely; run only after L4 shows the write method scales.
