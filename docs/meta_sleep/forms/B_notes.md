# Form B: notes (research log)

## 1. What we have learned

**Where proof length comes from**
- **Local slack, removable without memory (high confidence).** On flattened post-cutoff Mathlib files, Opus compressed to 0.34–0.67× of the human original. A memoryless per-declaration agent (C0) came within 8–30% of the whole-file agent. The gains came from stronger automation (`grind`, `simp`), not from rediscovered abstraction: 0 of the 10 deleted Euler helpers were recreated. The RH readable edition has less slack per file: Bessel (199k chars) c0 0.72×, Frames (506k) c0 0.77×.
- **Memory does contribute, and what helps is skills, not facts (medium confidence, single seed).** On Frames (22 files, 4 checks per file), Opus with its own notes (`library.md`) reached 0.666 vs 0.773 without them, winning 21/22 files. The edge grew a little in the second half (0.751→0.635 vs 0.801→0.706). The notes were process rules plus "patterns that PASSED/FAILED". On the 12-file Bessel pilot with unlimited checks the two tied (0.714 vs 0.719), and a partial Bessel run at budget 4 shows about no effect.
- **Retrieval memory does not help (high confidence for this slice).** Grep over the out-of-context codebase gave −5.6% (0.637 vs 0.675). An Opus-designed contrastive memory beat BM25 at lemma recall (hidden-test R@10 0.56 vs 0.405), but compressing with it gave 0.656, which is within noise. In every arm, 0 existing development lemmas were newly introduced and about 60 were dropped. At this scale, compression means factoring and restructuring.
- **We have not touched the biggest lever, global restructuring.** The compact edition is 1/2.8–1/4 of the readable one and keeps only 74 file paths and 418 of 1,621 theorem names. Our best is about 0.67×. The full-view agent mostly *inlined* about 25 single-use helpers (0.79×), so here, making proofs shorter worked against abstraction.

**Weights as memory for proofs**
- **Facts-style sleep moved style, not capability.** We slept a 7B or 32B prover on Opus's verified proofs. Passing proofs went from 14.7× to 1.0× the original length, but held-out solves stayed at 3/53 for base and slept models at both sizes. Dream-shortening Opus's own files saved 0 chars.
- **Skills-style sleep worked (medium-high confidence).** Sleeping on (before → after) *edits* let the prover shorten 24 of 48 unseen proofs (base: 1/48). Three dream rounds took the held-out files from 59,299 to 56,526 chars (0.953), all Lean-verified. Opus saved 19,275 on the same files. On Frames this closed 15.8% of the c0→text gap. About 84% of that gap is cross-declaration restructuring, which a one-proof-at-a-time prover cannot do.
- **What the sleep is trained to do matters more than the recipe or model size.** Exp E shows the same: embeddings from generative sleep matched the base model's, and contrastive sleep doubled recall.

**Sleep-design lessons from the toy experiments (whether they transfer to proofs is untested (?))**
- Sleep should imitate the context, not the answers. Context-imitating consolidation could be built on (◇ defined via slept ⊛: 69–79%). Label SFT reached 92% on ⊛ itself but 1% when ⊛ was used as a building block.
- Verify-then-consolidate can beat the awake model: reversal 100% vs 14% awake, and latent two-hop about 100% vs 5%. This replicated on a second world and at 2× scale. Lean is a stricter filter than self-consistency (?).
- Repeated sleeps interfere: ⊛ fell from 79% to 0.3% after gradient-sleeping ◇. Gated blocks kept the old memory but leaked into general reasoning (GSM8K 58→28%).
- Edits do not simply add: naively composing two good edits gave 29% vs 57.6% for the better one. Repairing it required transporting one edit's probe into the other edit's coordinates.
- Writing new behaviour needs activations: weights-only succeeded 1/4 times, vs 4/4 with activations.
- Best recipe so far: self-verified gradient sleep, then a closed-form clean-up `dW·Sf(Sf+λSg)⁻¹`. On proofs the clean-up cost no skill.

**Verdict on the founding idea (medium confidence): partly right.** Much of the length is local slack that a memoryless agent removes. Carried skill memory adds about 10 more points on long series. The largest reductions, readable→compact and 17M→300k, came from global restructuring, and we never measured what caused them.

## 2. What we missed

1. **We never touched the 17M-line original.** All RH work used the readable edition, which is already roughly 36–58× shorter in lines. The founding claim (length comes from re-deriving without memory) is about the original and is untested. We don't know whether its bulk is duplicated lemmas, inlined copies, case explosion or verbose tactics.
2. **We never compared against the compact edition region by region,** although Step 2 planned to.
3. **We never measured understandability.** We scored non-whitespace chars. Many of Opus's wins (short names, `simp [*]`, dropped types, inlined helpers) arguably make proofs *less* readable. The compact edition may also give up some readability (?).
4. **The reasoner never slept.** Opus stayed frozen. Sleep went into a separate prover that solves about 5% of the codebase, while the founding idea is a reasoner that consolidates into itself.
5. **We only compressed existing proofs and never proved anything from statements alone.**
6. **We never counted re-derived helpers.** Opus wrote its own helpers (`Q1…Q15`, `L₈…L₁₅`) and kept re-deriving them across files, which is the founding pathology in miniature. We never measured that duplication, and never promoted those helpers into a shared Lean module, which would be the most readable kind of memory.
7. **Untested:** full-view inlining followed by per-file tightening (H10); lemma-chain analogues of the toy chaining result; edit transport across stacked prover sleeps; and the H13 2×2 (capped or retrieved notes × with or without prover), which was still running.
8. **Statistics and process:** single seeds on RH, with per-file noise up to ±15%. The budget counter enforced nothing in the Bessel pilot. One run picked up shared auto-memory contamination, and one frames3cap file got 3 checks instead of 4. The "scarce checks" explanation (H12) rests on comparing runs that differ in both budget and length (?).

## 3. How I would attack the original problem

**Principle, from the evidence.** Memory should store *transformations and abstractions*, and Lean should verify them. The most readable form of a consolidated abstraction is a Lean lemma. Weights should hold what overflows text: skills, plus recognition of when a lemma or rewrite applies. They should be trained on edit pairs or contrastively, not on finished proofs.

**Experiment 1: Anatomy of the 17M lines (CPU, days).**
- *Method:* Normalize every declaration in Alpöge's original (α-rename, strip whitespace). Hash statements and proof skeletons, and build the dependency graph. Measure duplicate and near-duplicate statements, reuse counts, case-split blow-up and the size distribution. Map each region onto the readable and compact editions. Then run memoryless c0 on one slice of the original that covers Frames.
- *What it shows:* how much of the 17M→300k drop is re-derivation (fixable by memory, the founding thesis), how much is local slack (fixable by c0), and how much is global structure.
- *Prediction (?):* duplication dominates the original, unlike the readable edition. If it doesn't, the problem should be reframed as restructuring.

**Experiment 2: Lemma-library sleep over a long series (the founding test).**
- *Setup:* per-file Opus on a slice of about 100 files, in four arms:
  1. no memory;
  2. capped text notes;
  3. notes plus a **promoted lemma module**. At each sleep, Opus mines its recurring helpers and sub-arguments from accepted files, dedupes them, and Lean-verifies them into a shared `Library.lean` that later files import. This is DreamCoder's compression step.
  4. arm 3 plus an edit-slept prover (online fine-tune/clean-up cycles, gated per cycle against interference) and a contrastive index, trained on Opus's edits, of which library lemma or transformation applies.
- *Measure:* ratio vs file index, re-derived helper counts, and size against the compact edition on the same region.
- *What it shows:* whether the benefit of memory grows with length, and whether abstraction, rather than golf, closes the 84% cross-declaration gap.

**Experiment 3: Proving from statements with a sleeping reasoner, scored for readability.**
- *Setup:* Hide a region's proofs, keeping only exported statements and definitions. A reasoner proves top-down, calling the library and the slept memory. After each block it sleeps: Lean-verified traces are consolidated by imitating the reasoner's verified reasoning, not only its final proofs, followed by the clean-up projection. Use a strong open-weights reasoner so that its *own* weights sleep, with Opus plus text memory as the comparison (?).
- *Score:* length, maximum proof length, dependency depth, and blinded LLM or human readability ratings against the compact edition.
- *What it shows:* whether sleep lets a reasoner write short proofs the first time instead of compressing afterwards.

**End state:** a Lean-verified RH proof of the same final statement. It is built on a layered lemma library, so each file is a short argument citing named lemmas, and it is smaller than the compact edition (about 76k code lines) and rated more readable. An automated wake–sleep loop produces it, and its memory (Lean library, notes, weights) is shown to be what shortened later sections: ablate the memory and those sections grow back.
