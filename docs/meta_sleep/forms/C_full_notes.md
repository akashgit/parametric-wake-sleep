# Form C: full notes (everything)

Sources: research log, run outputs, agent workspaces, and my own counts on both Lean editions. "Chars" means non-whitespace characters, comments excluded (the project's metric).

## 1. What we learned

**The target, measured directly.**
- Readable edition: 803 files, 300k code lines, 13.85M chars, 18,227 theorems.
- Compact edition: 4.51M chars (0.326×) and about 7.0k theorems. By part: New/ 0.256×, Lib/ 0.375×.
- The readable edition has almost no surface redundancy left. In 8.75M chars of proofs there are only 5 exact duplicate proofs of ≥150 chars, and 3 more that differ only in names.
- What the compact edition removed is *decomposition*:
  - 41% of readable theorems are used exactly once (7,480 of them; their statements alone are 1.84M chars, 13%). In compact the share is 16%.
  - Only 17–19% of Frames/Bessel declaration names survive in compact. Their content was regrouped, mostly into `New/RealPlace` (138k chars).
  - These counts match by short name, so they are approximate.

**Opus compresses RH code modestly, and does it by restructuring, not abstraction (sure).**

| | Bessel (12 files, 199k) | Frames (22 files, 506k) |
|---|---|---|
| per file, no memory | 0.719 | 0.773 |
| per file + text notes | 0.714 | 0.666 |
| one agent, whole subtree | 0.79 | – |

- Mathlib files compress much further (0.34–0.67×).
- Across all arms on held-out Bessel files 9–12, Opus introduced 0 new shared development lemmas. My Frames diff agrees: no new lemma is clearly reused across files.
- The savings come from inlining single-use helpers (whole-subtree view) and from tactic golf (per file).
- Only 7% (Frames) and 11% (Bessel) of the code is fixed by the task rules, so the rules are not what stops us.

**Text memory helps on a long series with scarce checks (fairly sure for Frames).**
- Frames: 0.666 vs 0.773, with text winning 21/22 files (p≈5e-6). The advantage grows with file index.
- Replication (frames2, 10 files so far): 0.731 vs 0.792, text wins 7/10. The effect is smaller than in run 1, and noise is large: per-file c0 ratios between seeds range 0.81–1.20, though totals agree within 1.5%.
- Bessel shows no effect, either with unlimited checks or at budget 4 (8 files: 111,024 vs 111,211).
- The useful content of the notes is *transformations*: patterns that passed or failed, and process notes.

**Retrieval memory doesn't help (moderately sure; one seed per arm).**
- Grep over the codebase saves 5.6%.
- The Opus-designed contrastive usage memory clearly beats BM25 at retrieval (hidden-test R@10 0.56 vs 0.405), but buys about nothing in compression (0.656 vs 0.675 with no tool; 0.641 vs 0.637 for grep alone).
- Reason: compression asks "what could *replace* this chunk?", not "what did the original proof use?".

**Weights carry style, then skill, but not capability (sure about the direction, the sizes are small).**
- Slept on finished proofs, a prover's solve rate stays flat (7B and 32B: 3/53), while passing proofs shrink from 14.7× the original's length to 1.0×.
- Slept on 296 (long proof → Opus's shorter proof) pairs, it shortens 24/48 unseen proofs (base 1/48); three dream rounds reach 0.953×. On Opus's own output it adds almost nothing (53 chars).
- H13-lite: it closes 15.8% of the no-memory → text-notes gap. The other ~84% is restructuring across declarations, beyond a one-proof-at-a-time rewriter.
- The overflow 2×2 (H13) is only 1–4 of 22 files in. No result yet.

**General lessons from the earlier experiments.**
- Sleep must imitate the context, not fit labels: the ◇ chain on slept ⊛ scores 79% vs 1%.
- *What* the weights are trained to do matters more than the recipe: contrastive training doubled retrieval (0.235 → 0.509), and edits instead of finished proofs turned no effect into 24/48.
- Opus designs better memories than we do (Exp E).
- Edits don't compose without transport (29% combined vs 57.6%).

## 2. What we missed

1. **We never touched the 17M-line original.** Everything ran on the readable edition, already about 58× shorter in lines. We tested the last 3×, not the first 58×, where the founding hypothesis (re-derivation for lack of sleep) lives. Re-derivation is already gone from the readable edition, so the negative H5 result may be an artifact: memory of "this was already proved" should matter in the original (?).
2. **The metric rewards obfuscation, and understandability was never measured.**
   - The notes recommend two-letter helper names (`fI`, `hK`).
   - Counting tokens instead of characters, our ratios get worse: Frames text 0.700, c0 0.825, Bessel whole-subtree 0.864.
   - The compact edition's token ratio is 0.316, so it did *not* gain by renaming.
   - The gap to compact is therefore bigger than the character numbers suggest.
3. **The per-file brief misstated the metric** (it omits "outside comments"). So the notes' first lesson, "biggest win by far: delete docstrings", does nothing to the score: the agent counted Lengths as 26.7k → 11.6k, the scorer as 14.4k → 11.6k. Nobody audited the notes for correctness.
4. **The harness forbids the move that delivered compact's 3×.** Definitions are kept verbatim, exported statements stay in place, and tasks are subtrees. Redefining and re-decomposing across folders is impossible.
5. **We built "expand then compress" but never used it on RH.**
   - Step 0 showed it beats compressing the original by 22–25%.
   - The flattener (an automatic inliner) exists, and 41% of RH lemmas are used once.
   - Yet H10 (inline, then compress) was never run.
6. **The sleeping model was never the reasoner.**
   - It was a 7B/32B helper that solves about 5% of the theorems and rewrites one proof at a time.
   - It was never trained on refactorings that span several declarations.
7. **Scale and statistics are thin.**
   - We touched about 5% of the readable edition; the 91-file Spanning task (1.83M chars) was built and never run.
   - Overflow is simulated with an 8k cap.
   - Most runs are single seeds, some conclusions rest on ~1% differences, and budgets and briefs changed between runs.
8. **The planned headline metric, the consolidation ratio (effort per char saved as memory grows), was never measured.**

## 3. How I would attack it now

**End state.** A Lean proof of the same five theorems, with the same `Statements.lean` and standard axioms:
- at most the compact edition's size *in tokens*, with no name-shortening (stretch: ≤0.2× of readable);
- every file states a meaningful lemma, and a machine-generated blueprint matches the Lean;
- produced by a loop where the reasoner (Opus plus tiered memory, and a slept open model) gets cheaper per file as it consolidates.

Rough cost of one full pass over 803 files, extrapolated from Frames (about $170–230 and 14–18 agent-hours per 22 files): $6–15k and about 500 agent-hours (?).

**Experiment 1: where does the redundancy live? (2 days, mostly scripts)**
- **What:**
  - Get the public 17.4M-line original.
  - Run the counts used here on it: exact and renaming-only duplicates, repeated statements (re-derivations), single-use and dead lemmas.
  - Map the Frames+Bessel region across original → readable → compact.
  - Re-score every existing run with a token metric that doesn't reward short names, and fix the brief.
- **Shows:** whether the 58× is re-derivation (then memory of what was proved is the sleep that matters) or verbosity; and the true gap to compact on our region (compact ≈0.2–0.3× there (?) vs our 0.70 in tokens).
- **Decides:** start from the original (the founding test) or from the readable edition (the practical route).

**Experiment 2: expand, compress, refactor, on Frames+Bessel (1 week)**
- **Pipeline:**
  1. Mechanically inline every single-use internal lemma.
  2. Per-file Opus compression with retrieved text notes, plus the skills-prover pass.
  3. A whole-subtree *refactoring* wake. A script mines proof and goal shapes that recur across files (anti-unification candidates). Opus then introduces shared lemmas, and is allowed to change definitions (whole-development rebuild on wsp).
- **Arms:** with and without step 3; definitions frozen vs free; 2 seeds each.
- **Shows:** whether the gap to compact comes from decomposition (steps 1 and 3) or from local work. It also tests H10.
- **Target:** ≤0.5 in tokens.
- **Also:** log every refactoring as before → after training data for multi-declaration skills.

**Experiment 3: a sleeping reasoner at real scale (New/Spanning, 91 files, then all of New/)**
- **Setup:** the best pipeline in dependency order, with tiered memory: capped core notes, a retrieved archive, a ledger of new shared lemmas, and an open prover re-slept every K files on Opus's single-proof edits *and* multi-declaration refactorings, with Opus designing that sleep (as in Exp E).
- **Controls:** no memory, text only, frozen prover; later files held out.
- **Metrics:** token ratio; consolidation ratio (checks and tokens per 1k chars saved, against file index); a reader-model comprehension test.
- **Shows:** whether gains compound with sleep once notes outgrow the context naturally, not through an artificial cap.
- **Success:** per-file effort falls and the ratio beats compact's New/ (0.256).
