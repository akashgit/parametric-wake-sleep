# Form A: from memory (Opus, this session, no files opened while writing)
Caveat: my memory today includes the replay summaries I read an hour ago, so this is "memory after reading summaries".

## 1. What we have learned that bears on the original problem
- **Opus alone compresses RH files by ~25–30%.** Per-file sessions on the readable edition reach 0.72–0.77 of the original size with no memory (Bessel 0.719, Frames 0.773). With its own notes, 0.666 on Frames (22 files). Fairly sure.
- **That compression is removal, not abstraction.** Opus inlines single-use helpers, uses automation, shortens names and adds notation. In every arm it introduced **0 new development lemmas**; on Mathlib it re-created 0/10 deleted helpers. Sure.
- **Notes help through one habit** ("rewrite the whole file at once, delete helpers"), which saturates after ~7 files. About 15% of the gain is cosmetic (one-letter notations). Sure.
- **Weights as memory:**
  - trained on finished proofs: style only, no new ability (7B and 32B flat, ~3/53);
  - trained on Opus's edits: local golf, ~2–5% on loose code, ~16% of what notes give;
  - trained as a retrieval index: finds used lemmas better than text search (0.56 vs 0.41 recall), but did not make proofs shorter.

  Fairly sure.
- **The compact edition is 2.77× smaller than the readable edition (?), and it is a restructuring across files** (merged files, shared lemmas). Our per-file method cannot do that by construction. Fairly sure of the "restructuring", less of the number.
- **Early-days lesson:** weight edits worked when the model could already do the thing with the instructions in context. Writing weights blind, or adding abilities the model lacks, failed. Sure.

## 2. What we missed
- **We never looked at the 17M-line machine proof itself (?).** All compression work was on the readable edition, which a human-guided pass had already shrunk ~57×. We have been squeezing the last 25% out of an already-distilled text. The founding idea is about where the other 98% went, and we never measured what that redundancy *is*: repeated re-derivations of the same sub-argument? Duplicated lemmas? Enormous automation traces?
- **Our unit of work (one file per session) cannot find cross-file redundancy,** which is exactly what "no sleep phase" would create (the same sub-argument proved again in many places). The one whole-subtree run spent its effort inlining helpers instead.
- **The character metric rewards removal and abbreviation, not a shorter proof in the mathematical sense.** A shared lemma used 10 times should count once; we never scored description length.
- **The sleep in the founding idea belongs to the writer, during generation:** a prover that consolidates while it proves, so it stops re-deriving. We only ever did post-hoc compression of a finished proof. We never tested "a prover that sleeps writes a shorter proof from the same statements".
- **"Latent composition"** (weights letting a prover skip intermediate steps) was the stated reason to use weights at all, and was never tested on proofs.

## 3. How I would attack the original problem now
**Experiment 1: a redundancy census.** Take the largest proof text we have: the 17M-line certificate if it is available (?), else the full readable edition (~800 files). Normalize proofs and sub-proofs (rename binders, canonicalize tactic scripts or elaborated terms) and cluster near-duplicates. Output: what fraction of the size is repeated sub-arguments, how many distinct ones there are, and how often each recurs. This tells us which kind of consolidation the problem needs: lemma extraction if the redundancy is repetition, local golf if it is verbosity. One day, CPU plus Lean on wsp.

**Experiment 2: wake–sleep library learning on a large slice** (e.g. the 91-file New.Spanning).
- **Wake:** Opus compresses files in dependency order.
- **Sleep:** after every few files, mine recurring sub-arguments across *all* files so far, using the census clustering plus Opus judging which are real abstractions. Turn them into shared lemmas, refactor every use site, and check with Lean.
- **Metric:** total description length (shared lemmas counted once), plus characters.
- **Comparison:** the compact edition of the same region as the human target, and per-file compression as the baseline.

This is DreamCoder for Lean at real scale.

**Experiment 3: regenerate with sleep, the founding idea directly.** Take a slice's theorem statements only, and have a prover re-prove them in order:
- (a) with no memory;
- (b) with the library consolidated so far as text;
- (c) with it in weights (a prover slept on the lemmas and their uses).

Measure proof length and success against the original machine proof for that slice. If (b) and (c) write much shorter proofs than (a), "no sleep makes proofs long" is demonstrated causally.

**End state:** an automatic pipeline that takes the machine RH proof and produces a verified proof near the compact edition's size. It should come with evidence that the consolidation step, and not just a stronger editor, is what removed the redundancy.
