> **Current work (29 Dec 2026):** the teacher–apprentice practice project. Start with `HANDOFF.md`, then `STATE.md` §−1.

# Self-extension: can Opus permanently grow its skills by training external weights?

*Started 2026-12-25, 23:30. Goal (the user's framing): Opus stays frozen; it trains an external module (Qwen-class model or MLP) through wake–sleep, so that Opus + module permanently has a skill that Opus alone lacks, and the gain compounds.*

## 1. What all the experiments so far say (the leap)

**Where weights clearly helped Opus, they were used as proposals that something checked:**
- Facts slept into Qwen after self-verification beat the awake model with the document in context: reversal 100% vs 10%, two-hop 99% vs 2%.
- Opus read through an Opus-consolidated Qwen memory: 60/60.
- A prover slept on Lean-verified *edits* shortened 24/48 unseen proofs, against 1/48 for the base prover.
- E0c: Opus carved a new skill (multiplication) into a network while keeping addition at 100%, but only with execution feedback.

**Where weights failed, they were used as a memory of what happened:**
- A prover slept on finished proofs changed style, not ability (3/53 before and after).
- The weights-memory form (2026-12-25) blended two look-alike experiments and flipped the main result.
- A second sleep overwrote the first (◇ on ⊛: 79% → 0.3–45%).

**Principle.** External weights extend Opus as **intuition inside a verified ratchet**, not as storage:
1. Opus plus the module search for solutions, and a verifier filters them.
2. Sleep trains the module on the verified successes, on the exact relation Opus will query (situation → useful step).
3. The module's proposals now reach further, so the next search does too. Repeat.

The module's errors cost nothing because everything is checked. Its value is generalising across thousands of cases, and holding more than fits in Opus's context. Text notes do neither (the forms test: text is better for specifics, but cannot generalise to unseen instances).

**Where weights should beat text:** skills too large or too fine-grained to write down. The clearest real case is a Lean library Opus has never seen. The RH readable edition (Nov 2026, after Opus's cutoff) has 18k theorems, about 4M tokens.

## 2. Experiment BP: proving a region from its blueprint (`proofcomp/rh/bpwake.py`, run `det1`)

- **Task:** New/Determinant of the readable edition: 28 files, 549 theorems in import order (5 files excluded, because hiding their proofs breaks compilation). Every definition and statement is given; every proof is hidden. This is exactly the situation of re-writing the RH proof from a blueprint.
- **Per theorem:**
  - **Opus**: 2 rounds with Lean's errors. Opus's attempts are shared by both arms, so they are also the Opus-alone baseline.
  - **Each arm's prover** (DeepSeek-Prover-V2-7B): 8 samples, all checked in one Lean compile.
- **Arms:**
  - `frozen`: the base prover, never trained.
  - `sleep`: after every 40 newly verified proofs from any source, the base prover is retrained on all verified proofs so far (replay of everything, so no overwriting) and swapped in.
- **Readout:** per file, in order: Opus alone; prover alone; Opus+prover (the system calls Opus only when its prover fails); and **theorems only the sleeping prover solved** (the system exceeding Opus).
- **What would show self-extension:**
  1. The sleeping prover's solve rate rises over the files while the frozen one stays flat.
  2. Opus+sleep pulls ahead of Opus+frozen.
  3. The share of work Opus must do falls.
- **Caveats:** one region, one seed. Both arms use the same Opus results, so the comparison isolates the prover. Retrieval of earlier statements (text memory) is given to everyone equally.

## 3. Next, if BP shows a signal

- **Permanence across regions:** start a second region (e.g. Lib/GaloisRep) from the Determinant-slept prover vs the base prover. Do the skills carry over? Does the new region erase the old one?
- **Opus designs the sleep** (Exp E showed Opus designs better memories): what to train on (proof steps, failed→fixed pairs, lemma usage), and how to key it.
- **A fast synthetic domain** as a lab for the ratchet's mechanics: an unfamiliar rewriting calculus with a microsecond verifier, where thousands of cycles fit in a night. Use it to study replay vs incremental sleep, projection clean-up, separate modules per skill, and proof length with vs without a lemma library (the founding idea).

## 4. A different domain: what would make the ratchet fast enough to study properly

The Lean blueprint is the real test, but each cycle costs hours (Opus attempts take ~5 min, and Lean checks of RH files take 10–60 s). Our questions about *how* to sleep need hundreds of cycles:
- replay everything vs incremental updates;
- one module vs one module per skill;
- what Opus should write into the module (proofs, failed→fixed pairs, lemma-use cards, tactic steps);
- whether a second skill erases the first.

**Proposal: alien mathematics in Lean core.** Generate a fresh formal theory that no model has seen: a structure with a few operations and a dozen axioms, stated as a Lean `class` with **no Mathlib import**, so a check takes about a second, not a minute.
- **Theorems:** produced by random forward derivations from the axioms, so every one is provable. Difficulty is set by derivation depth, and there can be thousands per theory.
- **Skill to acquire:** proving theorems in a theory Opus has never seen. That is exactly the RH situation (a new library), at 1/50th of the cost per check.
- **Measurable:**
  1. the ratchet curve: solve rate on held-out depth-d theorems against sleep cycles;
  2. the founding idea directly: total proof length with vs without a growing lemma library;
  3. permanence: train theory A, then theory B, and re-test A;
  4. composition: theory C defined on top of A.
- **Opus's role:** it attempts what the module can't, writes the sleep data, and proposes lemmas (abstraction). The module does the many cheap steps.

Why this domain and not code, games or ARC:
- In code, Opus can write a program, which is the perfect text memory, so weights have nothing to add.
- In games, it is just AlphaZero, with no Opus.
- ARC is likely contaminated, and its verification is not formal.

A new formal theory is the case where a skill (fluency in a theory) is too fine-grained to write down, verification is exact, and the result transfers straight back to the RH library.

## 5. Results log (night of 2026-12-25/26)

### 5.1 Alien-mathematics lab (helper agent; full report `runs/alien/REPORT.md`)
- Fresh algebraic theories in Lean core (10 axioms, finite model, theorems by random rewrite walks, depth 2–32, checks in 0.3 s).
- **Opus is at the ceiling:** 240/240 held-out at every depth, 864/864 practice, 30/30 on a second theory. So "Opus + module beats Opus" cannot show here; walk depth is not difficulty for a reasoner that proves general helper lemmas.
- **The module (DeepSeek-Prover-V2-7B) learns only with quantity:** about 600 examples teach format only, whatever the source (own proofs, Opus's proofs, textbook proofs). 1.8k → 4k textbook examples teach real skill at depths 4–8 (6 → 65 of 180). At matched amounts the source did not matter.
- **Replay beats incremental sleep:** retraining from base on everything scored 315/715. Training the slept model only on the new examples scored 276/715 (paired +28/−58, p ≈ 0.002). This is the same overwriting we saw earlier (a second sleep erased the first), now measured cleanly.
- Lesson for the design: a small module can only add to Opus where Opus is *not* at ceiling, and it needs thousands of verified examples per skill. Both point back to the real library (where Opus fails often) and to multiplying the data per proof (every proof step is an example).

### 5.2 Fill pass: "Opus sketches, the module fills" (`proofcomp/rh/bpfill.py`)
- Motivation: the module as an independent prover adds about 1 theorem per file over Opus (BP, files 1–4). Where weights clearly helped before, they were trained on the exact relation that gets queried (edit pairs: 24/48 vs 1/48; contrastive usage index: R@10 0.56 vs 0.41). The relation Opus needs help with is "this step of my proof failed: prove it".
- Per Opus failure (after 2 rounds): Opus gets a 3rd call (the baseline the module must beat). Then each failing step of Opus's attempt is cut into a hole (`extract_goal` prints its goal as a standalone theorem). The module samples 8 proofs per hole; if all holes close, the pieces are spliced back and the whole theorem is checked by Lean.
- Fill-sleep test: wake = files 1–14 of the region. 173 verified proofs give 216 step pairs (step goal → step tactics) plus the 173 whole proofs. Three modules: base + whole proofs (control), base + whole + steps, studied + whole + steps. Test on the Opus failures of files 15–28.

### 5.3 Blueprint 2×2 (`bpwake.py`, New/Determinant; first 12 files, 248 theorems)
| | solved | solved where Opus failed |
|---|---|---|
| Opus (2 rounds) | 60.5% | – |
| base prover (8 samples) | 16.5% | 5 |
| base prover, slept every ~40 verified proofs (replay all, retrain from base) | 10.9% | 1 |
| studied prover (17.5k library proofs) | 11.7% | 0 |
| studied, slept | 12.1% | 0 |
- **Sleeping on Opus's proofs damaged the base prover:** after the first sleep, frozen-only 9 vs slept-only 0 (sign test p = 0.004). The studied prover was unaffected (2 vs 4). A few dozen to ~140 foreign-style proofs shift the format and erase skill (the alien lab: ~600 examples teach format only).
- Studying 17.5k proofs from the rest of the library did not help in this region.
- Opus + base prover = 62.5% vs Opus 60.5%: as an independent weaker prover, the module adds about 2 points, and sleeping removes even that.
- Opus's solve rate falls through the region (74% on files 1–4, 0–30% on many later files), so there is room; the module does not fill it.

### 5.4 Fill pass results
- Opus's 3rd call (control): 2/83 failures solved.
- Holes filled: 0/46 by base and studied provers; after fixing hole printing (true step proofs accepted 5/11 → 8/11), still 0 for all five modules (base, studied, and three modules trained on 216 step pairs + 173 whole proofs from files 1–14).
- **What the holes are:** 51 of 55 holes are "rest of the proof" cuts. Opus's attempts mostly break in the main line of the proof (a top-level tactic), not inside a helper `have`, so the hole is everything that remains to prove from that point. Only 4 were inner steps. So the test answered "can the module finish Opus's proof from where it breaks?" (no: 0/55), and barely tested routine gaps, because Opus rarely fails on those.

### 5.5 Index ratchet (`/tmp/pc/idx2`, wsp3 `/scratch/idx`): weights as a lemma index for an unseen region
Test: for each theorem of files 15–28, rank the importable lemmas; score recall@10 of the lemmas its original proof uses (210 goals).
| index | R@10 | region lemmas | outside-region lemmas |
|---|---|---|---|
| BM25 over statements | 0.347 | 0.541 | 0.160 |
| contrastive index, trained on the library outside the region (H11 recipe) | **0.420** | 0.549 | **0.239** |
| + 67 more steps, replay only (control) | 0.406 | 0.511 | 0.235 |
| + sleep on Opus-verified proofs of files 1–14 | 0.401 | 0.494 | 0.241 |
| + sleep on the original proofs of files 1–14 (oracle) | 0.413 | 0.484 | 0.277 |
- **Weights beat text** by 7 points, all of it on lemmas from the wider library (usage knowledge BM25 cannot see).
- **Sleeping on the first half did not help the second half**, not even with the original proofs. The reason is in the data: the second half's needed lemmas come from outside the region (58%), the same file (27%, already in Opus's context), earlier region files (8%), other later files (7%). Only 16% were ever used by a first-half original proof, and 4.7% by Opus's verified first-half proofs. **A mathematical frontier mostly uses fresh local lemmas plus the general library, so "memory of what I used" carries little forward within a region.**

## 6. What tonight says, and the next leap

**The naive ratchet does not turn in a real new library.** "Opus works, a small model sleeps on Opus's verified work, the small model then adds to Opus" failed in all three forms tested:
- as an independent prover: +2 points over Opus, and sleeping on Opus's proofs made the prover *worse* (p = 0.004);
- as Opus's finisher (prove what remains where Opus's proof breaks): 0/55;
- as a usage memory slept on the first half of a region: no gain on the second half.

**Two structural reasons, both measured:**
1. **Data starvation.** A small model needs thousands of verified examples per skill (alien lab: 600 teach format only, 1.8k–4k teach skill). Opus's verified output in a region is a few hundred proofs, in a style the small model cannot execute; sleeping on it shifts format and erases skill.
2. **Low forward reuse.** New mathematics is consumed locally. The second half of the region needs lemmas from the general library (58%) or its own file (27%); only 5% appear in Opus's first-half proofs. The region's lemmas are also barely used downstream (1.4% of downstream lemma uses). What Opus learns at the frontier is rarely needed again.

**What did work tonight, and before:** weights holding knowledge Opus lacks *and* that is reused: the library-usage index (R@10 0.42 vs BM25 0.35 on an unseen region, all of the gain on general-library lemmas), facts consolidation (reversal 100% vs 10%), edit skills learned from hundreds of narrow, dense examples (24/48 vs 1/48).

**The leap (proposed design for self-extension):**
1. **Sleep on a data engine, not on episodes.** When Opus finds a bottleneck skill, it builds an engine that produces thousands of verified examples of that one relation (mined from the library, or generated and checked), and the module is trained on that. Opus's own rare successes are not enough data.
2. **Give the module the layer that is reused.** Reuse is high in the general layer (what exists in the library and how it is used, routine side goals, tactic idioms) and low at the frontier. The module owns the general layer; Opus owns the frontier.
3. **Grow the module as the general layer grows.** Permanence comes from replay (replay ≫ incremental, p ≈ 0.002). Each new general-layer result, and its uses, goes into the next sleep with everything before.
4. **Make the module a grounded selector, not a generator.** Generative sleep on a small sample makes the module confabulate plausible names (5.6). A contrastive module that ranks *existing* items (lemmas, tactics, candidate steps) cannot invent anything, and it is exactly the form that beat text (H11; 5.5). Opus generates; the module selects and remembers.
5. **Train on what helps Opus, not on what proofs contain.** The index trained on "lemmas the original proofs use" wins offline but not downstream, because Opus often proves the theorem another way (most statements it uses are not in the original proof; 5.7). The useful signal is Opus's own uptake: which offered results end up in its verified proofs, and which stuck goals they unblocked. Each call gives a few such labels (168 from 786 calls tonight), so this signal must be multiplied by a data engine (point 1), e.g. masking: hide a result from the library, see whether Opus can still finish, and learn the cases where it cannot.
6. **Judge only on Opus's failures:** problems Opus + module solves that Opus alone does not, at equal Opus budget.

**Where to test it:** a development where the general layer is *written during the run* (so the knowledge is new to every model and reused heavily). For example, Opus writes a library for a fresh alien theory over many sessions, with its own helper lemmas reused by later theorems, at depths where Opus alone starts failing; or the RH library, region by region, with the index re-slept on each finished region's *exported* results.

### 5.6 Why sleeping hurt the prover (mechanism)
- Updated (345 theorems after the first sleep): base 45 solved, slept 32; base-only 17 vs slept-only 4 (sign test p = 0.007). Passing samples: 83 vs 53 of 8 per theorem.
- **The slept prover confabulates region-style names:** a made-up identifier or field is the first error in 47% of its failures (147/313) vs 34% for the base (102/300). Examples: `untwistedRamifiedTwist`, `levelSpace_mem_iff`, `gridPos`, `isSchwartz`, none of which exist.
- Sleeping on a hundred proofs of a region teaches the *shape* of the region's vocabulary, not its content. This is the same failure as the weights-memory form in the meta-sleep test (blending look-alike episodes). It is the generative-recall failure that the contrastive index avoids: the index ranks *existing* names and never invents one.

### 5.7 Opus A/B on its triple failures (files 15–28; final 08:35)
Each failure (Opus failed 2 rounds + a 3rd call with BM25 statements from earlier *region* files = control) gets one more call with 12 retrieved statements from the *whole importable library*:
| arm | solved | control on the same theorems | Fisher p |
|---|---|---|---|
| index (weights), query = theorem | 11/78 | 2/78 | 0.017 |
| BM25, query = theorem | 12/78 | 2/78 | 0.009 |
| index, query = stuck goal (+ the cut attempt) | 6/53 | 1/53 | 0.11 |
| BM25, query = stuck goal (+ the cut attempt) | 6/53 | 1/53 | 0.11 |
- **Library-wide retrieval rescues ~15% of Opus's triple failures** (20 of 85 distinct theorems rescued by at least one arm; several arms = several tries). Caveat: the control ran earlier, not side by side.
- **The weights add nothing over text here:** index vs BM25 on 76 common theorems 11 vs 12 (index-only 5, BM25-only 6). The better offline ranking (R@10 0.42 vs 0.35) does not show downstream. What mattered is the candidate pool (whole library vs region).
- **Fresh round-1 attempts with library-wide retrieval (final, all 262 theorems of files 15–28; no history, one call each):**

  | round-1 retrieval (12 statements) | solved | vs original round 1 (wins / losses) | sign p |
  |---|---|---|---|
  | original: BM25 over earlier *region* files | 85 (32.4%) | – | – |
  | index (weights) over the whole library | 99 (37.8%) | +24 / −10 | 0.024 |
  | BM25 over the whole library | **108 (41.2%)** | +31 / −8 | < 0.001 |
  | (original after 2 rounds) | 98 (37.4%) | | |

  - One library-wide BM25 attempt beats two region-only rounds (108 vs 98).
  - Index vs BM25: index-only 12, BM25-only 21 (p = 0.16). The trained index is not better than BM25 downstream, despite its better offline ranking.
  - On the 164 theorems the original never solved (2 rounds): BM25 21, index 14, either 26.
  - Caveat: the original round 1 ran days earlier (different load), not side by side; the two new arms ran side by side.
  - **Does the index add anything on top of BM25?** `fresh_union` (BM25 interleaved with the index, still 12 statements), 260 matched theorems: union 112, BM25 108, index 99. Union vs BM25: 13 vs 9 theorems only one of them solved (p = 0.52), so **no significant gain from adding the weights**. Union vs index-only: 17 vs 4 (p = 0.007). The three arms together rescue 29 of the 162 theorems the original never solved (BM25 alone 21).
- **Why the better offline index does not help Opus more (corrected 09:10 after the final data; `/tmp/pc/miss/{miss,uptake,rare}.py`):**
  - First guess (popularity): the index's 12 statements are popular general-library lemmas (mean 4.9 library uses, 79% `Lib/`), BM25's are specific rare ones (mean 0.9 uses). **This does not explain it.** The index recalls the original proof's other-file lemmas better in *every* popularity bucket (never used elsewhere: 0.28 vs 0.23; 1–2 uses 0.20 vs 0.21; 3–9 uses 0.24 vs 0.13; ≥10 uses 0.20 vs 0.08), and Opus's verified proofs use more of the index's statements (80 vs 58 of ~1.2k shown).
  - **The rescues are causal:** a shown statement appears in 21 of 24 index rescues and 25 of 31 BM25 rescues (theorems the original round 1 failed).
  - **Opus often takes another route:** most used statements are *not* in the original proof's lemma set (index 50 of 80, BM25 31 of 58). So recall against the original proof is the wrong target: it misses what Opus can actually use.
  - BM25's statements share more identifiers with the theorem (Jaccard 0.21 vs 0.14): they show the API of the theorem's own objects.
  - Bottom line: the index-vs-BM25 gap is not significant (12 vs 21, p = 0.16). What is solid is that the pool matters (whole library ≫ region) and that the trained index is no better than BM25 downstream. **The right training signal is Opus's own uptake** (which shown statements end up in its verified proofs), not the original proofs' lemma lists. That is a genuine wake signal, but it is small: 168 used statements from 3 arms × 262 calls.
- Consequence for the blueprint baseline: `bpwake.retrieve` only offers earlier region files, while 58% of the needed lemmas are outside the region.

### 5.8 Fill re-check with fixed hole printing (`fill_v2.jsonl`, 44 holes on 42 sketches)
| module | holes filled | theorems completed |
|---|---|---|
| base prover | 3 | 2 |
| studied | 0 | 0 |
| base + whole proofs of files 1–14 (`fw`) | 0 | 0 |
| base + whole + 216 step pairs (`fh`) | 0 | 0 |
| studied + whole + step pairs (`fsh`) | 1 | 1 |
- Of the completions, only `eq_mul_of_integral_pairTheta` (base prover) is a real fill. `thetaLargeVanishes_of_equalRankThetaRatio_eq_zero` was closed by Lean's own library search: `fsh`'s whole hole proof is `by apply?`. Opus never tried that search at that point. (`exact?`/`apply?` are allowed in this run's checker; when they close a goal the proof is kernel-checked.)
- Sleeping the module on step pairs from the first half did not improve filling on the second half.
- **How routine are the holes? (09:50; `bpfill.py --arms portfolio`, `fill_portfolio.jsonl`):** a fixed portfolio of 23 Lean automation tactics (`simp_all`, `simp [*] at *`, `omega`, `linarith`, `nlinarith`, `positivity`, `norm_num`, `field_simp`, `ring_nf`, `tauto`, `decide`, `fun_prop`, `aesop`, `grind`, `exact?`, `continuity`, `measurability`, …) filled **0 of 53 holes**. Only 30 of the 53 printed hole statements elaborate on their own (`/tmp/pc/miss/holes_valid.py`); 0 of those 30 either. Opus's stuck points are not routine steps, so a module that owns "routine steps" (leap point 2) would not rescue these failures; the reused layer that matters here is library knowledge, not tactics.

### 5.9 Blueprint, final (det1 complete: 28 files, 549 theorems, 6 sleeps up to 277 proofs)
| | solved | solved where Opus failed |
|---|---|---|
| Opus (2 rounds) | 270 (49.2%) | – |
| base prover | 65 (11.8%) | 7 |
| slept prover | 49 (8.9%) | 3 |
| Opus + base / Opus + slept | 50.5% / 49.7% | |
- After the first sleep (484 theorems): base-only 20 vs slept-only 7 (sign test p = 0.019).
- **The damage is a small-data effect:** after sleeps 4–6 (183–277 proofs) it is 9 vs 7, about even. More data removes the harm but never makes the slept prover better than the base.
- det1s (studied arms) paused after 12 files: studied 11.7% vs base 16.5% on the same files, studied + sleep 12.1%. Studying 17.5k library proofs did not help in this region.

## 7. A different domain: wake–sleep into weights on a search problem (pilot, `patternboost/pb.py`, wsp `/scratch/pb`)
**Why this domain:** everything in the Lean library says a small module only adds to Opus if it learns from a source Opus cannot read or do in one call. The cleanest such source is high-volume verified search experience. PatternBoost (Charton, Ellenberg, Wagner, Williamson 2024) reports that alternating local search (wake) with a transformer trained on the best constructions so far (sleep) finds extremal objects local search alone misses. If weights can extend a search anywhere, it is here; and every object is checked exactly.

**Problem:** the most edges in a graph on N vertices with no 4-cycle (optimum known up to N = 40, OEIS A006855). Same number of local searches per generation in every arm (5,000 × 100 improvement rounds); every reported best graph is re-checked exactly.

| N (optimum) | plain local search | elite restarts, no weights | transformer seeds (wake–sleep) |
|---|---|---|---|
| 30 (85) | 85 once | 85, hundreds of times | (OOM) |
| 36 (110) | 104 | **110** (thousands of times by gen 19) | 103 after 8 gens |
| 40 (127) | 120 | **125** (plateau from gen ~11) | 119 after 5 gens |

- **The transformer seeds add nothing:** after local search, their graphs average exactly what empty seeds give (98.5 at N=36, 113.7 at N=40). Its loss (0.37 nats/bit) is barely below the marginal-density entropy (~0.44): it learned edge density, not structure.
- **The no-weights control is the bar:** "restart local search from damaged copies of the best graphs found" reaches the optimum at N = 36 and 125/127 at N = 40. The artifacts themselves (the graphs) carry the knowledge forward; weights must beat *that*, not plain search.
- **From the N = 40 elite plateau (125, gens 20–34):** elite continued reached 126 at gen 26; the hybrid (half elite seeds, half seeds from a transformer trained 5× longer on the top 2,000) reached 126 at gen 30, **from its elite half**. The model half averaged 113.7 after local search, the same as empty seeds.
- **Why the model fails (checked directly, `/scratch/pb/dbg.py`):** it memorizes (training loss down to 0.03 nats/bit) but its samples are not good graphs: every sample contains 4-cycles, the nearest stored top graph is 37–171 edges away, and greedy repair turns them into 102–109-edge graphs, worse than an empty start. Autoregressive bit-by-bit sampling compounds small errors, and the degree relabelling leaves many relabelled copies of the same graph, so there is little shared structure to learn.
- **Verdict:** on this problem, at this scale, wake–sleep into a small transformer added nothing; evolution from the stored artifacts did all the work. Making the model useful would need a real canonical form, an edge-list encoding and much more training, and it would still have to beat elite restarts (126/127). Stopped here.
