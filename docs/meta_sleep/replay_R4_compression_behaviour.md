# Replay R4: how Opus compresses Lean proofs, and what `library.md` changes (Frames c0 vs text)

## 1. Surprises
- **Text memory won on Frames after tying on Bessel.** Bessel (12 files, effectively unlimited checks because of the `rcx` counter bug) ended at text 0.714 vs c0 0.719, a tie, which looked like Step 0's "≤30% headroom, memory doesn't help at file scale". Frames (22 files, 4 checks per file) then gave **0.666 vs 0.773, with text winning 21/22 files**. At the time this led to H12 ("notes about what failed save trials").
- **The memory makes Opus fail more checks, not fewer.** frames1: 1.55 rejected checks per file for text vs 1.36 for c0 (rejection rate 0.40 vs 0.35). The first check passed in 3/22 text sessions vs 6/22 c0 sessions. frames2 is starker: rejection rate 0.50 vs 0.23, first check passing 1/9 vs 7/16. This contradicts H12's stated mechanism.
- **The level of automation is identical across arms.** In the final files (orig → c0 → text), counts of `simp` (812/781/776), `grind` (32/30/34), `fun_prop` (264/246/255) and the linarith/positivity/lia/gcongr family (471/453/456) are flat. The difference lies elsewhere: `have` 1493/1159/**791**, `show` 10/64/**190**, local `notation` 0/42/**99**, and surviving helper theorems 297/209/**149**.
- **Text sessions write less code but think more.** Per file: 25k vs 46k chars written, 286k vs 206k thinking tokens (+39%), $10.50 vs $7.86.
- **The library's top note is false.** frames1text `library.md` line 4 says "Biggest win by far: delete module doc `/-! -/`, all docstrings … and comments." The score strips every `/- … -/` and `--` comment (`subtree.size` → `flatten.strip_comments`), so deleting docs is worth exactly 0. frames2text says the same ("Typical yield: stripping docs ~60% of file"). The effect appears anyway.
- **Each run's library invented a different process trick, with the same result.** frames1text converged on "check 1 = full rewrite"; frames2text on "**BEST TRICK: trial copies**" (frames2 `library.md` l.185). On the same 10 files they reach 0.715 vs 0.731.

## 2. Dead ends and why they died
- **Bessel text vs c0 (tie).** Stated reason: "each file fits in context" (research-log "RH pilot FINAL"). *Untested alternatives:* (a) checks were unbounded (budget bug), so a cautious c0 could iterate freely; (b) the Bessel library is mostly checker rules and names ("patterns PASSED" ≈1% of its characters by section).
- **DREAM over Opus's finished proofs (0 chars saved).** Stated reason: Opus's proofs are already tighter than a 7B prover can produce. The skills-sleep result (24/48 proofs shortened) later showed the sleep *data* was the problem.
- **Retrieval memories for compression (H5, H6).** Stated reason: compression is restructuring, and 0 new development lemmas were introduced. This is consistent with my lemma-knowledge measurement (§6): ~1.5 extra library-listed names per file.
- **H12 replication on Bessel at budget 4.** Stopped at 7/12 files (c0 96,896 vs text 96,177 of 119,432, ≈ no effect) "to free Lean slots" (13:15 entry). It died for logistical reasons, not on evidence.

## 3. Akash's steers
- "you're making a lot of claims… write all those hypotheses" → the H1–H13 ledger, followed and updated in place.
- "C-sleep must **apply the method Opus developed** … not a fine-tuning recipe I design myself" (course correction, 2026-12-24) → C-sleep v2, skills sleep and online sleep all use `final_combined`. Followed.
- "a lot more thinking has to be done by Opus" → Exp E (H11). Followed.
- "show that once the context reaches a point where it can't fit all this memory, this really helps." → `--libcap 8000` (frames3cap, capskill, rag, ragskill). **Behavioural caveat:** in frames1text, Opus read the *entire* library in 22/22 sessions (1.9 Reads/file). Once the file passed ~720 lines, the Read tool truncated it and Opus paged the tail (6 of the last 8 sessions). The overflow regime was never reached naturally; the cap simulates it by truncation.
- "use minic for heavy gpu and cpu works" → remote Lean. Followed.

## 4. Threads raised and dropped
- "The best pipeline is probably full-view inlining *then* per-file compression (untested)" (RH pilot c0 DONE entry; H10 / Exp D "open"). Never run, even though §6 shows the text arm's edge *is* inlining helpers.
- "Train the memory on the compression relation itself: mine Opus's successful edits … (proof chunk → replacing lemma or tactic) pairs. Contrastive, same Exp E pipeline." (H5-proper entry). The work went generative (skills sleep) instead.
- "Test where text search *structurally* fails … Frames (505k characters) is the place" (same entry). Not run.
- "cycle 2 of the recipe on more Opus edits (frames2, bessel4) once those runs finish" (11:10 entry). Superseded by online sleep.
- Step 0's "Expand, then compress beats compress the original (n=1 run per cell)" was never replicated.
- The frames1text Depth and FiniteShells reruns saw the *final* library; this was flagged but never corrected. FiniteShells is the largest text gain (text/c0 0.684).

## 5. Recurring process failures
- **Budget accounting (3×).** Step 0 `pcx` counted 2 files per check. RH `rcx` enforced nothing; Opus found it ("CORRECTION: the '[checks used: 1/6]' counter is BUGGY", Bessel `library.md` l.17). After the reboot, a stale `.checks` gave frames3cap's Lengths 3 checks instead of 4.
- **Infrastructure eats checks.** File-table exhaustion destroyed whole chunks (frames1 Depth and FiniteShells, frames2text Lengths, expBask) and also single checks *inside* sessions (frames1c0 RealBandLimits check 3; frames1text has 3 infra rejections vs c0's 1). The library records "Budget for losing 2 checks" (l.702).
- **The 128k output-token cap** crashed pilot1text SobolevBound and OpenCellBound and frames1text FiniteShells ("Output-token limit hit 3 times in a row while I was only THINKING", l.698). The text arm thinks more, so it hits the cap more. The library's workaround: write the file in chunks with `-- PART2` markers (l.298, l.504).
- **Mis-measurement by the agent.** Opus counts with `tr -d ' \n\t' | wc -m`, which includes comments, so its self-reports are inflated. c0 Densities reported "46,432 to roughly 24,000"; the score went 22,183 → 19,371. The library header "Densities 34.1k → 14.9k" corresponds to a scored 22,183 → 14,884. The brief says only "Score: non-whitespace characters".
- **The budget is not comparable across runs.** frames1 checks took 0.5–3 min. frames2 checks took 10–24 min and were backgrounded, with `ScheduleWakeup` polling and notes drafted mid-check. frames2text's trial copies test 3–7 variants per check. Its in-session subtree sizes exceed the accepted-state arithmetic by +3k to +21k from file 6 on, because the copies inflate them.
- **Single seed, and a smaller replication.** frames2 (10 files done at 16:42) gives c0 0.792 vs text 0.731 (7/10); frames1 on the same files gave 0.816 vs 0.715. The gap is 6.1 vs 10.1 points. frames2text BesselVector shows no gain (0.650 vs c0 0.644), while frames1's was the second-largest gain (0.605 vs 0.792).
- **Recorded lessons don't stop repeats.** The `replace_all` trailing-space trap is logged 6 times (library l.114, 300, 348, 743, 792, 929), including one session that wrote "I made the trailing-space mistake my library warns about" (BesselVector). Parse/indentation traps are logged 5+ times (l.111, 345, 560, 861, 956).

## 6. Cross-cutting patterns: where the text memory's gain comes from
Data: 22+22 frames1 sessions, 16 frames2c0 and 9–10 frames2text sessions, parsed from the stream-json transcripts (`runs/proofcomp_rh/*/frames/chunk_*.jsonl`); final sources in `final_src.tar.gz`. **First-draft cut** = (subtree size before the session − size at check 1, passing or not) / file size.

**(a) Ambition: the dominant factor, quantified.**
- Average first-draft cut in frames1: **c0 15.5%, text 29.3%**; final cut 22.7% vs 33.4%. Text gets 88% of its final saving at check 1, c0 68%. *After* check 1, c0 gains more (7.2 vs 4.1 points); it catches up, but not enough.
- By file block, c0's first-draft cut is flat (15.5/16.4/13.0/16.4%). Text jumps from **20.5%** (files 1–6) to **31–34%** (files 7–22). That is just after the library first records that a full rewrite converges: "The first full rewrite passed as-is" (Correlations, l.162); "Check 1 was a full rewrite and had only 2 failing spots" (QuadricPlancherel, l.254).
- Per file, the difference in first-draft cut predicts the difference in final cut: **r = 0.90** (text vs c0), and **r = 0.86 between the two c0 seeds** (16 files). Pooled over 60 sessions, final ≈ 0.083 + 0.86 × first-draft (r = 0.92). When c0 happens to be ambitious it matches text. RealBandLimits: c0 first draft 26% vs text 21%, final 0.690 vs 0.689. frames2c0 FiniteShells: first draft 26% (vs 8% in frames1c0), final 0.658 (vs 0.812).
- **Stated policy:** caution language ("only 4 checks", "low-risk", "conservative") appears in 14/22 c0 sessions vs 9/22 text sessions; full-rewrite language ("full rewrite", "in chunks", "from scratch") in 2/22 vs 14/22 (regex counts). c0 TopCorrelation: "Only 4 checks … I'm stripping comments and docstrings, shortening helper names, and inlining only a few things" (12% first draft, final 0.737). text TopCorrelation: "Writing the rewrite in chunks … inlined all other single-use helpers" (41% first draft, final 0.554). The library supplies the template: "check 1 = full rewrite (inline all non-fixed helpers …) then spend checks only on the errors" (l.878, l.948).

**(b) What is transformed: the helper layer, i.e. cross-declaration restructuring.**
- The frames1 gap (53,947 chars) decomposes into:
  - non-fixed helper theorems **−63,811** (statements −12,824, proofs −50,987);
  - fixed-theorem proofs **+8,715** (they absorb the inlined helpers);
  - other +1,301 (notations).
- Fixed statements are identical (46.7k in both). Surviving helpers: 297 → 209 (c0) → 149 (text).
- On the H13-lite slice (files 12–22) the helper layer is **119% of the 32,549 gap**. That directly supports the "~84% cross-declaration" attribution, which had been inferred by subtraction.
- The 7B prover's 5,159 saved on c0's output went 62% to helpers and 38% to fixed proofs. Its edits are local idioms: drop the `obtain … :` ascription, `have` → `show … by`, short hypothesis names, `_`. It never deletes a lemma.
- Densities (both seeds: c0 0.873/0.778 vs text 0.671/0.666): both arms hit the same `fun_prop` AEMeasurable error at check 1. c0 *renamed* the helper `integral_weight_mul_floorForm_succ` → `iW` and spent checks 2–4 on 18 `replace_all` renames. text inlined it into its only caller and collapsed "long chains of named helper steps" in check 1 (first draft 31.5% vs 8.4%).

**(c) Transmitted transformation know-how: real but secondary.**
- **Hygiene-free local notation.** First noted at BesselVector, file 10 ("BIG WIN", l.402). text then used it in 9 of the 13 later sessions (0 before); c0 found it independently only in files 18–20. Gains alone: "about 2.7k saved" (l.607).
- The `rw [show T by tac]` idiom: `show` 64 → 190.

**(d) Process and checker know-how: saves turns and rule errors, not checks.**
- Checker-rule rejections ("statement changed", "definition changed", "missing target"): 10 of 30 c0 rejections vs **4 of 34** for text. c0 Levels failed check 1 on a fixed instance body, a rule the text library states (l.58).
- Compile-error rejections rose: 27 vs 19, more of them multi-error.
- Permission denials: 4.8 vs 2.3 per file.

**(e) Lemma knowledge: small.**
- New long identifiers (vs orig) in final files that appear in the library *as read at session start*: text 75 of 192, c0 42 of 128. The excess is ~1.5 names per file.
- The lemma catalogue is 26% of the library's characters; I found no visible citation of it.

**(f) Saturation.** text/c0 per block: 0.930 (files 1–6), 0.840, 0.823, 0.861 (files 17–22). The library went from 296 lines (file 7) to 914 (file 22) with no further gain.

Caveat: thinking is redacted in transcripts, so "what Opus used" is inferred from actions and outputs.

## 7. Insights the agents had that the main line did not adopt
- **"SCORE IGNORES COMMENTS/DOCSTRINGS (deleting ~25k chars of docs changed subtree size by 0). Only code golf counts."** (Bessel `library.md` l.19). This never reached the brief or the Frames runs, whose libraries assert the opposite.
- **Speculative multi-variant checks.** Bessel: "failing test `example`s still reports errors per line. Use it to try several variants in one check" (l.15). frames2text: "trial copies … one check tests 3–7 alternatives at once" (l.185). Both quietly enlarge the effective budget, which undermines the scarcity premise of H12 and of budget-4 comparisons.
- "send the FIRST check as early as possible; infra failures eat checks" (frames1text l.692). Infrastructure loss is a budget confound.
- Step 0 agents (`~/agent-ws/pc-full1-*/notes.md`): Opus "turned the dependency around" (Euler: `convs_eq_sum` from Mathlib's `determinant`) and re-created none of the deleted helpers. "The checker compares statements textually" (TotalVariation), which is the same rule that costs c0 checks on Frames.

## 8. Tensions and contradictions
- **H12's mechanism ("notes about what failed save trials") vs the data.** Text has more failed checks, and recorded traps recur. The effect runs through *risk tolerance*. Yet the Bessel budget-4 run (7/12 files, past the file-7 point where the Frames effect appears) showed ≈ no effect. Scarcity plus memory is not sufficient; this is unreconciled.
- **"Advantage grows with files"** (02:30 interim) vs the final plateau after file 7.
- **"Skills memory of ~200 patterns"** (10:15 entry, prediction 8: the cap keeps "most-used patterns") vs the behavioural signature: the gain tracks one workflow policy plus helper inlining. Pattern-level idioms and the lemma catalogue contribute little. Whether an 8k cap keeps the policy line is the open question.
- **H13-lite's 15.8% "gap closed"** comes from a prover that works mostly on helpers the text arm deletes outright, so the two act on the same characters by different operations.
- **c0 is noisier than text.** Per-file seed-to-seed SD is 0.077 for c0 vs 0.026 for text, and the replication gap is 60% of the original. Single-file comparisons such as BesselVector flip sign across seeds.
- **The libraries are wrong in places** (docstrings) yet carry the effect; their headline numbers are inflated by comments.

## 9. The 3 things a researcher starting fresh most needs to know
1. **The text-memory gain is a policy shift in ambition, not error avoidance or lemma recall.** With notes, Opus's first draft is a full rewrite: it cuts 29% vs 15.5% at check 1 and inlines or deletes single-use helpers (149 vs 209 survive; the helper layer accounts for 118–119% of the gap). Across 60 sessions, final ≈ 0.08 + 0.86 × first-draft cut, and c0 matches text whenever it happens to be bold. Failed checks *increase* (0.40 vs 0.35; 0.50 vs 0.23).
2. **Libraries are idiosyncratic, partly false and saturating.** Each run invents its own process trick (full rewrite, trial copies). Both Frames libraries believe deleting docstrings is the big win; the score ignores comments. Gains plateau after ~7 files (~30k chars), and Opus reads the whole 116k-char library every session, so "overflow" has only ever been simulated.
3. **The measurement apparatus is porous.** "4 checks" means different things in frames1 (0.5–3 min) and frames2 (10–24 min, backgrounded, trial copies testing 3–7 variants). Infrastructure failures and the 128k output-token cap eat checks. Opus's self-reported sizes include comments. frames1 is one seed; the replication shows 60% of the effect, and c0 per-file noise (SD 0.077) is about as large as many per-file gains.
