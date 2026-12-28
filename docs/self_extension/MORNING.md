# Tonight in plain words (2026-12-26)

**The question:** can Opus get permanently better by training an outside model (a 7B prover, or a small "lemma finder") with wake–sleep?

**Short answer from tonight:** not the way we tried it, in a real new math library. The outside model can hold useful knowledge (how the existing library gets used), but sleeping it on Opus's own new work did not add up over time. Two measured reasons:
1. **Too little data.** A small model needs thousands of checked examples to learn a skill. Opus produces a few hundred proofs per region, in a style the small model can't copy. Training on them made the small model *worse*: it started inventing lemma names that don't exist.
2. **New math is rarely reused.** The later files of a region mostly use brand-new lemmas or general library lemmas. Only about 5% of what they need showed up in Opus's earlier proofs. So "remembering what I did" has little to carry forward.

## What ran

**1. The blueprint test.** 549 theorems from a part of the RH proof written after Opus's training. All statements given, all proofs hidden.
- Opus alone proved 270/549 (49%).
- The small prover alone proved about 13%. After sleeping on the verified proofs it proved about 9%, which is significantly worse (17 vs 4 theorems, p = 0.007). It began making up names like `gridPos`.
- Opus + small prover: +1.6 points over Opus alone. Opus + slept prover: +0.2.

**2. "Opus writes the proof, the small model fixes the broken part."** Almost never works: 1 real fix out of 44. Where Opus's proof breaks, what's left is usually the main argument, not a small gap.

**3. A lemma finder in the weights.** It beats keyword search at finding the lemmas a proof needs (42% vs 35% in the top 10). It learned this from the existing library. Sleeping it on Opus's first-half proofs did not help on the second half.

**4. The most useful practical finding.** Our setup only showed Opus lemmas from the current region, but most needed lemmas (58%) live in the rest of the library. Giving Opus 12 lemmas from the **whole library** rescued 11–12 of 78 theorems it had already failed three times, against 2 of 78 for the same extra try with region-only lemmas (p ≈ 0.01). But plain keyword search did this as well as the trained lemma finder (12 vs 11). On fresh first attempts (all 262 theorems of the second half), Opus solved 85 with region-only lemmas, 99 with the trained finder's library-wide lemmas, and **108 with keyword search over the whole library** (p < 0.001). One library-wide try beats two region-only tries (108 vs 98). Again keyword search ≥ trained finder (21 vs 12 theorems only one of them solved). Mixing half finder, half keyword search gave 112, not significantly better than keyword search alone (13 vs 9). Why the trained finder doesn't win: it actually finds the original proof's lemmas *better* than keyword search, but Opus often proves the theorem a different way, using other lemmas it was shown. So training the finder on "lemmas the original proofs used" aims at the wrong thing. It should be trained on what Opus actually uses when it succeeds. That signal is small per run (168 used lemmas from 786 attempts), so it would need a data engine to multiply it. (The difference between the two, 108 vs 99, is not statistically significant; the clear result is that searching the whole library helps.)

**5. Made-up-math lab (helper agent).** In invented algebra theories Opus solved everything (no room to improve). The small model learned only from thousands of examples. Retraining on everything beat training on new examples only.

## What it means, and what to try next
- An outside model helps when it **holds knowledge Opus lacks and that gets reused**, and when it **picks from real options** (ranks existing lemmas) instead of writing from memory (which makes it invent things).
- So the next design: (a) Opus builds a *data engine* for each bottleneck skill (thousands of checked examples mined or generated), not sleeping on its few hard-won proofs; (b) the outside model owns the reused layer (the library, routine steps); Opus owns the new frontier; (c) train it on what Opus *actually uses* when it succeeds (and what unblocked it when stuck), not on what the original proofs contain; (d) grow it with replay.
- Test it where reuse is high: a library that Opus itself builds over many sessions, at depths where Opus alone starts to fail.

## The answer to the challenge, as of Saturday noon
**Question:** can Opus permanently extend its skills by training outside weights (a small model) with wake–sleep?

**What we found, in one line:** the outside weights do learn, but in every test with Opus in the loop, something simpler did as well or better. That simpler thing is the same experience kept as plain artifacts (proofs, notes, graphs) and searched or reused directly.

| what the outside weights did | what beat or tied them |
|---|---|
| lemma finder trained on the library (99 solved) | keyword search over the library (108) |
| prover slept on Opus's proofs (worse, then even) | the untouched prover |
| prover that learned Opus's proof-shortening edits | text notes alone (no gain on top) |
| fill the step where Opus got stuck | nothing fills them: 0 of 30 even with every standard tactic, so they are real math |
| new domain, graphs: a transformer learning the best graphs found | restarting the search from the best graphs themselves (126 of 127 edges at 40 vertices; the transformer added nothing) |

**Why:** a small model can only learn what is in the experience it is given. That experience is already available to Opus in a more direct form: the experience itself, searchable. Weights only win in two situations, and we have not yet reached either:
1. **The store is too big to search.** Millions of items, where keyword search stops finding the right one.
2. **The skill has to generalise to cases never seen.** No stored example can be reused; the pattern has to be inferred and applied to something new.

**What I would try next** (no runs started; these change direction, so your call):
- **Make the store too big for search:** grow the lemma store until keyword search breaks (e.g., all of Mathlib plus the RH proof, about 500k results), then test the trained finder there. This is the cheapest direct test of situation 1.
- **Test generalisation directly:** train on graphs up to 40 vertices with a proper canonical form, then ask for 45–50 vertices, where no stored example exists. Compare against padding the best stored graphs.
- **The real version of the question:** sleeping into the agent's *own* weights. With Opus that isn't possible, but an open model could play the agent, with text notes as the bar to beat.

## Also finished or fixed this morning
- **Proof-shortening replication (H12):** text memory still helps (0.712 vs 0.760 of the original length), but about half as much as the first run (0.666 vs 0.773). It helped on 15 of 22 files, not 21 of 22. The "it gets better as memory grows" pattern did not repeat.
- **Building the original RH proof:** it had stalled because the machine caps how many files one program can map at once, and Lean needs more than that cap for the deepest files. A small workaround (read the files instead of mapping them) fixed it. About 7,400 files left, ~4 hours; then the "which parts are actually used" analysis runs automatically.
- **H13 (prover that learns proof-shortening skills by online sleep), interim on 15 shared files:** no measurable gain from the skill module (capped memory 0.725 vs + skill module 0.734; search memory 0.746 vs + skill module 0.723; each 8 files better, 7 worse). It ends in a few hours.
- **Tactic-portfolio test:** 23 standard automation tactics closed 0 of the 30 well-formed holes where Opus got stuck. Opus's stuck points are real math, not routine steps.
- **Machines:** wsp2 and wsp3 are stopped, with their results saved to the data drive. wsp (H13) and rhbuild (the build) are running.

