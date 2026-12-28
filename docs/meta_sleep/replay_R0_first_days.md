# Replay R0: the first days (Dec 18–22, plus the Dec 23 gradient-free facts edit)

Sources: `README.md`; `docs/research-log.md` (cited `log:L`); reports in `workspaces/{e0a*,e0c3*,step4*,consol*,crep*}` and `/Users/akasriva/agent-ws/fedit-opus-1/report.md`. Transcripts were extracted with `/tmp/r0scripts/extract.py`, keeping only text blocks and truncated tool calls. Read: e0c3 inplace-s1/s2, all 4 weights-only runs, both Step 4 runs, both consolidation runs, crep, the blind composition predictor, and E0a-2. All agent runs happened Dec 21 23:38 → Dec 22 ~23:00 UTC, each taking 0.3–3.5 h.

**How Opus wrote weights.** The successful runs all repeat one loop: contrastive read → mechanistic hypothesis → closed-form edit → re-read the *edited* model.
- **E0c3 inplace-s2** (154 python runs, unbudgeted):
  - Mapped B first: layer 0 splits attention ≈50/50 between a_i and b_i; the digit sum is decodable before layer 1, the carry only at 0.77.
  - Built the edit in 3 stages, with every unit checked "exactly 1 on target, 0 elsewhere".
  - Localized the remaining errors by ablating stage by stage on all 10⁶ additions.
- **Step 4 run 2** alternated generation and activation-read passes:
  - read → A (doubt) → read → B (repeat removed everywhere; broke recall) → read → C (attention outputs of 11/15/19) → read: the signal had *migrated* to layers 12–13 and 15–17.
  - D, then validation on a fresh set: 11 of 25 passes.
- **Consolidation run 2:** `inj1` (at the ⊛ token) 0% → `v1` 0% → `v2` 0% (with a bug) → `v3`–`v6`. Each layer's mixer was recomputed on CPU from recorded residuals, to <1% error.
- **Where runs got stuck:**
  - The weights-only runs couldn't compute B's natural layer-1 keys.
  - Step 4 run 1's refit detector won in offline simulation and lost in reality.

## 1. Surprises
- **E0a-1 matched its prediction ("easy", log:L128), with a model gap:** Opus 100% at 226/300 queries (Jacobian + LP); Haiku 35%, the same as random (log:L190–200).
- **E0a-2:** Opus 60/82/60% at budget 1000, but a plain surrogate pipeline got 72–92% (log:L217–245). The LLM's value was reframed as method choice plus explanation. At budget 3000, Opus got 100% by reinventing a surrogate ensemble. It admitted its early "gap ~0.02" estimate assumed linearity; in fact "B's nonlinearity turned out to be what makes addition possible".
- **"Weights-only fails" was falsified in E0c round 1** (prediction at log:L105, L130). The static arm, with no code, scored 100/100 (log:L246–261), so the test moved to a transformer. E0c v3 then went 4/4 exhaustive, against ~10k examples for SGD (log:L338–359).
- **Weights-only calibration inverted.** wo-inplace-s2 predicted subtraction at **100%** ("worst-case logit gap ≥5.5") and addition at 98–100%. Actual: 0.06% / 100%. It was confident about creating behaviour and hedged about preserving it, and the outcome was the reverse (log:L361–376).
- **Step 4 calibration could not reproduce WSP's 7.9%** (it got 49.8%). Run 1 traced this to a missing `enable_thinking=True`: every eval had run in non-thinking mode (log:L263–283). True base in thinking mode: 22.4%, with 93% of answers at the cap.
- **Two runs found two different valid mechanisms.** Run 1 predicted 58–61% and got 61.2% (non-thinking template; 53.4% in thinking mode). Run 2 predicted +25–30 points and got +35 (57.6%). But `repD` *hurts* non-thinking mode: 49.2 → 37.8% (log:L281–320).
- **Consolidation run 1:** predicted 65% (55–75), got 53.6%. Unseen phrasing: 10.7%. **Run 2:** predicted 60%, and "10–20% if [the phrasing] demands a bare integer"; it got 75.4%, with **99.3%** on the unseen bare-integer phrasing (log:L389, L402–413).
- **Slept ⊛ plus awake ◇ (78.7%) beat having both definitions in context (34.7%)** (log:L455–469).
- **Composition:** the blind prediction was 59% with 20% of answers at the cap. Measured: 29.0% with **99.4%** at the cap (log:L395–400).
- **The gradient CD baseline matched Opus run 2 on ⊛** (77.6 vs 75.4%) and chained at 68.7%. This retracted "chainability is unique to Opus" within a day (log:L493–508).
- **E5 (gradient-free facts edit):** Opus predicted new-document reading "within 3–5 points of base". Its check was teacher-forced (97.8 vs 98.5%). Actual: both docs 33.3% vs a base of 45.8%, and mixed questions 0% (fedit report §5; log:L700).

## 2. Dead ends and why they died
- **E0c rounds 1–2 (one-hot MLP).** Stated reason: subtraction there "is *linear*", so cheap from scratch (log:L278). Alternative: static reading suffices for shallow nets, so "necessity" may be about depth, not activations.
- **Weights-only arm → "activations are necessary"** (1/4; strictly 0/4). Two untested alternatives:
  - **(a) Confound.** The activation arm could also check accuracy without limit. inplace-s2 ran ~150 debug runs and admits "some design changes… were made after seeing those failures". The weights-only arm removed observation *and* test feedback.
  - **(b) Simulation, not information.** All three failing or hedged reports named the same missing quantity: layer-1 keys at positions 0–2, coming from MLP0. It is computable from the weights; the rules forbade simulating it. The only success simulated part of layer 0. So the evidence says "execution is necessary". Also only n=4 runs.
- **Consolidation run 1 (template replay):** its sites fire only after `a ⊛ b =`. Its sites came from one answer format, so the "detect at L14, act at L22" architecture was never tested on rule-level targets.
- **Consolidation run 2, `v2` (full-attention layers only):** scored 0% *with a bug*, then Opus jumped to all layers. Never retested.
- **Step 4 run 1, `loopexit4`:** better in offline sampler simulation, worse live (58.4%, 47% at the cap). Likely cause: open-loop simulation misses how trajectories shift after the edit.
- **E5 construction for facts:** "a lookup table keyed on question formats", composing 0% (log:L703–718). The main line moved to gradients. Entity-keyed mid-layer construction was never tried, though "the teacher never enriches the subject token" (log:L760) may make it impossible under the values-from-reading rule.
- **Opus's E0a-2 surrogate** (28%) was dropped under budget pressure; with more data, that method won.

## 3. Akash's steers
- **Thesis:** "Models can collaborate through more than text: by **writing weights**, **injecting activations**, or developing a **dense mathematical DSL**" (log:L24). The DSL leg was never pursued.
- **Dec 18:** "Akash pushed back: proving *communication* … is the goal, not proving synergy" (log:L175). This gave four criteria (log:L48–53). Causal and generalizing were enforced. Faithfulness ("ablating unit 7 must break exactly the carry cases") was never ablation-tested. Compositional failed naively.
- **"Next: Akash fills in `predictions.md`"** (log:L188). Rows 1–6 (E0a) in `docs/predictions.md` are still **blank**.
- **Harness plan:** "**N ≥ 5 seeds per cell**" (log:L150) and a "Model ladder: Haiku → Sonnet → Opus" (log:L155). Not followed: 1–4 runs per cell, one Haiku run, no Sonnet.
- **Briefs:** "Prefer edits that reuse B's existing addition circuitry". Every run found that adder reuse is impossible because layer 0 is a↔b symmetric; they reused the movers and the unembedding instead.
- **Dec 23, "Gap identified (Akash)":** "For knowledge, we never ran the analogue of the ⊛ experiment: Opus editing weights directly (gradient-free)" (log:L644–645). Followed with E5 and the combination run.
- **Plan of record:** "Best strategy picked: self-verified gradient sleep + closed-form projection … use it for the proof-compression goal" (log:L777–780). **Dec 24 course correction:** "C-sleep must **apply the method Opus developed** … must not be a fine-tuning recipe I design myself" (log:L939). Followed. Note that the recipe being frozen was facts-derived.
- **Dec 25 (this phase):** "you should sleep on all the work starting from the very simple experiments we did on the first day".

## 4. Threads raised and dropped
None of the following were run:
- **E0b:** a blank MLP plus a semantic map with an ablation check (log:L96–99).
- **E1 (c), DSL:** "==can (b) scale if A builds its own DSL? If so, that DSL *is* the calculus.==" (log:L131).
- **Steering-vector fold:** "A steering vector used while awake, then folded into weights during sleep, is wake–sleep in its simplest mathematical form" (log:L38; E0c "Bonus", L106).
- **E2 headline metric:** "the consolidation ratio… Ablate the module and the trace should grow back" (log:L116; "measure trace shrinkage", L335). The chain experiments measured accuracy only.
- **E3:** "Compose the add module and the shift module into multiply through weight operations alone" (log:L120).
- **E4:** "A reads B's weights to recover what was consolidated" (log:L124). It became text `mem ask` instead.
- **E0a and E0c v3 follow-ups:** "Transfer: learn one B's language, reuse it on the next" (log:L241); "n ≥ 5 seeds… surrogate baseline… budget scaling… nonlinear composition… to test the doubles explanation" (log:L359).
- **Phase 1 WSP reproduction:** "If Opus can't do it at all, rethink" (log:L160).
- **Consolidation scale-up:** "⊕/⊗ spill-over (the gate needs negatives…); does it scale to multi-rule or multi-step contexts (e.g. a lemma from a proof)?" (log:L419).
- **Plans B and D:** "Automate run 2's recipe (no Opus)… N rules" (log:L438); "a multi-step procedure defined in context" (log:L440).
- **Peer-to-peer and LoRA:** "two *large* models exchanging activations"; "LoRA adapters that A writes" (log:L167, L169).

## 5. Recurring process failures
- **Harness bugs (5):** missing `enable_thinking` (found by the agent); the allowlist killed inplace-s1's first run; the launcher wipes `~/wsp/edits`; free mode was trivial without a margin; one B config had a 70% ceiling, caught by the oracle (log:L182–186).
- **Agent bugs:** v2's transposed SVD (cost a pass); bypassed hooks in inplace-s2; 65 E0a queries lost.
- **Selection on the reporting set (3 runs).** consol-1: "I chose between the last three versions using the same held-out set I report on". step4-1 rejected `loopexit4` on its "fresh" setB. crep refit on half of its dev set.
- **Side-effect checks at the wrong granularity (3).** dia_v11 checked GSM8K at 256 tokens (19 vs 20%) and missed 58 → 28%. E5 checked new-document reading teacher-forced and missed 0% composition. inplace-s1's 100% hid that the worst-case addition margin fell from 3.08 to 1.40 logits.
- **Brief leakage.** The consolidation v2 brief described run 1's failure, so the unseen phrasing was less blind (log:L403).
- **Tiny probes.** consol-2's own terse probe scored 10% at n=10; the held-out terse phrasing scored 99.3%.
- **Overclaims corrected within 24 h.** "Only the context-imitating consolidation…" (log:L469 → L507). "No gradient method keeps combination" (a hyperparameter artifact, log:L521). "Retrieval interference" at level 3 (log:L628).
- **Auto-memory channel.** e0c3 inplace-s2 wrote a note into Claude auto-memory (transcript T24). The same mechanism later contaminated read-back (log:L596).

## 6. Cross-cutting patterns
1. **On the real LLM, every win removed an obstacle or re-routed existing competence.**
   - Step 4: finished answers were 97.6% correct; the model just looped.
   - ⊛: the edit makes the model re-read a rule it can already apply. Bare-number 2a+b, 4% even in ordinary notation and failing awake too, was never fixed. Level 3 is beyond the model's arithmetic.
   - DxE: "forcing exits in hard loops rarely produces a correct answer".
2. **Context is read late, by full attention, not stored at the token.** Injecting at the ⊛ token: 0%. Layers 11/15 put ~50% of their attention on the definition. Facts are copied at layer 19. The repeat signal is written by layers 11/15/19, the same 15/19 sites as WSP's loop.
3. **Unused subspaces are the private channel.** Under '+', layer 0 uses 21 of 128 dimensions. Edits wrote into lowest-variance directions and least-used neurons. The later null-space protection and `Sf(Sf+λSg)⁻¹` use the same idea.
4. **Edits are coordinate-dependent; the winners re-read the edited model** (step4-2 C→D, consol v3→v6, E5 on-policy rounds, crep). Naive composition, the one case that didn't, collapsed.
5. **Self-repair forces late writes.** A layer-14 patch "was undone by layer 15". After C, other layers took over the repeat signal.
6. **Calibration tracks observation.** With activations: 60%→60%, 58–61%→61.2%. Blind: 100%→0.06%, 59%→29%.
7. **The target's rank decides whether closed form works.** Rank 1–3 projections and a rank-48 rule map worked (cosine 0.61–0.87 sufficed). For facts, "the fact-specific part is high-rank" (ridge 5–10%).
8. **Opus stops with budget left:** 11/25, 13/25, 12/25, 890/1000, 1,077/3000.

## 7. Agent insights not adopted by the main line
- **Weights-only runs predicted their own failure:** "the most likely failure mode is a systematic one I failed to model, not a margin issue" (wo-inplace-s2). Two others named the exact missing measurement. The main line generalized this to "activations necessary".
- **wo-widen-s2 abstained** rather than submit a risky blind edit. Abstention was never treated as a valid outcome.
- **inplace-s1:** "B never chains carries. Each step re-derives the incoming carry from its own last output digit." Emitted tokens serve as state.
- **consol-1:** at one decision token, p(`2`) is 0.99 vs 0.11, and "once `2(` is forced", the rest follows. So sleep may only need to write decision points. Never generalized.
- **fedit:** "Keys exist… only the values are missing" (nearest-centroid 99–100%). Doubling the true doc reads gives 67% top-1 vs 54%, because the teacher's reads are *diluted*. The facts agent: "Matching teacher activations is counterproductive".
- **The blind composition predictor named the real mechanism** ("d is probably partly aligned with what D removed… the exit fires less often") but judged it modest. The log's "assumed additivity" (log:L400) misattributes this. What it missed: R1's linear term suppresses natural closes by 90–160 logits.

## 8. Tensions and contradictions
- **"Activations necessary" (E0c v3) vs static success at MLP scale (E0c r1–2),** plus the confound and gray zone in §2.
- **"Zero examples vs SGD's 10k"** vs the activation arm's heavy test feedback. Not like for like.
- **The README merges seed-specific mechanisms.**
  - Seed 1 (inplace-s1): "L1H1, the worker-fetching head, is essential"; the carry comes from the previous output digit.
  - Seed 2 (inplace-s2): "L1H1 is unused for addition"; L1H0 computes the carry, which is not decodable before layer 1.
  - README finding 2 tells one story.
- **Construction vs gradients.** On rules, construction chains better (78.7 vs 68.7) and keeps ⊛ through a second sleep (81.7 vs 0.3–45). On facts it composes 0% vs 93%. The main line chose gradients from the facts evidence, then applied them to proof *skills*, which are closer to ⊛.
- **Gated memory:** one level is fine (GSM8K 58%), two levels leak (28%). Capacity vs missing gate negatives was never separated.
- **Phrasing:** cons_v6 scores 99.3% on the unseen terse phrasing but 27% on the trained "What is…" phrasing and 10% on its own terse probe. Never explained.
- **Step 4 headlines mix templates:** 61.2% (non-thinking template) vs 57.6% (thinking). `repD` drops to 37.8% in non-thinking mode.
- **DxC had the fewest cap hits (16.4%) but no accuracy gain** (56.8 vs 57.6).

## 9. The 3 things a fresh researcher most needs to know
1. **Opus writes weights well when it observes activations in a loop and targets a low-rank locus.** The loop means re-reading the *edited* model after every edit. Low-rank loci: a failure direction, a context read-out, a small circuit. Blind or high-rank writing fails: weights-only 0–1/4; facts construction composes 0%.
2. **Every real-LLM win removed an obstacle or re-routed competence the model already had awake.** Sleep inherits the awake model's limits: nothing installed a capability the awake model lacked. Before sleeping a context, verify that the awake model can actually use it.
3. **The headline claims are existence proofs from 1–4 runs with known confounds.** Confounds: test feedback in the "activation" arm, brief leaks, selection on reporting sets, seed-specific mechanisms merged. Re-derive any claim you build on.

## 10. What the first days knew that the later phase forgot
The later phase (Dec 23–25, log:L782–end) slept *Lean proofs* into a 7B/32B prover with a frozen, facts-derived gradient recipe (C-sleep v2). It then built retrieval memory (Exp E bi-encoder: R@10 0.56 vs BM25 0.405, but no compression gain) and text memory (`library.md`: Frames 0.666 vs 0.773 without it). Capabilities and lessons that never carried over:
1. **Activations as the diagnostic channel.** The prover was never `read`: no logit lens, no layer attribution, no contrast between with- and without-`library.md` states, no locating where Lean idioms or lemma usage live. Diagnosis became outcome metrics (character ratios, identifier diffs). Every early success began with a contrastive activation read: with vs without definition, loop vs healthy, doc vs no-doc.
2. **Check that the awake model uses the context, then sleep its read-out.** consol-2 slept "what each layer reads from the definition". The later phase found "The prover can't use the doc in context" (log:L945) and slept anyway. The early lesson predicts failure here: there is no awake read-out to consolidate. Pre-sleep leap 7 needs the same check.
3. **Match the sleep method to the content.** For the ⊛ rule, construction or context imitation won; for facts, verified gradients won. The later finding was "compression is restructuring, so memory of *how* helps" (log:L1206): skills, not facts. Yet the facts recipe was frozen (log:L939). The one parametric win, Exp E, came when Opus re-derived the formulation: "the bottleneck was the *formulation of sleep*".
4. **A fresh Opus diagnosis per task.** Early tasks each yielded a different mechanism: two Step 4 mechanisms; template vs read-out for ⊛; a per-fact memory for high-rank facts. Later, the orchestrator ran the sleep.
5. **Gated, removable memory for repeated sleeps.** dia_v11 kept the earlier memory (81.7% vs ≤45% for gradient CD). The H13 online cycles use LoRA plus cleanup.
6. **Coordinate dependence.** Re-reading the edited model was learned three times early. Later it appeared only as a bug: the clean-up "re-cleaned the cumulative update relative to base" (log:L1301).
7. **Find the decisive state.** Early failures were single bottlenecks (p(`2`) 0.99 vs 0.11; a loop direction with AUROC 0.9). No one looked for such states in failed prover attempts.
8. **Scarcity forces design.** The 25-pass budget made Opus plan contrastive reads. H12 ("memory helps when checks are scarce") rediscovered this.
9. **Unused channels:** activation injection and the steering-vector fold. Every later memory was queried in text.

**Implication for how Opus best works with weights:** as a **diagnostician and structural designer working through activations**. Opus decides *what to regress, at which site, onto what* (log:L417). Closed-form solves or a light optimizer supply the numbers, gated into unused subspaces, with a re-read of the edited model after each change. It is strongest on low-rank loci where the competence already exists awake, and weakest writing blind or writing high-rank content as isolated lookups.
