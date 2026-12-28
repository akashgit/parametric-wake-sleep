# Replay R1: early log (research-log.md L1–799, Dec 18–23) + predictions.md + e0a-activation-channel.md

`L###` = line in docs/research-log.md. Agent reports: `workspaces/<run>/report.md` or `~/agent-ws/<run>/report.md`.

## 1. Surprises (predicted vs actual)

- **E0a-1.** Predicted "a few dozen queries" (L128); Opus needed 226/300 for 100%. Haiku 35%, equal to random (L194–197).
- **E0a-2 separable.** Opus 60% vs ES 6–9%, but a plain tanh-MLP **surrogate beat Opus on all 3 networks** (mean ~87 vs 67%, L232–236). Implied: "beats blind search was too weak a bar" (L224); the LLM's value must lie elsewhere (semantics, transfer, faithful description; L239–245). At budget 3000, Opus reached 100% (1,077 queries) by *reinventing* a surrogate ensemble (L225–229). It self-predicted 60% and got exactly 60%. **All 10 doubles fail**, since 2·E[a] points the same way as E[a] (L215).
- **E0c rounds 1–2 (one-hot MLP).** Predicted "W fails, W+A ≫ W" (L105, L130). Actual: 100/100 in **every** arm, even static/no-code and in place (L249–276). Falsified only via a design flaw: the task is linear (L276–279).
- **E0c v3, weights only.** 1/4 runs succeeded (0/4 on a strict reading) vs 4/4 with activations. Blind self-predictions missed badly: wo-inplace-s2 predicted **100%** and got **0.06%**; wo-inplace-s1 predicted ~70% and got 0% (L365–373).
- **Step 4.** Expected WSP's 7.9%, got 43.6–49.8%; the agent found the cause (`enable_thinking` missing, L283). Real-thinking base 22.4%; two edits (different mechanisms) reached 53.4 / 57.6% (L288–318).
- **Consolidation run 1 (L1).** Predicted 65%, got 53.6%, **unseen phrasing 10.7%** (L389): a trajectory, not the rule.
- **Consolidation run 2 (cons_v6).** Predicted 60%, got 75.4% with **99.3% on the unseen phrasing** (L411). The report predicted **10–20%** for bare-integer phrasings (`consol-opus-2` §4), which is exactly what the unseen phrasing is. The collapse came instead on training phrasing 0, "What is…" (90.3 → 27%).
- **E3 naive composition.** Blind prediction: 59% with 20% cap hits. Actual: **29.0% with 99.4% cap**, worse than either edit alone (L396–397). The transport repair predicted 61% and got 56.8%, not beating D's 57.6% (L451).
- **E2 chaining.** cons_v6 scored **78.7%** with only ◇ defined, vs 53.3% with both definitions in context (L462). First read as "only context-imitating consolidation chains" (L469). Then gradient CD-full got 68.7%, which changed the rule to "imitate the context, not the answers" (L508).
- **Facts CD.** First claim: "No gradient baseline keeps… combine facts" (L492; CoT two-hop 16% vs 50% awake). A lr sweep gave **60.8%**, so this was a "hyperparameter artifact" (L521). A second seed gave 48.6%, so "exceeds awake" was withdrawn (L611).
- **Facts agent (verify-then-consolidate).** The teacher gets 14% reversal and 5% latent two-hop; the slept model gets **100/100** (L555). Mixed new-doc composition: **52.8% vs 2.8% for CD**, the reverse of the ⊛ story (L571–575).
- **Level-2 chain.** CD→CD wiped ⊛ (79 → **0.3%**). Opus's gated blocks kept ⊛ (81.7%), but full-length GSM8K fell **58 → 28%**. Its own 256-token check missed this (L582, L623, L630).
- **E5 gradient-free facts.** Direct 74.4%, answer-only reversal/two-hop 29/58% (> awake), but CoT direct 21% and **mixed 0%** (L700–710).
- **Combo.** Construction added no facts; its only use was **closed-form interference removal** (+3.3/+4.9 GSM8K, 2 seeds; L751, L770).

## 2. Dead ends and why they died

- **LLM as black-box optimizer (E0a).** Killed by the surrogate. *Untested alternatives:*
  - the surrogate's family matched B's true architecture (L224);
  - the tight budget pushed Opus into local-linear MILP (L229).

  Neither a surrogate tool for Opus nor a mismatched-family surrogate was tried.
- **"Activations unnecessary".** Killed by the weights-only arm. Stated cause: Opus couldn't model B's natural residual stream (L373). *Untested alternatives:*
  - The weights-only arm also removed **all accuracy checks**, so "activations" is confounded with "any empirical feedback". No arm had accuracy checks without activation reads.
  - `e0c3-wo-widen-s2` cites float32 LayerNorm precision: a gate needed "about 1e-7 relative accuracy", with a 2× margin.
  - Only n=2 per mode.
- **Naive edit addition.** Edits are coordinate-dependent (L400). The repair fixed cap hits but not accuracy: "rescued problems are mostly ones the model gets wrong anyway" (L453).
- **Gradient CD for documents.** The "found in the text" recitation is both how slept facts get used and why they collide with new documents (L573, L609–610). *Untested:* recitation-free step-by-step traces.
- **Sequential gradient sleep.** The ◇-in-context teacher gets ⊛ wrong, and CD consolidates that confusion (L587). Retain-no-def only halved the damage.
- **Level 3 (⊞).** First blamed on "retrieval interference". Actually at floor even with all definitions in context (3/60, L628).
- **Construction as knowledge memory (E5, c9).** Keyed on **layer-23 question states** (L773). *Untested alternatives:*
  - ROME-style keys on mid-layer entity representations, where gradient models put the lookup (L761) and which Akash named (L645). Opus avoided it because the teacher "never enriches the subject token" (L760), but ROME-style writes don't need teacher targets there.
  - Construction's GSM cost comes from **removing repurposed neurons** (9.3% of layer-23 importance), not from units firing (L762). Widened neurons, used on the toy transformer but never on Qwen, might avoid it.
- **Agent-level dead ends:**
  - cons_v6's recipe on a document: **0.6% direct** (attention dilution; `fedit-opus-1` §6);
  - reversal by generative re-encoding: cycle-consistency *accepted* 93/101 swapped rewrites, "because the argument swap undoes itself" (`facts-opus-2-s2` §2.2);
  - hidden-state matching "encodes the teacher's errors" (L554).

## 3. Akash's steers

- **Thesis (L24):** "writing weights, injecting activations, or developing a dense mathematical DSL." The DSL arm was never built.
- **L175:** "Akash pushed back: proving *communication*… is the goal, not proving synergy." This produced 4 criteria (L48–53):
  - causal: shuffle checks only in E0a;
  - faithful: checked only as claims vs dumped weights. The prescribed "ablating unit 7 must break exactly the carry cases" harness was never built;
  - compositional: failed for both E3 and E5.
- **L150:** "N ≥ 5 seeds per cell." Never met.
- **L152–156:** baselines should include a model ladder (Haiku → Sonnet → Opus). Haiku ran once; **Sonnet never ran**.
- **L188:** "Akash fills in predictions.md" before running. Rows 1–6 (E0a) are **still empty**; the agents' self-predictions stood in.
- **Unattributed discussion (L434):** "Opus designs the structure… an optimizer fits the numbers." Followed (facts agent, combo).
- **Gap note (L645):** "we never ran the analogue of the ⊛ experiment: Opus editing weights directly (gradient-free)… (2) a combination run… show, by ablation, what each contributes." Fully followed: E5 and combo.
- **Plan of record (L777–780):** best strategy → proof compression. Followed. Key control (L789): text lemma library + retrieval, "Weights must beat this" (risk, L798: text may win).

## 4. Threads raised and dropped

- **E0b** (L96–99): blank-MLP writing with a semantic map, where "the harness ablates each claimed unit". Never run.
- **Phase 1 WSP reproduction** (car-on-ramp/MinAtar, L141). Replaced by Qwen Step 4.
- **E1 channels, including Tracr/RASP DSL** (L108–112). Neither "(c) DSL > (a) data > (b) direct weights" nor "can (b) scale if A builds its own DSL? If so, that DSL *is* the calculus" (L129–131) was tested.
- **E2 consolidation ratio** (L116): "Tokens A needs for problem n+1 after sleep… ablate the module and the trace should grow back." Not measured.
- **E4 as defined** (L124): "A reads B's **weights**." The read-back actually run (L525) used `mem ask` **text queries**, so reverse-channel reading of weights or activations was never tested.
- **E0a hidden-layer injection** (L94; e0a doc exercise 3). No result.
- **L359:** "use a learned nonlinear composition instead of summation to test the doubles explanation" and "more seeds (n ≥ 5)". Never run. This bullet is stale: budget 3000 had already run (L225), and it sits under E0c v3.
- **"Add a capability to a non-broken LM"** (L330, L334). Open: ⊛ was "consolidation, not creation from nothing" (L428).
- **L419:** "⊕/⊗ spill-over (gate needs negatives); does it scale to multi-rule or multi-step contexts (e.g. a lemma from a proof)?"
- **Plan B (L438):** "Automate run 2's recipe (no Opus)… N rules or fact sets into one model." **Plan D / OQ1 (L431, L440):** a multi-step procedure, cipher or API. Neither was run.
- **OQ3 (L433):** in-place vs additive, stackable modules "as ablations". Not run.
- **L630:** "gate needs negatives from long-form reasoning text; retention checks must run at full length." The dia_v11 leak was never fixed.
- **L667:** "an ablation of each component, a DCT baseline, and larger worlds and models." None done beyond a 2× world on Qwen-0.8B.
- **L167–169:** peer-to-peer activation exchange; consolidation "in A itself… LoRA adapters that A writes". Never run.
- **E3 (L121):** predicting edit_A + edit_B without running it: tested once blind (off by 30), never revisited.

## 5. Recurring process failures

- **Harness bugs (5):**
  - `enable_thinking` missing (caught by the agent, L283);
  - the permission allowlist voided in-place s1 (L349);
  - lenient substring scoring credited doc-FT (L472);
  - the `TEACH` bug (L601);
  - a `pgrep -f` self-match stalled the queue ~2 h (L612).

- **Leaks (5):**
  - `world.py` exposed the held-out templates (L558);
  - shared Claude auto-memory made rb-opus-mem2 non-independent (L597; the clean rerun gave 60/60);
  - the chain agent saw the hidden ⊛ template in a prior agent's `op_eval.py` (disclosed in `chain-opus-1`, absent from the log);
  - the cons_v6 brief revealed that terse phrasings are tested (L403);
  - combo tuned λ on GSM8K-test-500 (L758).

- **Overclaims reversed by controls (≥7):**
  - "beats blind search" (L224);
  - "activations unnecessary" (L261 → L376);
  - "only context-imitating consolidation chains" (L469 → L508);
  - "no gradient method keeps combination" (L492 → L521);
  - "CD exceeds awake" (L522 → L611);
  - "retrieval interference" (L588 → L628);
  - weights-only 1/4, which is 0/4 strict (L374).

  A "Reading" box overreaches; a same-day control reverses it.
- **Single seed or small n.** Every consolidation, E3, repair, level-2 and E5 run is n=1. GSM8K "retained" verdicts rest on n=200 (SE ≈3.5): 58 vs 54 (L416).
- **Weak side-effect checks.** A 256-token GSM8K check missed a 30-point drop (L630).
- **Rule creep on "no gradients":**
  - LDA `solve` was "borderline" (L287);
  - cons_v6 is "closed-form, layer-wise context distillation… Opus's contribution is the decomposition" (L417);
  - a gray-zone simulation (L374);
  - the facts "hybrid" was allowed an optimizer (L645).
- **Selection on eval sets:** L1 chosen on the fresh set (`consol-opus-1` §2.5).

## 6. Cross-cutting patterns

- **Early negatives were mostly measurement failures** (oracle ceiling, `enable_thinking`, lr sweep, strict scoring).
- **The training signal matters more than who writes the weights.**
  - Imitating context or verified content chains (78.7 / 68.7 / 52.8); labels and templates don't (~1%).
  - Naive imitation inherits teacher errors: the reversal curse, hidden-state matching, and level-2 ⊛ confusion (L554, L587).
  - The winning recipe: verify, then consolidate.
- **Opus's edge is method choice, decomposition, diagnosis and verifier design, not fitting numbers.** Seen 3 times:
  - the E0a surrogate;
  - cons_v6 = closed-form CD;
  - combo: "gradients do the learning; construction's best role is surgical cleanup".
- **Where a write is keyed decides what can reach it.**
  - L1: a template.
  - E5/c9: layer-23 question states.
  - cons_v6's gate: spills onto ⊕/⊗, which share byte token 51245.
  - Gradients: entity representations at L15 → L21–23.

  Storage ≠ accessibility (L714). Direct recall misled twice: SFT 92% recall → 1% chained; E5 74% → 0% mixed.
- **Five independent agents found the same Qwen anatomy:** full-attention layers 11/15/19/23 do the in-context reading (L306, L390, L552, L685, L760).
- **Calibration tracks access.** With activations: exactly 60%; 58–61 → 61.2; 62 → 67. Blind: 100 → 0.06; 59 → 29.
- **Sleep can beat wake:**
  - slept ⊛ + awake ◇ 78.7 > both in context 53.3;
  - Opus + CD memory 40/60 > Qwen with the document 28/60;
  - facts agent 100 vs 14/5.

  The "frees in-context capacity" explanation (L469, L522) was never tested.
- **Modular memory keeps old memories but costs general reasoning; gradients overwrite.**

## 7. Agent insights not adopted by the main line

- `crep-opus-1` §6: "A linear readout on one token's state can't integrate evidence over time." Temporal detectors were never built; `step4-opus-1` §5 reports ~18% still capped ("variation loops").
- `chain-opus-1` §5: the fix needs "⊛ recall keyed on the **operator role, not the glyph**". This explains the ⊕/⊗ spill-over. Not pursued.
- `fedit-opus-1`:
  - §1: "The no-doc student already knows which fact is asked" (99–100%); keys exist, only values are missing; doc reads are high-rank.
  - §6: the units lose ~20 points against a nearest-centroid classifier. Sharper keys were never explored.
  - The log never records that the cons_v6 recipe got **0.6%** on documents.
- `fcombo-opus-1` §4.2:
  - gc1, a construction-derived LoRA subspace (generalized eigenvectors of fact vs general energy), improved composition (.947 → .962; both-docs .854 → .911) at the cost of mentor swaps and GSM. A partial win, dropped.
  - x3: "remaining errors are not stable (relation, subject) lookups", i.e. they are stochastic.
- `facts-opus-2-s2` §2.4: "A KL anchor toward the doc-conditioned teacher is not a reliable protector" (that teacher is worse at math); the null-space constraint does the work (GSM −8.5 → +0.1, §1.3).
- `facts-opus-1` §2.4: CD-logit is *closest* to the teacher in late layers (cos 0.75) yet answers few correctly.

## 8. Tensions and contradictions

- **Rules vs documents:** CD-full chains ⊛ (68.7%) but fails the structurally identical mixed-doc test (2.8%); explained only post hoc.
- **cons_v6 was hailed as *the* mechanistic answer,** "KV → MLP memory" (L419). The same recipe fails on documents (fedit, 0.6%).
- **"For ⊛, construction won" (L714)** vs CD-full matching on ⊛ itself (77.6 vs 75.4, L493). The edge is ~10 points on chaining, n=1.
- **"Goes past WSP's limitation" (L428)**, yet every real-LM win is fault removal or consolidation of an in-context source; creation from nothing happened only on the toy transformer.
- **Facts replication:** both-docs CoT 95.8 (s1) vs 65.3 (s2) (L654–655), never discussed.
- **Combo's 93% composition was trained for** (L771); the clean number is 47–53%.
- **Read-back is framed as "weights as memory",** but the channel is natural language, not the non-text channel the thesis requires (L46–53).
- **"No external data or stronger-model generations" (L667)** vs Opus writing the schema verifiers, the phrasings, and the synthetic-document generator (L559, L757).
- **cons_v6 traded phrasing 0** (90.3 → 27%) for unseen (10.7 → 99.3%). Unreconciled.

## 9. The 3 things a researcher starting fresh most needs to know

1. **The best sleep is self-verified gradient consolidation plus a closed-form interference projection** (L775). Opus contributes verifier design, protection subspaces and activation diagnosis, not the weights. Imitating context works for rules; documents need verify-then-consolidate. Pure construction stores facts but makes them unusable (E5: 0% mixed). Optimizers beat Opus at fitting numbers.
2. **Judge memory by usability, not recall:** chaining, mixed new-doc composition, CoT recall, unseen phrasings, full-length GSM8K at n=1,319. Direct recall and short checks misled repeatedly (SFT 92 → 1% chained; E5 74 → 0%; dia_v11 GSM 58 → 28). Where a write is keyed decides what can reach it.
3. **Treat every single-run headline as provisional:** ≥7 reversed Readings, 5 harness bugs, 5 leaks, and N ≥ 5 never met. Much of the original plan never ran: E0b, the E1/DSL calculus, the model ladder, the consolidation ratio, weight-level read-back, adding capability to a non-broken LM, multi-step skills, and DCT.
