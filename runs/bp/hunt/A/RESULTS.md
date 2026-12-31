# Track A results: mining our own library for steps beyond Opus that only the trained prover proves (31 Dec 2026)

STATUS: FINAL (written 06:05 EST; every screen is complete except the last ~19 items of widening 2's second pass, whose count is
updated at the end of this file's funnel table when they finish).

## In one paragraph
We searched everything the project already had (2,133 candidate steps and pieces from the clean practice rounds and the v2/v3 trees)
for a lemma that (1) Opus cannot prove in 8 attempts with Lean feedback, (2) Opus cannot prove even with the plan it belongs to shown
in its context, (3) the untrained prover cannot prove with many fresh samples while the trained prover can, and (4) whose proof passes
the strict check. **One item meets all four at the step level** (con1 `heckeAction_mul_norm_mul_eq_zero_step2_step1`: Opus 0/24 in
three conversations, untrained 0/512, trained 24/128 fresh, strict check passes). It is a one-line extensionality fact that the
trained prover gets by a learned search idiom (reduce, then library search), and Opus came close in its 16th attempt. Every other item
that reached Opus (84 more) was proved by Opus, 69 of them at the first attempt. No whole theorem was assembled: item 1's theorem
needs a sub-step that neither Opus nor any prover proves.

## Definitions (fixed before the hunt, HANDOFF §0.1)
(1) Opus alone fails >= 8 attempts with Lean feedback (`bpwake.opus_task`, high effort, stops at the first success), same context as
the prover (file prefix + lemma list + earlier pieces; Opus keeps the last 30,000 characters, the prover the last 8,000), and at least
the protocol's Opus tokens; (2) at the step level a ladder (or sub-ladder) step is itself a piece of the plan, so (2) is (1) with the
plan shown in the context; (3) the untrained prover (DeepSeek-Prover-V2-7B as downloaded) fails with at least as many fresh samples as
the trained prover used, same prompt, and a fresh trained re-run proves it; (4) strict check: the proof compiles after the REAL file
prefix plus its stated dependencies, statement unchanged, no banned token, `#print axioms` standard only.
Sampling for every prover arm: temperature 1.0, top_p 0.95, max 6,000 tokens, the stored practice prompt (identical for both arms).
Every distinct candidate is Lean-checked (bpwake.check: batch, passing ones confirmed alone). Screens are "stop-first" (sample in
waves of 64, stop at the first wave with a confirmed pass), so a screen's pass count is a lower bound; a 0/256 means all 256 samples
were generated and every distinct candidate failed. Confirmation runs (fresh_*) check every sample, no early stop.
Selection is post hoc (one item out of 85 Opus screens), so every confirmation number below is a fresh measurement.

## Confirmed item 1 (step level)

**con1 `heckeAction_mul_norm_mul_eq_zero_step2_step1`** (`New/Congruences/FirstOrder/TiedTraces.lean`): sub-ladder step 1 of ladder
step 2 of `heckeAction_mul_norm_mul_eq_zero` (that theorem is t40 of the definitive 38: Opus failed it with 8 attempts).

```lean
lemma heckeAction_mul_norm_mul_eq_zero_step2_step1 (hQ : ∀ j : J, D.IsOffLevel ![] (Q.place j))
    (T : D.integralEnd Q.place)
    (hT : ∀ (x : D.Eigensystem Q.place) (z : D.formsOfLevel Q.place),
      (z : V.forms κ) ∈ (x : Isotypic V κ).val → T.val z = 0) :
    T = 0
```
In words: an operator `T` in the integral endomorphisms that kills the forms of every eigensystem is 0.

| measurement | result |
|---|---|
| Opus alone, conversation 1 (the screen; 8 attempts, Lean feedback, same context; con1 has no lemma list) | **fails 8/8**; 687,192 context tokens (incl. cached) + 140,871 output; $4.02 |
| Opus alone, conversation 2 (fresh confirmation, new conversation, 8 attempts) | **fails 8/8**; 558,890 + 136,526 tokens; $3.81 |
| Opus with the plan in its context, conversation 3 (criterion 2 made explicit): all 7 sub-step statements of step 2 and Opus's own assembly of step 2 from them, as a comment before the lemma | **fails 8/8**; 832,925 + 179,529 tokens; $4.89. It used `Subtype.ext` in all 8 attempts and `exact?` in 4, never found `formEnd_ext`, and tried to prove it from the eigenspace decomposition (heartbeat timeouts) |
| Opus total | 24 attempts in 3 conversations, 0 successes, 2.08M context + 0.46M output tokens, $12.72. All 24 attempts are real answers (non-empty proof, output tokens > 0, a Lean error each); none was a killed or empty call |
| Opus tokens against the protocol's | Opus alone used 1.25M context + 277k output tokens (16 attempts, $7.83). The protocol's Opus spend on this piece: one ladder call + one sub-ladder call, about 63k tokens, about $0.52 (mean per-call usage from the ledger). Criterion 1's token condition holds by a factor of ~20 |
| Untrained prover, same prompt | **0/256 screen + 0/256 fresh = 0/512** (220 + 231 distinct candidates, every one checked) |
| Trained prover bpc3 (the checkpoint that first proved it: clean round 3, 2/16; never trained on this step) | **fresh 24/128** |
| Lineage and seed check, fresh 128 each, same prompt | bpc2 (after 2 rounds of practice): 3/128; bpc3 (3 rounds): 24/128; bpc3s1 (bpc3's data, another training seed): 1/128. Every trained version proves it and the untrained never does (0/512), but the rate depends strongly on the training run (24/128 vs 1/128 for two seeds on the same data) |
| Strict check (real file prefix + stated dependency `..._step1` filled with its proof; `#print axioms`) | **PASS**, axioms `propext, Classical.choice, Quot.sound`, for the stored proof, all 4 fresh distinct proofs and the explicit term below. (The development's own file has 2 pre-existing compile errors at lines 538/568 of the real prefix in this Lean version; the item does not depend on them: no `sorryAx`.) |

What the trained prover does: every passing proof is `apply Subtype.ext` followed by `apply?` (Mathlib's library search), which finds
`formEnd_ext hT`, a lemma of the development that appears in neither the prover's nor Opus's prompt. The explicit proof
`by apply Subtype.ext; exact formEnd_ext hT` also passes the strict check. The untrained prover's samples call a non-existent
`D.integralEnd_ext`. bpc3's training data (its own verified proofs from rounds 0-2, 3,103 examples) contains 140 proofs with `apply?` and
484 with `exact?`, none with `Subtype.ext` followed by `apply?`: practice taught the prover a search idiom (reduce, then library search),
and it transferred to this unseen step. The mechanism is modest: the step is a one-line extensionality fact once the lemma is found.

**Caveat: the item is at the edge of Opus's reach, not far beyond it.** Opus guessed non-existent lemma names
(`integralEnd_ext_of_eigen`, `eq_zero_of_forall_eigensystem`, ...) and called `exact?` in 5 of its first 16 attempts, never after first
reducing with `Subtype.ext`. In conversation 2 it escalated to metaprograms (`run_tac`) that enumerate the environment's constants:
attempt 7 printed a candidate list that contains `formEnd_ext`, and attempt 8 (the 16th overall) tried
`apply Subtype.ext; apply formEnd_ext` inside a larger `run_tac` block that failed on an unrelated type mismatch. With a few more
attempts in that conversation Opus would probably have succeeded. Conversation 3 (with the plan) did not repeat the enumeration and
failed differently. A second caveat: the training effect is real but fragile (bpc3s1, same data, other seed: 1/128).

## Theorem level for item 1: not assembled
The theorem `heckeAction_mul_norm_mul_eq_zero` (t40) has a 3-step ladder. Steps 1 and 3 have proofs (clean-round provers; step 3 also
Opus). Step 2 was never proved directly (Opus failed it in 2 attempts in E7; no prover ever) and its sub-ladder has 7 sub-steps:
1 = item 1 (trained prover only), 3 and 5 proved by all arms, 2/4/6/7 never proved. Tonight, fresh: sub-steps 2, 4 and 6 each fail the
untrained prover 0/256 and bpc3 0/256; **sub-step 7 fails Opus 8/8** ($1.63; 755k + 30k tokens; real answers, but from attempt 4 on
Opus cites placeholder lemma names such as `LOCAL_ROOT_CHAIN_LEMMA`, i.e. it gave up) and bpc3 0/256. Sub-step 7 looks like the
mathematical core of the theorem (a residue-representation sum kills `B 1 z` under a root-chain hypothesis). Ladder step 2 directly:
bpc3 0/256. Decision: the theorem cannot be assembled from this plan tonight, so item 1 is a step-level result only.

## Items that got furthest without qualifying
- der1 `norm_pow_succ_div_mul_piPrimeInt_step6` (widening 3; `varpiValuation P.d p = 1 / (2 * p - 2)` at p = d): bpc3 1/64 (via
  `rw [hd]` then `exact?`), untrained 0/256, **Opus proved it at attempt 8** ($3.95). Not beyond Opus.
- det2 `thetaLarge_mul_of_mem_stdLevel_step1` (widening 2, the only crack there): bpc3 0/64 + 1/128, untrained 0/256 in the screen;
  **Opus proved it at attempt 4** ($0.72). Fresh runs (started in parallel, GPU only) show the crack was noise: untrained fresh 1/256,
  bpc3 fresh 0/256, bpc2 0/128, bpc3s1 1/128.

## Screening funnel (denominators)
Cheapest filter first; Opus only on items that survived the free GPU filters. "Opus 8" = up to 8 attempts, same context, stops at
the first success. All pools come from the clean rounds (`runs/bp/{det1,det2,der1,con1}/steps.jsonl`) and the v2/v3 trees
(`runs/bp/adapt3/main/res.jsonl`); candidate records with exact prompts and check contexts in `cands.jsonl`.

| pool | items | filter 1 | filter 2 | Opus 8 | Opus fails 8 |
|---|---|---|---|---|---|
| Stage 1a: clean-round steps the trained arm proved and the untrained arm never did | 186 (38 excluded: already proved by Opus, 35 within 2 attempts and 3 with 4 more) | untrained 256: 148 screened, **42 at 0/256** (106 killed, 78 of them within the first 64 samples) | (the trained arm had proved all of them in the rounds) | 42 | **1** (item 1); 41 proved |
| Stage 1b: v2/v3 tree pieces proved by a prover | 207 (3 excluded: Opus re-proved them in v3's bar-B check) | untrained 256: 204 screened, **13 at 0/256** (191 killed) | (prover-proved) | 13 | 0; 13 proved |
| Widening 1: clean-round steps proved only by the retrieval arm (untrained prover + examples) | 69 | untrained 256, plain prompt: 69 screened, 37 at 0/256 (32 killed) | trained bpc3 up to 128: 37 screened, **7 proved** (1 excluded: Opus proved it in v3's bar-B check) | 6 | 0; 6 proved, all at attempt 1 |
| Widening 2: clean-round steps Opus failed at 2 attempts that no prover ever proved (144-176 earlier prover tries each in the clean rounds) | 225 | trained bpc3 64 fresh (4 items 256): 225 screened, **0 proved**; second pass +128 fresh on all 225: W2B screened, **1 proved** | untrained 256: 1 screened, 1 at 0/256 | 1 | 0; proved at attempt 4 |
| Widening 3: clean-round steps no prover ever proved and Opus was never given | 1,446 | trained bpc3 64 fresh (first 21 items 128): 1,446 screened, **32 proved** (21 at 1/64, 3 at 2/64, 5 at 3/64, one each at 4, 5, 6/64) | untrained 256: 32 screened, **23 at 0/256** (9 killed) | 23 | **0**; 23 proved (19 at attempt 1, 3 at 2, 1 at 8) |
| t40 theorem pieces (to assemble item 1's theorem) | 5 | untrained 256 on 3, bpc3 256 on all 5: **0 proved** | - | 1 (sub-step 7) | 1 (sub-step 7; no prover proves it either, so it is not an item) |
| **Total** | **2,133 candidates** (+5 t40 pieces); 2,092 screened | | | **85** | **1** |

Opus totals (Track A, from the ledger, tags `hunt_A_*`): **$34.88** of the $100 Track A budget. Screens: 85 items, 122 attempts,
5.18M context + 0.70M output tokens, $24.55; solved at attempt {1: 69, 2: 9, 3: 2, 4: 2, 5: 1, 8: 1}, never: 1 (item 1). Item 1's two
confirmation conversations $8.70; t40 sub-step 7 $1.63.

Killed or empty Opus attempts (orchestrator's check, 04:45: some `claude -p` calls loaded MCP servers and hung to the 900 s kill):
none among the failures. All 24 attempts on item 1 and all 8 on t40 sub-step 7 are real answers. Two items that Opus eventually proved
had an empty first attempt; that does not affect any claim. The ledger may undercount cost if a call was killed (none visible in
Track A's records).

## What this shows and what it does not
- Shown (step level, one item): practice can switch on a capability that the untrained prover lacks (0/512 vs 24/128) on a lemma that
  Opus failed 24 times in three conversations, including with the plan in context. The capability is a search idiom, and the margin
  over Opus is thin (Opus found the key lemma name in its 16th attempt).
- Not shown: a whole theorem; a large margin over Opus; robustness across training seeds (1/128 for bpc3s1).
- The broad picture from the funnel: steps the trained prover proves and the untrained prover does not are rare once the untrained
  prover gets 256 fresh samples (the clean rounds' "trained-only" label was mostly sampling noise: trained 1/16 vs untrained 0/48-64),
  and the few that survive are almost always easy for Opus (54 of 55 stage-1 survivors and all 30 widening survivors fell, 69 of the
  84 at the first attempt).
- Steps Opus had failed at 2 attempts and no prover had proved (widening 2) stay out of the trained prover's reach: 1 crack in
  225 x 192 fresh samples, and that one was noise and Opus proved it at attempt 4.
- Limits of the screen: the widening-3 trained screen used 64 samples per item, so items the trained prover proves at below ~1/64 are
  mostly missed; widenings 1-3 depend on bpc3 only (no specialists); each Opus screen was a single 8-attempt conversation.

## Files
`runs/bp/hunt/A/`: `cands.jsonl` (every candidate with its exact prompt and check context; `plan|...` records = plan-context
variants), `screen_*.jsonl` (prover screens: base256 = stage-1 untrained, base256r/tr3r = widening 1, tr3s/tr3s2/base256s = widening 2,
tr3n/base256n = widening 3, t40_* = t40 pieces, fresh_* = confirmations), `opus_*.jsonl` (opus8/opus8r/opus8s/opus8n = screens,
confirm8 = fresh conversation, planB8 = with the plan, t40opus8 = t40 sub-step 7), `strict.jsonl`, `PROGRESS.md`. Scripts
`scripts/analysis/hunt_A_*.py` (`hunt_A_build_plan.py` builds plan-context records; `--test` reproduces item 1's record exactly); live
table `python3 scripts/analysis/hunt_A_report.py`.
