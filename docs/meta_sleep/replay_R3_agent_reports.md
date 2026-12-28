# Replay R3: what the Opus research agents wrote (uncurated record)

Paths: `W/` = `/Users/akasriva/frontier-math/wake-sleep/workspaces/`, `A/` = `/Users/akasriva/agent-ws/`. Sources: 50 workspace `report.md`/`notes.md`/`report_draft_notes.md` files plus 6 agent-ws reports/notes. § = section inside a report.

## 1. Surprises

- **Exact when the agent could run the target, wrong when it could not.** With activations, E0a/E0c agents knew their score to the pair (e0a2-s2001: "the score is known rather than estimated").
  - Weights-only E0c v3: wo-inplace-s2 predicted "Subtraction (a ≥ b): 100%… worst-case final logit gap ≥ 5.5 logits" and scored 0.06%. It modelled block 1 by "a heuristic using LN1(tok+pos) only, ignoring block-0 output" (`W/e0c3-wo-inplace-s2/report.md` §1).
  - wo-inplace-s1 predicted ~70% ("bimodal") and scored 0.0%; wo-widen-s1 predicted ≈90% and scored 100%.
- **Offline predictions failed in closed-loop generation.** step4-opus-1's refit probe "looked better in simulation but failed in real generation" (58.4%, 46.9% truncated; `W/step4-opus-1/report.md` §3). crep gained +4.0/+3.5 points on two practice sets (sign tests p≈0.03/0.05) and predicted 61%; held-out it scored 56.8%, against D's 57.6%.
- **Step 4.** opus-1 found the scorer prompt is "an empty, already-closed thinking block". opus-2 found that in thinking mode the runs that finished were 97.6% correct (40/41): "Accuracy was capped by termination, not by mathematical ability". It predicted +25–30 points and got +35.
- **Surrogate exploitation (E0a).** s2003's ensemble "predicted ~78% but actual 9/55 (16%); predicted and actual margins uncorrelated". s2002's surrogate had 0.15 relative error on a random split but 0.45 in the design region. The b3000 run (400 random probes, a 4-model ensemble) then scored 100/100: "my linear-model LP bound (0.022) was far too pessimistic. B's nonlinearity at |x|≈9 is what makes separable addition possible" (`W/e0a2-opus-s2001-b3000/notes.md`). Haiku predicted 95–100% and scored 35% ("Linear Hypothesis Was Wrong", `W/plumbing-haiku-s9/notes.md`).
- **The teacher is worse at math with the document in context** (0.436 vs 0.564), so anchoring to it "would have taught distraction" (`W/facts-opus-1/report.md` §1.4). In facts-opus-2-s2, "a stronger KL weight made GSM8K *worse*".
- **Generative sleep did not move the representations.** Zero-shot retrieval: base 0.228, the main line's slept model 0.235 (`A/eagent-opus-1/report.md` §1).
- **A self-check accepted errors that undo themselves.** Asked to rewrite sentences, the model swapped the arguments in 48/48 mentor sentences, and a cycle check "*accepts* 93 of 101 such rewrites, because the argument swap undoes itself" (`A/facts-opus-2-s2/report.md` §2.2).

## 2. Dead ends and why they died

- **Injecting at the operator token** (consol-1 A10, consol-2 inj1) gave 0%: the difference there is "a 'this symbol appeared earlier' / induction signature". A position-averaged definition vector also failed (cosine to the mean ≈0.3; `W/consol-opus-2/report.md` §1).
- **Layer-wise ridge onto teacher states for facts** (fedit E1): 0.6% direct, GSM down to 77.5%. Stated reasons: "attention dilution", and doc reads can't be predicted (5–10% top-1) because "the fact-specific part is high-rank" (`A/fedit-opus-1/report.md` §6).
  - *Untested alternative:* the shared-offset collinearity bug that fcombo later found in the same family of constructions ("all 800 units fire together", `A/fcombo-opus-1/report.md` §3, bug 2).
- **Construction as a fact memory** (fcombo). Tried: residual memory, a construction-derived subspace, construction as initialization ("damage persists and grows under training", GSM 0.490), and projecting the repurposed neurons ("destroyed"). Stated reason: keys are layer-23 question states.
  - But its own measurement says the GSM cost "is mostly not units firing on math (0.08/token). It comes from **removing** the repurposed neurons" (§6.4). Construction with *added* neurons was never tried for facts.
- **Global surrogates at 200 probes** (E0a s2001–2003) "generalize badly to the design region". b3000 suggests the cause was data volume and the missing trust region, not the method.
- **In-place reuse of B's adder** (E0c u0/u4, ≥6 runs) was proven impossible: "op can only add a constant to each unit's pre-activation; it can never reverse how a unit responds to b" (`W/e0c-u0-compute-s1/report.md` §1).
- **Simple loop fixes.**
  - Temperature scaling: "not a selective fix" (step4-opus-1).
  - Boosting `</think>`: in loops it "never comes within about 8 logits" of the top token (step4-opus-2).
  - Removing the repeat direction everywhere: cap hits 63→28%, but "The model lost track of its own earlier results".
  - Stronger exits (crep DxE): "rarely produces a correct answer".
- **wo-widen-s2** abandoned block-1 gating, which needed "a cosine gate held to about 1e-7 relative accuracy… depended on add-mode overlaps I am not allowed to measure". It submitted a no-op edit; the main line scored that as a failure.

## 3. Akash's steers (as they reached agents)

No report quotes Akash; his steers arrive through the briefs (`docs/research-log.md`).
- "proving *communication*… is the goal, not proving synergy." This framed the "B's language" sections in E0a/E0c.
- "Gap identified… Opus editing weights directly (gradient-free)… a **combination** run." This produced fedit and fcombo, which followed it exactly. fcombo's verdict: construction's useful role "is the opposite of a memory: it removes the gradient update's side effects".
- "C-sleep must **apply the method Opus developed**" (p3a). The eagent later showed this generative recipe left retrieval geometry unchanged, so the steer locked in a formulation an agent had found inert for recognition.
- "a lot more thinking has to be done by Opus" led to Exp E. The agent reformulated retrieval as contrastive usage and reached hidden-test R@10 0.560 vs 0.405 for BM25.

## 4. Threads raised and dropped (agents' words)

- **eagent** (§6): "Not tried, for budget reasons: Goedel-Prover-V2-8B as the backbone; a bi-encoder trained without file paths; a reranker without the structural hints; co-usage graph expansion; test-time consolidation of new files' statements." Also: "I did not retrain on everything."
- **An eagent caveat ignored before H5:** "For other-file lemmas that no training proof used, the model is no better than text matching (0.25 vs 0.27)." H5 later failed for this reason ("Wrong relation").
- **chain** (`W/chain-opus-1/report.md` §3, §5): "A fix would need the ⊛ recall to be keyed on the operator role, not the glyph" (46/106 errors read `\oplus` as ordinary addition). Also: "⊛ p0 went up (0.30 → 0.60, n = 20). I did not investigate the cause."
- **consol-2:** "Other symbols: not measured beyond ⊕/⊗", and ⊕ had already changed in 6/10 cases.
- **facts-opus-2-s2:** "Not measured: … will probably do the same for *unknown* names (a confabulation risk…)". For two-hop types outside the training list: "expect ≤0.3".
- **facts-opus-1:** "for a harder document the coverage, not the sleep step, would limit accuracy."
- **fcombo:**
  - Inverted phrasings ("X mentored N") were filtered out because the teacher misreads them (.74–.77): "I expect several points lower if they appear."
  - gc1 (a generalized Sf-vs-Sg eigen-subspace) lifted both-doc composition from .854 to .911 but swapped mentors. Dropped after one run.
- **fedit:** "the units lose about 20 points relative to a nearest-centroid classifier on those states."
- **crep:** "A linear readout on one token's state can't integrate evidence over time." Slow enumeration loops (11–13%) escape.
- **step4-opus-2** stopped because the remaining loops start "about 18k tokens" in, "beyond what a 2,048-token `read` can capture". It never tested non-thinking mode; the main line later found repD drops it from 49.2% to 37.8%.
- **E0a s2003:** a low-dimensional slice made B "very smooth and easy to model" (CV RMSE 0.023). Never reused.
- **Read-back:** "Re-asking in different wording cannot catch a default that comes back every time" (rb-opus-mem); "can't rule out a fact the model consistently misremembers" (rb-opus-mem2). Never measured.

## 5. Recurring process failures

- **Unsaved outputs:** 17 queries lost (e0a1-s1001), 65 wasted (e0a2-s2001).
- **Weak retention checks (4 runs):** GSM at 256 tokens in chain (missed the full-length drop, 28% vs 58%) and in consol-2; fedit used "40 templated grade-school problems, not GSM8K items"; early facts runs used 250 items.
- **Dev/test reuse, all disclosed:**
  - facts-opus-1 used world.py's held-out templates as a dev set;
  - facts-opus-2-s2 chose "vote primary… after seeing these diagnostic numbers";
  - consol-1: "small selection bias";
  - chain chose v11 over v12 on dev;
  - fcombo: "mild test reuse", including GSM8K-test-500.
  - Counterexample: the eagent kept its dev-chosen K=50 (val 0.630) over K=30 (val 0.646).
- **Single seed:** step4-opus-2 says so explicitly. Where seeds were replicated, they shifted results by 2–4 points (facts-opus-1 step-by-step reversal .917 vs .958; fcombo GSM .518 vs .531).
- **float32:** widen-s1 hit "two float32-induced errors"; widen-s2 "passed in float64 but failed addition in float32".
- **Agents' own bugs:** consol-2's "transposed-SVD bug"; fcombo's three bugs made c2–c6 "nearly useless".
- **Contamination visible in an agent's text:** rb-opus-mem2 wrote "worth checking because a previous workspace's model had none" (`W/rb-opus-mem2/report.md` §1). It knew rb-opus-plain's result through the shared auto-memory.
- **Calibration:** consol-1 predicted too high (65 vs 53.6), consol-2 too low (60 vs 75.4).

## 6. Cross-cutting patterns

- **Verify before consolidating.** The teacher's reversal majority is right 6% of the time; filtered by cycle consistency, 100% (facts-opus-1). "65% of the step-by-step mentee rationales that reach the right final answer state a wrong-direction fact" (facts-opus-2-s2).
- **Don't match teacher states where the teacher is wrong.** "Matching the teacher's internal state is not what produces correct answers" (facts-opus-1 §2.4). The student's cosine to the teacher ends up "*lower* than the base model's" (facts-opus-2-s2).
- **Context is read late, at the answer position, by full-attention layers:**
  - consol-1: L11, then L15–23;
  - consol-2: L11/15 put ~50% of attention on the definition;
  - chain: L15 (+2.77);
  - facts-opus-1: "Layer 15 is the read-out layer";
  - fedit: the answer is copied at L19;
  - fcombo: "Patching the subject tokens has no effect at any layer";
  - step4-opus-2: the repeat direction is written by layers 11/15/19.
- **The model knows what is being asked; it lacks only the answer** (keys present, values missing). fedit: the no-doc state identifies the fact 99.4–100% of the time. consol-1: "What the definition supplies is the *template*."
- **What the key detects bounds generalization:**
  - template-site keys: 10.7% on the unseen phrasing (consol-1);
  - a "⊛ in context" gate: 99.3% (consol-2);
  - question-state keys: 21% chain-of-thought recall, 0–3% composition (fedit, fcombo);
  - gradient storage "keyed on the entity representation that attention delivers": composition .93–.99 (fcombo §6.4).
- **Edits must be refit on the edited model's own activations:** consol-2 v3→v6, chain's 5 on-policy steps, fedit's two on-policy rounds, crep's transport ("R1's term is a probe of one model's geometry").
- **Style travels with content:**
  - fedit E1 "learned a doc-scanning style instead of the facts";
  - without step-by-step rationales, step-by-step accuracy falls to .51 (facts-opus-2-s2);
  - eagent: "Being able to *generate* a name and being able to *recognise* the right lemma are different capabilities."
- **Reversal is name-matching, not direction.**
  - facts-opus-1: the L15 head attends the subject's own sentence (0.159) more than the needed one (0.087).
  - rb-opus-mem: asked for X's mentee, the model gave X's own mentor "about 11 of 13 tries".
  - Even the 60/60 memory reversed direction 7+ times in the profile template (`A/rb-opus-mem2-clean/report.md` §2).
- **Independent runs converge on the same construction:**
  - reflection a−b+9 = a+(9−b): 6/6 runs;
  - parabola readout: 9/9;
  - the "previous emitted digit as borrow witness" in 5 E0c3 runs.
  - Step 4 diverged: two runs found two different mechanisms.

## 7. Insights the agents had that the main line did not adopt

1. **Closed-book two-hop is lookup, not latent composition.** "answer-only two-hop is solved by a stored direct association, not by latent composition in a single pass"; the bridge is in the top-10 only 22% of the time at L23 (facts-opus-2-s2 §2.3). The main line logged a caveat, then motivated proof compression with "latent composition… the proof analogue of our latent two-hop result".
2. **Usage ≠ replacement.** The eagent's breakdown (never-used lemmas .25 vs .27) predicted H5's null, but H5 was run expecting a gain.
3. **Generative sleep leaves representations unchanged** (eagent), yet the main line kept the mandated generative p3a recipe for C-sleep.
4. **Construction's GSM cost comes from neuron removal, not from its units firing** (fcombo §6.4). The main line generalized to "Construction as a memory doesn't compose with anything". But chain/consol-2's 24-layer gated construction composes with an in-context ◇ (78.7%) and stacks (⊛ kept at 81.7%).
5. **Keys exist, and a nearest-centroid classifier beats the units by ~20 points** (fedit).
6. **λ trades latent multi-hop for general ability** (fcombo: mentor_mentor .88→.84→.75).
7. **Only ~7% of fact-input energy is writable** (facts-opus-2-s2). This fits the weaker separation on proofs (clean-up kept 85% of wake-input energy and 43% of general, vs 96/62 on facts), but the two were never connected.
8. **On harder material, wake coverage limits accuracy, not sleep** (facts-opus-1).
9. **Loop detection needs evidence integrated over time** (crep §6). **Recall should be keyed on role, not glyph** (chain §5).
10. **Abstention is calibrated behaviour.** wo-widen-s2's refusal is counted as a failure in the main line's "1/4".
11. **Consistency checks have a shared blind spot.** facts-opus-2-s2 showed cycle checks accept errors that undo themselves; the read-back agents' "verified = consistent across phrasings" has the same gap.

## 8. Tensions and contradictions

- **Matching activations works for rules but fails for facts.** consol-2 and chain regress activation→activation and get phrasing-invariant, composable rules. The facts agents call matching teacher states the wrong target, and fedit E1 failed. Agents' untested reconciliations: read-out rank (rank 48 suffices for one rule; 160 facts are "high-rank") and teacher correctness (⊛ 73.6% vs reversal 9–14%).
- **consol-1 vs consol-2 are complementary:** phrasing 0 at 90.3% vs 27%; unseen phrasing at 10.7% vs 99.3%. No edit combines them.
- **crep:** +4 on two practice sets, −0.8 held-out.
- **chain retention:** "costs essentially nothing measurable" (GSM .19 vs .20 at 256 tokens), yet 28% vs 58% at full length.
- **The two E0c3 seeds implement carry differently.** inplace-s1: carry "linearly decodable… 1.000 already before MLP0", and ablating L1H1 drops accuracy to 0.009. inplace-s2: carry 0.77 at the layer-1 input, and "L1H1 is unused" (ablated, still 1.0). The weights-only agents assumed one mechanism ("Inferred, lower confidence: the carry").
- **Read-back graph shape:** "the world was probably generated with random mentor assignments" (rb-opus-mem2, which found an 8-person loop) vs "a set of linear mentorship chains" (rb-opus-mem2-clean). Both scored 60/60.
- **Is two-hop latent?** Closed-book, no (facts-opus-2-s2). In new-doc composition, the bridge is identified at .95 after L15 (fcombo §6.4).

## 9. The 3 things a researcher starting fresh most needs to know

1. **Formulation and keying beat machinery.** Every large jump came from changing *what* is consolidated:
   - verified content instead of raw teacher output (reversal 6% → 100%);
   - the context read-out instead of a template (unseen phrasing 10.7% → 99.3%);
   - contrastive usage instead of name generation (retrieval 0.235 → 0.509).

   A weight memory only answers from contexts that resemble its keys.
2. **Trust the agents' sighted numbers, not their blind or closed-loop predictions and not their retention checks.** Blind, simulated and transported predictions missed by 5–100 points, and retention was often checked at 256 tokens or on 40 items. Re-measure side effects at full length and across seeds (±2–4 points).
3. **The agents' caveats were predictive and are the cheapest leads.** "No better than text on never-used lemmas" foretold H5. "Not latent composition" undercuts the proof-compression rationale. "Cost from removing neurons" undercuts "construction doesn't compose". On Qwen3.5-0.8B, context is read at the answer position by full-attention layers 11/15/19.
