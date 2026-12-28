# Five memory forms, one question: what they gave, how they differ, and what to do about RH

**The test.** We asked the same question about the *original* problem (why the machine RH proof is 17M lines, and how to get a much shorter one with a reasoner that sleeps) to five forms of memory of the same two days of work:

| form | what the answerer had | who answered |
|---|---|---|
| A, memory | nothing but what I remembered (I had read summaries an hour earlier) | me |
| B, notes | the research log only | fresh Opus |
| C, full notes | everything: log, reports, raw run outputs, the Lean files, shell access | fresh Opus |
| D, summary | my one-file condensed summary of the whole history | fresh Opus |
| E, weights | an 8B model trained on the full written record; 200 questions to it, nothing else | fresh Opus |

Answers: `A_from_memory.md`, `B_notes.md`, `C_full_notes.md`, `D_summarized.md`, `E_parametric/E_parametric.md`.

## 1. What every form agreed on (the solid core)

1. **We never looked at the 17M-line original.** All the compression work was on the readable edition, which is already ~55× smaller.
2. **Opus shortened files by deleting and tightening, not by inventing reusable lemmas.** 0 new shared lemmas in any arm.
3. **One-file-at-a-time cannot restructure across files**, and restructuring is what made the compact edition 3× smaller than the readable one.
4. **The model that slept was never the writer.** Sleep went into a separate small prover. The founding idea is about the writer itself.
5. **Next step: a sleep that builds a shared lemma library** (DreamCoder-style), scored on the size of the whole proof, not per file.

## 2. How they differed

| form | what it was good at | what it got wrong or could not do |
|---|---|---|
| A, memory | the storyline and the freshest ideas; short and clear | few numbers; can't check itself; coloured by what I read last |
| B, notes | kept the early small-model lessons the others dropped (sleep must copy the context, not the answers; checking then consolidating beat the awake model; repeated sleeps overwrite each other; edits don't stack). **Only B noticed that Opus re-invented its own helper lemmas (Q1…Q15) file after file**: the founding problem in miniature, inside our own runs | can't check anything; inherits the log's mistakes |
| C, full notes | **the only form that found new facts and corrected old beliefs**, because it could go back to raw material: our notes' top tip ("delete docstrings, biggest win") does nothing, since our per-file instructions misdescribed the score (verified in `rhrun.py`); the readable edition has almost no copy-paste left; what the compact edition removed is structure (single-use lemmas 41% → 16%); our rules forbid the moves that made compact small; by tokens instead of characters our results look worse | slow and expensive (79 tool calls); its new counts are its own, partly unchecked |
| D, summary | the sharpest interpretation and the most decisive plan ("memory worked as a one-line policy: be bold, rewrite, delete"; "sleep only consolidates what the model can already do awake"; "per-file scoring punishes shared lemmas") | states interpretations as facts; cannot catch errors in the summary (it repeats the summary's framing, and could not know the docstring tip was bogus) |
| E, weights | the overall shape and the gaps came through well: it found the same "what we missed" list as the others, plus one point of its own, **"the two threads never met"** (the weight-writing research never fed the Lean work). The reader was well calibrated: it cross-checked every number with a second question and marked doubts, and it set a clear decision rule (if near-copies are under 20%, the founding idea is weak) | **it got the main positive result backwards.** It concluded that text notes "never measurably helped", when they won 21 of 22 files (0.666 vs 0.773). The memory recalled the right number (0.666) but attached Bessel's comparison (0.719, where notes really did tie) and a made-up verdict, so it **blended two similar experiments**. It also invented entities ("GPT-6 Astra", "a P vs NP proof"), drifted numbers (one task came back as 0.708, 0.791 and 0.809), and agreed with leading questions |

**In one line each:** memory gives the gist; notes give the history; full notes give the truth (and new facts); the summary gives the sharpest opinion; weights give the shape of the project but blur look-alike episodes, and can flip a conclusion while sounding sure.

**Why the forms differ (the pattern):**
- The more raw the memory, the more it can *correct* itself (C fixed real errors; A, D and E could not).
- The more compressed the memory, the more *decisive* the answer: D (summary) gave the crispest plan, E (weights) the most confident errors.
- Weights fail in a specific way: experiments that look alike (Frames and Bessel, both "notes vs no notes") merge. This is the same interference our small-model experiments found when two similar facts were slept in turn.
- All five reached the same "what we missed" list. **The gaps survive every form of compression; the specific numbers do not.**

## 3. What none of them could know

All five are memories of *our work*. None contains facts about the original proof, because we never looked at it. Today I looked (scripts `proofcomp/rh/census_orig.py`, `census_near.py`, `census_defs.py`; results in `runs/census/`). The original is 175,187 files with 1.07M declarations (819k theorems); the median theorem is 391 characters.

**What the original's size is made of** (non-whitespace characters, text-level counts without a build):

| part | share | notes |
|---|---|---|
| copies: the same statement proved again (up to renamed variables and numbers) | 4.2% | 53,760 extra copies. One basic fact (`spMap_comp`) is proved 130 times under different names: the "no memory" pattern, but on tiny lemmas |
| copies: identical proof text | 0.8% | |
| copies: duplicate definitions | 0.15% | 6,927 extra copies (3% of definitions) |
| lemmas nothing refers to | ≥1.2% | lower bound; short-name matching over-counts uses |
| file headers (imports etc.) | 17% | 175k files, many holding a single theorem |
| **a general theory of abelian varieties** | **51%** | 99,247 files. The readable edition touches this material in about 124 of 803 files (abelian schemes, isogenies, Jacobians) |
| WeilBound, étale cohomology, resolution of singularities | 6.4% | never named in the readable edition (it has a small `Lib/Weil`) |

**The readable edition is mostly a rewrite**: only 5% of its theorem names occur in the original (18% of its definitions). Its README says it "follows that proof's method; many steps are proved by other arguments".

So "the machine proof is mostly redundancy", written into our own question, is wrong if redundancy means copies: copies are about 5%. The 55× came mostly from two other things:
1. **Building only what the proof needs.** The original builds broad theory, above all abelian varieties at half its size; the rewrite builds a thin slice.
2. **Better arguments and coarser lemmas** in the parts both versions share. Even outside the big theories, the original is about 25× larger than the readable edition.

**Lesson about memory forms:** going back over our own history showed *where we hadn't looked* (all five forms said "we never touched the original"), but only going back to raw material produced new facts (form C on our own files, the census on the original). Sleep reorganises what you have; it can't replace looking.

## 4. What this means for the original problem, and the plan

**Restating the founding idea correctly.** A writer with memory of "what I have already proved" would save about 5% here. A writer that knows **what the proof actually needs** could save around half, by not building the general abelian-variety theory, and **better arguments** account for most of the rest. Both need a *global view* of the proof that a writer working step by step without consolidation never has. So the sleep that matters is consolidating the **plan**: which results are used downstream, and which routes worked. A store of lemmas alone is not enough. Our own evidence agrees: text notes helped Opus by changing its *policy* (be bold, rewrite, delete), and sleep never invented a new proof idea.

**Experiment 1: which parts does the proof actually use? (CPU, about a day)**
- Build the original once on minicloud (estimated 5–10 hours on 64 cores) and extract the declaration-level dependency graph of `riemannHypothesis`.
- Measure how much of each theory is actually used, especially the 99k abelian-variety files, how long the chains are, and how many lemmas are one-off steps.
- *Shows:* whether the original's bulk is needed by its own route, or built "just in case". This decides whether "build only what you need" is a pruning job (cheap, mechanical) or a re-planning job (needs a reasoner).

**Experiment 2: a matched region, rewritten two ways (Lean on wsp, Opus on the Mac)**
- Pick a region where the original and the readable edition prove the same results, for example background material that was "ported and then rewritten".
- Arm 1: per-file compression, i.e. what we did all week.
- Arm 2: a goal-directed rewrite. Start from the results the rest of the proof needs, prove only those, and sleep between batches. Sleep turns recurring steps into a shared Lean library and writes notes on which routes worked.
- *Score:* total size of the region (library counted once) against the original region and against the readable edition's version of it.
- *Shows:* how much of the human-guided distillation a sleeping writer can reproduce on the same material.

**Experiment 3: write from the top with a sleeping planner (the founding claim, tested directly)**
- Hide a region's proofs. Keep its top theorem and the statements it may use.
- The writer plans top-down and proves the pieces. Between chunks it sleeps, updating the plan (what is still needed), the lemma library and the notes. Compare with no sleep at matched effort.
- *Shows:* whether a writer that consolidates its plan writes a short proof the first time, instead of compressing a long one afterwards.

**End state:** a loop that takes a region of the original and produces a verified version near the readable edition's size, with ablations showing which memory (plan, lemma library, notes, weights) produced the gain. Then scale region by region.

**How we should keep memory from now on (from the forms test):** keep the raw material reachable (C was the only form that found errors); use summaries to choose direction (D was the most decisive); use weights for gist and recognition only, never for specific numbers (E flipped a conclusion); check every number against raw files before acting on it.
