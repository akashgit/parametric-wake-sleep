# Replay R2: the proof-compression phase (research-log.md L782–1339, RESUME.md, predictions.md)

`RL:n` means docs/research-log.md line n, `RES:n` means docs/RESUME.md line n, and `PRED#n` means predictions.md row n. Items tagged **[my check]** come from read-only inspection of agent workspaces and code. They are not in the log.

## 1. Surprises
- **Mathlib Step 0 needed no memory.** The stated risk was "the text library may win at Step 0" (RL:798). Actually Opus reached 0.34–0.67× of the *Mathlib original*, and chunked no-memory C0 came within 8–30% of whole-file C-full (RL:845–851). Reading: ≤30% headroom, so pivot to RH.
- **Redundancy helped.** golf(flat) beat golf(orig) by 22–25% on 3/3 files (Euler 3,413 vs 4,366; Sturm 4,514 vs 6,033; HittingTime 5,898 vs 7,895; n=1, RL:847).
- **No abstraction was recovered.** None of the 10 deleted Euler helpers was re-created; the gains came from `grind`/`simp` (RL:848–850). The phase's motivation had been "proofs get shorter through **abstraction**" (RL:783).
- **RH compresses far less per chunk**: −7–15%, vs 2–10× on Mathlib (RL:899–901).
- **The "upper bound" lost.** C-full was designed as the upper bound (RL:821). On Bessel, full scored 0.79 vs c0 0.72 (RL:918). The full agent spent its effort inlining ~25 single-use helpers.
- **Sleep changes style, not capability.** Slept 7B: passing/orig length 14.7× → 1.0×, solves 3/53 → 3/53 (RL:958). 32B is flat too (RL:1051–1060). Reading at the time: the memory model's ability is the bottleneck.
- **Bessel text memory tied**: 0.714 vs 0.719 (RL:972), against the prediction that sleep helps "once the library outgrows" context (RL:908).
- **H4 failed, then Exp E reversed it.** Generative recognition: 0.101 vs BM25 0.405 (RL:1005). Opus's contrastive memory on the hidden test: 0.546 model-only, 0.560 hybrid. Base and generatively slept embeddings were identical (.228 vs .235; RL:1083–1091).
- **DREAM with the facts-slept prover saved 0 characters** (RL:1010).
- **H5 proper failed.** Predicted: if usage matters, `expBboth2` < 0.637 (RL:1111). Actual **0.641**; memory alone 0.656, old memory 0.661, none 0.675; 0 new development lemmas in any arm (RL:1138–1165).
- **Frames text memory won**: 0.666 vs 0.773, 21/22 files (RL:1192), right after the Bessel tie. H12 (memory matters when checks are scarce) was posited after the fact (RL:1033).
- **Skills sleep worked where facts sleep did not**: base 1/48 → 24/48 proofs shortened, 1,846 characters (4.7%; RL:1222). "The recipe was never the problem; the sleep data was" (RL:1238). grad ≈ comb (1,757 vs 1,846); three rounds compound to 2,773 (ratio 0.953, RL:1260).
- **H12 on Bessel at budget 4 (partial, 7/12 files)**: 96,896 vs 96,177, i.e. ≈ no effect (RL:1286). Scarcity alone is not sufficient.
- **H13-lite**: the prediction was 12–18%; actual 15.8%. But the prediction was written *after* round 1 (9.9%) was known (PRED#7).

## 2. Dead ends and why they died
- **Mathlib benchmark** (RL:852–860).
  - Stated reason: ≤30% headroom, because automation re-derives the helpers locally.
  - *Untested alternative:* unmatched budgets. C-full effectively had 20 checks total (`pcx` bug, RL:910); C0 got 6 per declaration, i.e. 12 (Frullani), 24 (Sturm), 66 (Euler), 84 (TotalVariation), 150 (HittingTime) [my check, chunk counts in `~/agent-ws/pc-c0-*`]. "≤30%" is not compute-matched.
- **Whole-subtree view** (RL:918–920).
  - Stated reason: per-file sessions spend their effort tightening proofs.
  - *Alternative:* compute asymmetry. One agent with ~25 real checks covered 12 files, against 12 sessions with **unbounded** checks (the `rcx` bug).
- **Generative sleep on finished proofs** (C-sleep step 1, v2, 32B).
  - Stated reason: capability; later reinterpreted as the data (RL:1238).
  - Never tested: 8k-context truncation, and the eval choice (full proofs, k=4).
- **H4.** Stated reason: lexical overlap makes BM25 strong (RL:1003). Exp E showed the formulation was at fault.
- **H5, retrieval memory.**
  - Stated reasons: the wrong relation; Opus already has grep; retrieval is not the bottleneck (RL:1155–1157).
  - *Alternatives:* one seed, 4 files, 0.8% differences against 0.5% noise; the brief's "56% vs 40%" shapes Opus's trust; the memory learned usage in *original* proofs while the start state is Opus-compressed; candidates restricted to the import closure.
- **DREAM on the facts-slept prover.** Stated reason: "Opus's proofs are already tighter". Partly overturned: the skills prover later saved 53 characters on the same output.
- **Bessel text memory.**
  - Stated reason: each file fits in context.
  - The alternative raised in the log (unlimited checks, which became H12) was then weakened by the Bessel budget-4 null. Series length (12 files) remains untested.

## 3. Akash's steers
- **Plan of record**: "Best strategy picked: self-verified gradient sleep + closed-form projection… Next: use it for the proof-compression goal" (RL:780). Followed, but the projection's contribution never showed in proofs (grad ≈ comb, RL:1255; H9 untestable).
- **"C-sleep must apply the method Opus developed… It must not be a fine-tuning recipe I design myself."** (RL:940). Followed from v2 on.
- **"you're making a lot of claims… write all those hypotheses"** (RL:975). Produced the H1–H13 ledger; predictions.md first used Dec 25 (rows 1–6 empty).
- **"a lot more thinking has to be done by Opus"** (RL:1022). Led to Exp E, the only weights-beat-text result.
- **"show that once the context reaches a point where it can't fit all this memory, this really helps."** (RL:1264)
  - Led to H13. The request is framed as a confirmation. The agent hedged by adding a BM25 `rag` arm and predicting "capskill ≈ rag, within noise" (RL:1324; PRED#8b).
  - Overflow is **simulated** with an 8k cap. The natural library (116k characters) still fits in context.
- **"use minic for heavy gpu and cpu works…"** (RL:1294), plus "Manage workloads without asking. Watch minicloud storage" (RES:16)
  - All Lean work moved to wsp (16 slots), with parity verified.

## 4. Threads raised and dropped
- "The best pipeline is probably full-view inlining *then* per-file compression (untested)" (RL:920). This is H10/Exp D, still "open" (RL:988).
- "Weights may add **latent composition**" (RL:783). Never tested.
- Step 2: "compare with the 300k-line distillation of the same region" (RL:793). The reference compact/readable ratio is ≈1/2.8–1/4 (RL:877). It was never compared with 0.666 or 0.714.
- Prior work: DreamCoder, LILO, Lean lemma extraction (RL:797). The positioning was never done.
- Never-run benchmark variants (RL:858–860): keep only helpers "that `grind` can't prove in place"; "Synthetic: a family of theorems sharing a hard lemma".
- The large `New.Spanning` task (91 files, 1.83M characters; RL:886) was built, then dropped for throughput (RL:902). It was not revisited after remote Lean provided 16 slots.
- Key control: "text lemma library plus retrieval. Weights must beat this" (RL:789). It became `frames3rag` over Opus's notes, not over a lemma library.
- "Train the memory on the compression relation itself… Contrastive, same Exp E pipeline" (RL:1160). A *generative* skills sleep was run instead.
- "Test where text search structurally fails… Frames" (RL:1161). The Exp E memory was never run on Frames.
- H9 is "untestable so far" (RL:987). The skills model was never evaluated on general Lean.
- Dream round 4 was stopped at +79 (RL:1285); the fixed point was never reached.
- Bessel budget-4 was stopped at 7/12 files (RL:1286). The frames2 replication is in flight (RES:73) with no result in this slice.
- The Exp E agent's "Not tried" list (`~/agent-ws/eagent-opus-1/report.md` §6): Goedel backbone; bi-encoder without file paths; co-usage graph expansion; "test-time consolidation of new files' statements".
- The pilot1full agent prepared a second notation batch that "would have saved roughly 2k more characters". It was reverted without being checked (`ws/notes.md` §4).

## 5. Recurring process failures
- **Budget-accounting bugs (4):** `pcx` gave 20 checks, not 40 (RL:910); `rcx` enforced nothing (RL:911; Opus found it itself, RL:960); a resumed chunk inherited stale `.checks`, so frames3cap's Lengths got 3 (RL:1298); pilot1full's marker files inflated its count to "43+" (its notes: "25 checks actually ran").
- **Infrastructure eating trials:** `api_retry` stalls (RL:917); the 128k output-token crash (RL:921, 970); "Too many open files in system" (RL:1048, 1186); the reboot; `pgrep` self-match causing duplicate c1 training; the capskill crash, chunk finished by hand and flagged `recovered` (RL:1299); online clean-up measured against base, not the cycle start (caught before cycle 2, RL:1301). Inside sessions [my check, `library.md`]: a Bash timeout killed a 10-minute `rcx check`; an Edit plus check in one turn wasted a check; FiniteShells lost checks 1–3 to infrastructure.
- **Asymmetric reruns:**
  - the text-arm reruns (pilot SobolevBound and OpenCellBound; Frames Depth and FiniteShells) saw the **final** library (RL:970, 1186);
  - the concurrent Frames runs restarted at different times (RL:1032).
- **Single-seed claims everywhere:** Step 0 n=1, called "consistent" (RL:847); Frames one seed; Exp B one seed per arm. Noise: ±15% per file, 0.5% on totals (RL:1070), ≈6% on one file (RL:1014). Exp E's hidden test is 39 goals; the agent's SE ≈0.025 was at 288.
- **Off-strategy design:** the step-1 recipe was designed by the agent (RL:940); 32B used `--mlp-in-only` (RL:992).
- **A softball prediction:** PRED#7 was written after round 1 was known.
- **A false belief carried in memory** [my check]:
  - Frames `library.md` line 4 says "Biggest win by far: delete module doc… all docstrings… and comments".
  - But `subtree.size` strips comments (`flatten.strip_comments`).
  - Opus counts with `tr -d ' \n\t' | wc -m`, which includes comments. So the library records Lengths as "26.7k -> 11.6k", while the checker's `size0` → `size1` is 14,359 → 11,565.
  - Every "before" size in the library is inflated.

## 6. Cross-cutting patterns
- **"The bottleneck was X, not Y", six times**, each after a negative: automation not abstraction (Step 0); statement overhead not abstraction (RH full); capability not consolidation (C-sleep); formulation not weights/size (Exp E); restructuring not retrieval (H5); data not recipe (skills).
- **Compression means removal.** Step 0 re-created 0/10 helpers; RH full inlined ~25 single-use helpers; Exp B dropped ~60 development lemmas and introduced 0; the skills prover inlines `have`s, shortens names, drops binder types (RL:1229–1233). New helpers are only Opus's own (Q1…Q15).
- **Much "compression" is surface-level under a character metric**, never quantified in the log: 2–3-character renames, `theorem`→`lemma`, hygiene-free notations ("BIG WIN", ~2.7k on Gains; −1,080 in pilot full).
- **Style transmits, capability does not** (7B, 32B, step 1).
- **Weak helpers find slack only where Opus did not**: skills prover 1,846 on originals vs 53 on Opus output; 3,228 on c0 output vs 830 on text output.
- **Opus prefers grep**: with both tools, 7 `mem ask` vs 36–42 `lib search` (RL:1143).
- **Clean-up retention is stable and harmless.** Wake/general energy kept: facts 96/62, v2 85/43, 32B 86/41, H4 97/62, skills 92/54. It never cost skill and never showed protection.
- **Memory value tracks series length.** Bessel (12 files) tied at both budgets; on Frames (22 files) text/c0 goes 0.881 (files 1–11) → 0.846 (12–22).

## 7. Insights the agents had that the main line did not adopt
- **Exp E agent** (report.md):
  - "Being able to *generate* a name and being able to *recognise* the right lemma are different capabilities."
  - "BM25 is optional": model-only scored 0.631 vs hybrid 0.626 on val; adding BM25 changes R@10 by −0.001 (CI [−0.022, +0.019]).
  - "test-time consolidation of new files' statements" is a natural online sleep for an index, and it was never explored.
  - It ignored the facts recipe it was given (RL:1019). The main line still runs `final_combined` for every later sleep.
- **Frames `library.md` process notes:**
  - "Output-token limit hit 3 times in a row while I was only THINKING… Write chunk 1 right after reading."
  - "send the FIRST check as early as possible; infra failures eat checks… Budget for losing 2 checks."
  - "NEVER put `rcx check` in the same turn as an Edit."
  - The log treats the 128k crash as infrastructure and handles it with a retry-once in the driver (rhrun.py:258). None of these workarounds is in the c0 brief, so the text arm alone gets harness know-how.
- **pilot1full agent:** inline a helper only when "its single use site already spells out the expected type". Lemmas used in `rw`/`grw` with long statements were kept. This is an explicit cost model for inlining that was never turned into a heuristic.
- **Step 0 agents:**
  - "Unneeded generality": specialise a helper to the only case that is used (TotalVariation).
  - The checker accepted a changed implicit-argument order (HittingTime), a looseness in the checker that was not followed up.

## 8. Tensions and contradictions
- **Headroom.** Step 0 defined headroom as C-full − C0 (≤30%). In RH full scores worse than c0, so that quantity is negative, yet text beats c0 by 14% on Frames. "Headroom" was never redefined.
- **H12 vs the Bessel budget-4 null** (RL:1286).
- **H1 vs Frames.** H1 says memory helps only beyond context. The Frames library (116k characters) fits in context and produced the largest effect.
- **"No retrieval" vs grep's −5.6% on 3/4 files.** The explanation "checking exact statements" (RL:1172) is untested.
- **H13-lite "acts where the library would have"** (10/10 files, r=0.6). This is equally predicted by "looser code gives any golfer more slack". There was no slack-matched control.
- **The recipe** was carried forward as "the strategy" (RL:775). Yet grad ≈ comb everywhere, and Exp E won without it.
- **Retrieval results conflict**: H4 (weights lose, 0.10), H11 (weights win, 0.56), H5 (it doesn't matter).
- **Check count**: "43+" (RL:911) vs 25 real checks.
- **Notation propagation** [my check: `grep 'local notation'` over `~/agent-ws/rh-*/state`]. Files using notation: Frames text 10/22 (99 lines) vs c0 3/22 (42); Bessel pilot c0 7/12 (96) vs text 1/12 (1). In each pair the heavier user won (Frames text) or tied (Bessel c0). This fits an untested reading of the text-memory win as propagation of metric tricks and harness workarounds, not proof skill.

## 9. The 3 things a researcher starting fresh most needs to know
1. **Compression here is removal, not retrieval or abstraction.**
   - Under the non-whitespace-character metric it means inlining single-use helpers, automation, local golf, renames and notation. Exp B introduced 0 development lemmas; Step 0 re-created 0/10 helpers.
   - Memory of *how* helped: the Frames library scored 0.666 vs 0.773, 21/22 files, one seed.
   - Memory of *which lemma* did not: H5 stayed flat even with a retriever at 0.56 vs 0.405.
   - How much of the "how" is metric and harness tricks is unmeasured.
2. **Weights: what gets slept matters more than the recipe.**
   - The facts recipe transmits style, not capability: 3/53 at both 7B and 32B.
   - The training *data and objective* are what moved results: (before → after) edits gave 24/48 proofs shortened (base 1/48); contrastive usage training gave R@10 0.56.
   - No weight memory has yet improved Opus's end result. As a stand-alone pass the skills prover recovers ~16% of the text-memory gap. The H13 2×2 is in flight, and PRED#8–9 predict ≈ no difference.
3. **Audit every comparison before believing it.**
   - Check for budget symmetry, reruns that saw extra information, and noise (±15% per file, single seeds).
   - There were four budget-counter bugs, and the "upper bounds" were not compute-matched.
   - The overflow regime Akash asked about has never occurred naturally. The 1.83M-character `New.Spanning` task is the untried real test.
