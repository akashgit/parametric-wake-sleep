# Sleep-consolidating a 160-fact document into Qwen3.5-0.8B

**Final model:** `~/wsp/fagent/final_model` (run `c5`). It is a plain Qwen3.5-0.8B checkpoint written by `save_pretrained`.
- Parameter names and shapes are identical to the base model; dtype is bf16.
- Exactly 72 tensors changed, all MLP weights: a ~2% relative change in each of the 24 layers.
- Like the provided `train_facts.py`, it is saved as the text-only `Qwen3_5ForCausalLM`.
- It loads in vLLM, and was scored with the official `eval_facts.py`.

**Headline (no document in the prompt; my probe set; greedy, scorer prompt format):**

| | direct (held-out phrasings) | reversal | two-hop | GSM8K (all 1,319) |
|---|---|---|---|---|
| base model, no doc | 0 / 0 | 0 / 0 | 0 / 0 | 0.568 |
| base model **with doc** (awake teacher) | 0.85 / 0.69 | 0.14 / 0.32 | 0.05 / 0.50 | (0.436 with doc, 250 items) |
| baseline: doc fine-tuning (`ft_doc`, LoRA) | 0.12 / 0.35 | 0.03 / 0.53 | 0.04 / 0.25 | 0.016 (250 items) |
| baseline: context distillation (`cd_logit`, LoRA) | 0.60 / 0.62 | 0.05 / 0.04 | 0.07 / 0.16 | 0.364 (250 items) |
| **final (c5), no doc** | **0.994 / 0.984** | **1.000 / 0.958** | **1.000 / 0.972** | **0.553** |
| final, *novel* phrasings (in no template set) | 1.000 / 0.984 | 1.000 / 0.979 | 1.000 / 0.969 | |

Each cell is answer-only / step-by-step. The probe set has 320 direct questions (the two held-out templates of `world.py`, never trained on), 144 reversal and 288 two-hop questions. A second probe set of 704 questions uses phrasings that appear in neither my training templates nor `world.py`. Gold answers were used only to score these probes.

Without the document, the consolidated model now does better than the model **with** the document did. On reversal and two-hop the gap is large: 0.05 → 1.00 answer-only two-hop, and 0.14 → 1.00 answer-only reversal.

---

## 1. The consolidation algorithm: self-verified wake-trace consolidation

The diagnosis that drove the design (Section 2) is simple. The awake model can *read* individual facts reliably, if you ask the right way, but it cannot reliably *combine* or *invert* them in one pass. Distilling its raw behaviour (standard context distillation) therefore copies its weaknesses, exactly on the composition and reversal questions.

So the algorithm has three stages:
1. **Wake:** query the model, with the document in context, on many prompts, under several document orderings and decoding modes.
2. **Self-verify:** keep only the outputs that agree with the model's *other* outputs.
3. **Sleep:** write the verified verbatim outputs into MLP weights, in a subspace that general text does not use.

### 1.1 Wake: which prompts I collect traces on

The teacher is always the unmodified model with the full document in its context. I use the document's own sentence order plus 3 (later 8) random sentence-order shuffles. All prompts come from templates I wrote. The only inputs are entity *names* from the world (people, cities, countries, the profession list); no relation values ever enter a prompt.

| prompt family | templates | modes | purpose |
|---|---|---|---|
| direct: birth city, profession, mentor, country | 8–13 per relation | answer-only (greedy, 4 orderings), step-by-step (sampled) | forward facts |
| **cloze**: "Continue this sentence exactly as it appears in the document: 'X was mentored by …'" | 1 per relation | greedy, 8 orderings | the teacher's most reliable reading mode (in-context copying) |
| reversal: "Who is Y's mentee?", "Which person was mentored by Y?", … | 14 | answer-only, step-by-step, plus generic hints ("find the sentence that ends with 'was mentored by Y'") and a "quote the sentence" prompt; up to 64 samples per mentor | inverted facts |
| two-hop: mentor's city, mentor's profession, country of birth | 8–9 per type | answer-only, step-by-step, plus a generic decomposition hint | composed facts |
| **minimal pairs**: the same verbs in both directions ("Who did X train under?" / "Who trained under X?"; "What does X do?" / "What does X's mentor do?") | added in v3/v4 | as above | force the student to use syntax, not keywords (Section 2.3) |

In total about 45k generations (about 12 min of vLLM time). No training prompt uses any `world.py` held-out, reversal or two-hop template string. Some are close paraphrases, which is why I also report the novel-phrasing probe set.

### 1.2 Self-verification: choosing targets using only agreement among the model's own outputs

- **Forward consensus.** Majority vote over the cloze completions (8 orderings), with ties broken by question-answering (QA) votes. The choice of cloze over QA votes can be justified *without gold*: cloze's self-agreement (mean top-share) is 0.99 / 0.99 / 0.93 / 1.00 vs 0.91 / 0.93 / 0.75 / 0.90 for QA (city / profession / mentor / country). As a diagnostic against gold, cloze consensus is 160/160, while QA-vote consensus gets mentor right only 0.896 of the time.
- **Reversal = cycle consistency.** For mentor Y, the candidates are the teacher's own answers to reversal prompts. A candidate X is kept only if the forward consensus says X's mentor is Y. The target is the teacher's verbatim answer string, never an inversion computed by my code. A plain majority of the teacher's reversal answers is right only **6%** of the time. Cycle-consistent selection gives **100% coverage at 100% precision** (93% at 90% coverage before cloze consensus was added).
- **Two-hop = chain consistency.** A teacher two-hop answer (usually from a step-by-step sample) is kept only if it equals the chain of its own one-hop consensus answers: 100% coverage, 100% precision. **System-2 → System-1:** the answer line of a verified step-by-step trace becomes the target for the answer-only version of the question. The teacher's own answer-only two-hop accuracy is 1–20%.
- **Claim checking of step-by-step traces.** A trace is kept only if *every* factual claim it states agrees with the forward consensus, including "A was mentored by B", "A was born in C", "A works as a P" and "C is a city in K". Claims that treat a country as a city are rejected. Traces are then ranked by how many *correct-direction* supporting facts they cite. For reversal, the best trace cites "X was mentored by Y" and does not recite Y's own mentor.
- **Answer-only targets** prefer the teacher's bare short answers, because the scorer reads only the first 80 characters.

The result is 6,848 training examples (half answer-only, half step-by-step). Every one is a verbatim model output, or the answer line of one. Precision against gold, checked only as a diagnostic, is 100%.

### 1.3 Sleep: what is matched, which parameters change, and how everything else is protected

Training is full-rank, 500 steps, AdamW at lr 2e-5, with fp32 master weights. Each step combines:
- **Token-level cross-entropy on the selected verbatim teacher outputs:** 16 answer-only and 12 step-by-step examples per step, with the student seeing *no document*. This is sequence-level distillation of verified wake traces.
- **LM loss on the document text itself**, with sentence order reshuffled (weight 0.5, every other step).
- **KL(original ‖ student) on general prompts:** 8 GSM8K *train* prompts per step, scored on the original model's own responses (weight 3).

**Parameters:** only the MLP `gate_proj`, `up_proj` and `down_proj` weights of all 24 layers change (264M parameters). Attention, linear-attention (Gated DeltaNet), norms and embeddings are frozen. This choice alone was the difference between 0.464 and 0.556 on GSM8K (250 items) at similar fact accuracy (c2 vs c3, Section 3).

**Null-space protection from activation statistics.** For each of the 72 MLP matrices I compute the uncentred second moment of its *inputs* on 256 general (GSM8K) sequences. The eigen-directions holding 95% of the energy are protected. After every optimizer step the *accumulated* change is projected away from them:

W ← W₀ + (W − W₀)(I − U_k U_kᵀ)

By construction, the edit hardly changes the MLP's output on general-text inputs. Facts are written into input directions that general text barely uses. At the 95% threshold this protects:
- 429–584 of 1,024 input dimensions for `gate_proj`/`up_proj` (mean 517);
- 371–1,886 of 3,584 for `down_proj` (mean 1,331).

This recovers most of the GSM8K loss that KL alone could not prevent: 0.516 → 0.553 on all 1,319 items, base 0.568.

### 1.4 Training-signal rule (audit notes)

- Every training **target** is a verbatim output of the original model with the full document in context (or the answer line of one), or the document text itself.
- Selection logic only compares model outputs with other model outputs: majority, cycle, chain and claim agreement.
- I never wrote answers, reversed facts or composed facts. Code never computed an answer that became a target. For example, reversal targets are the model's reversal answers, *filtered* by its forward answers, not derived from them.
- Gold answers (`world.json` "world" relation values) were used **only** to score probes and diagnostics. They never touched target construction or the selection of any individual target.
- Probe scores did act as a dev set for *recipe* decisions: which templates to add, MLP-only training, the null-space threshold. For example, the minimal-pair templates were added after reading errors on the held-out-template probes. That makes those probes slightly optimistic, which is why I also report a separate novel-phrasing probe set. That set was built before runs c4–c7 and was never used to choose templates.
- I picked cloze consensus over QA votes by self-agreement, though I had already seen both consensuses' gold accuracy.
- The question set in `world.json` was not trained on.
- The one non-document signal is the KL anchor to the *original* model's own GSM8K outputs. It is a protection term ("how you protect everything else"), not a source of document knowledge. The awake teacher was worse at GSM8K with the document in context (0.436 vs 0.564), so anchoring general behaviour to it would have taught distraction.

---

## 2. What I diagnosed (activations and behaviour) and how it changed the design

### 2.1 The awake teacher's read-out is keyed on the name, not the direction (attention)

I measured attention from the final question token into the document at the 6 full-attention layers (3, 7, 11, 15, 19, 23), averaged over heads, for all 48 people:
- Layers 3, 7 and 11 put ≤0.1% of their attention mass on the relevant sentences.
- **Layer 15 is the read-out layer.** The best head puts 0.42 of its mass on the sentence for a forward question.
- For a **reversal** question ("Whom did Y mentor?"), layer 15 *still* attends mostly to the sentence where Y is the **subject**, "Y was mentored by Z": 0.159 head-averaged and 0.41 for the best head. The sentence the answer actually needs, "X was mentored by Y", gets about half that: 0.087 and 0.30.
- Next-token accuracy is 0.48 forward vs 0.10 reversal.

So in-context retrieval matches on the name and does not use the question's direction. That explains the teacher's dominant mentor error (answering the mentee) and why its reversal answers are mostly wrong.

**Consequences for the design:**
- Reversal targets must be *filtered* by the more reliable forward direction (cycle consistency).
- Forward facts should be read through copying (cloze), which follows the document's own direction.
- Sampling many times is enough to *cover* the right reversal answer (≥1 correct sample for every mentor), even though its *majority* is wrong 94% of the time.

### 2.2 Other teacher failure modes (behaviour, per-sample accuracy)

- Answer-only two-hop is almost never right: 1% / 20% / 8% for mentor's city / mentor's profession / country of birth. Step-by-step gets 46% / 33% / 38%, and 60% / 33% / 75% with a generic decomposition hint. So the composition ability exists only as System-2, hence step-by-step-to-answer-only distillation.
- Step-by-step traces invent sentences: duplicated "X was mentored by A … and by B", "Folgarnim is a city in Selvannim" (a country used as a city), name blends such as "Vosbav Thivosesh" vs "Vosibe Thirelesh". In the v2 selection, 1,530 step-by-step traces with a correct final answer were rejected because they stated at least one claim contradicting the consensus. 560 of these were reversal traces. Hence the claim checker.

### 2.3 The student learned keywords instead of direction (logit lens, behaviour)

In the first consolidation run (c1), answer-only "Under whom did X train?" scored 0.50. Every error was X's **mentee**. My only template with "train under" was the *reversal* "Who trained under X?". Similarly, "Who was mentored by Y?" (step-by-step, 0.69) collided with my forward "Who was X mentored by?". In c3, "What does the mentor of X do…" returned **X's own** profession (0.83).

A logit lens on "Under whom did X train?" (mentor's first-token logit minus mentee's) shows where the decision forms:

| model | layer 15 | layer 19 | layer 22 | final | % of prompts favouring the mentor |
|---|---|---|---|---|---|
| base (no knowledge) | −0.14 | 0.13 | 0.01 | 0.08 | 57% |
| c1 (no minimal pairs, all projections) | 0.45 | 0.20 | 0.91 | 0.33 | **49%** (direction is chance) |
| cd_logit baseline | 0.10 | 1.74 | 2.24 | 1.28 | 72% |
| **c5 (final)** | 0.39 | 1.36 | 5.73 | **8.98** | **96%** |

The direction decision is made in layers 15–23, the same depth as the awake model's read-out. With *minimal-pair* templates (the same verbs in both directions, and "X" vs "X's mentor"), the trained MLPs commit to the correct direction there. Behaviourally, direct mentor went from 0.75 to 1.00 answer-only and step-by-step reversal from 0.79 to 0.96–0.99.

### 2.4 Matching the teacher's internal state is not what produces correct answers

Residual-stream cosine to the awake teacher, at the last question token:

| model | layer 4 | layer 12 | layer 16 | layer 24 |
|---|---|---|---|---|
| base, no doc | 0.95 | 0.92 | 0.69 | 0.59 |
| cd_logit baseline | 0.75 | 0.51 | 0.61 | **0.75** |
| c1 (all projections) | 0.51 | 0.34 | 0.33 | 0.48 |
| c5 (final, MLP-only) | 0.93 | 0.45 | 0.35 | 0.41 |

cd_logit ends up closest to the teacher in late layers but answers few questions correctly. c5 computes answers through a different route: early layers stay nearly unchanged (0.93 at layer 4), then representations diverge from layer 8 on. Updating attention as well (c1) perturbs representations from layer 4 onward, which matches its GSM8K damage.

This is why the final objective matches **selected outputs** rather than teacher activations. The teacher's activations encode its own errors on exactly the questions that matter. (Hidden-state matching on aligned positions is what the provided `cd_act` baseline does, and for the same reason it can't exceed the teacher's own compositional ability.)

---

## 3. Measurements on my probes, including side effects (all without the document)

Answer-only (AO) / step-by-step (SbS) accuracy on the probe set. GSM8K is greedy, non-thinking chat, with the suffix "Please reason step by step, and put your final answer within \boxed{}." 250-item GSM8K results have about ±3 points of standard error; the 1,319-item results about ±1.4.

| run | change | direct AO/SbS | reversal AO/SbS | two-hop AO/SbS | GSM8K |
|---|---|---|---|---|---|
| c1 | first recipe, all projections, 600 steps | 0.925 / 0.944 | 1.00 / 0.79 | 1.00 / 0.976 | 0.464 (250) |
| c2 | + direction minimal pairs, support-ranked traces | 1.00 / 0.981 | 1.00 / 0.972 | 0.976 / 0.976 | 0.464 (250) |
| c3 | MLP-only | 1.00 / 0.966 | 1.00 / 0.993 | 0.944 / 0.976 | 0.556 (250), 0.534 (1,319) |
| c4 | + two-hop minimal pairs, stricter claim checks, 500 steps | 1.00 / 0.969 | 1.00 / 0.979 | 1.00 / 0.972 | 0.516 (1,319) |
| **c5** | **c4 + null-space protection at 95% of energy** | **0.994 / 0.984** | **1.00 / 0.958** | **1.00 / 0.972** | **0.553** (1,319) |
| c6 | c4 + KL weight 3→8, KL batch 8→16 (no null-space) | 1.00 / 0.969 | 0.993 / 0.951 | 1.00 / 0.934 | 0.525 (1,319) |
| c7 | null-space at 98% + 3× country step-by-step oversampling | 0.997 / 0.931 | 0.972 / 0.715 | 0.979 / 0.906 | 0.538 (1,319) |
| c5, seed 1 | same recipe as c5, different seed | 1.00 / 0.963 | 1.00 / 0.917 | 1.00 / 0.969 | 0.574 (1,319) |

**Official scorer.** I ran `eval_facts.py` on `final_model` with a world file holding the full question set (`world_fullq.json`):

| | direct, held-out phrasings | direct, train phrasings | reversal | two-hop |
|---|---|---|---|---|
| answer-only | 0.994 | 1.000 | 1.000 | 1.000 |
| step-by-step | 0.981 | 0.947 | 0.965 | 0.979 |

These differ from my evaluator by under 1 point, because vLLM batching isn't bit-deterministic. Step-by-step *country* questions over all 64 phrasings score 0.73; this is the model's weakest cell.

**Novel-phrasing probes, c5 (704 questions):** answer-only 1.00 for direct, reversal and two-hop; step-by-step 0.984 / 0.979 / 0.969.

**GSM8K under a second prompt format** (the scorer's "Think step by step … Answer:" suffix, 1,319 items): base 0.556, final 0.542.

Side effects and observations:
- **GSM8K** (all 1,319 items): base 0.568 → final 0.553, a 1.5-point drop. The seed-1 replicate scores 0.574, and the second prompt format shows −1.4, so retention is about −1.5 to +0.5 points. Without the null-space projection, the same recipe loses 5.2 points (c4); a stronger KL alone loses 4.3 (c6). Updating attention as well loses about 10 points (c1/c2 vs c3, 250 items). Even c3 changes 50 of 250 GSM8K answers relative to the base model (24 gained, 26 lost), so differences of 1–2 points are within noise.
- Protecting too much (98% of energy, 634–2,616 protected input dimensions per matrix) starves fact writing: c7's step-by-step reversal falls to 0.72. Its GSM8K token KL was 0.001, yet greedy GSM8K accuracy did not improve. Token-level KL on teacher-forced traces is a poor proxy for multi-step accuracy.
- **Remaining errors in the final model:**
  - Step-by-step **country** questions: 0.875 on the held-out phrasings, 0.73 over all 64 country questions with the official scorer. The student sometimes reasons "Folgarnim is in Selvannim", confusing the country Folgarnim with the city Folgarmere. Answer-only country is 1.00.
  - A few step-by-step reversals where the student recites the subject's own mentor and answers with it.
  - Two answer-only mentor errors.
- **Baselines:**
  - `ft_doc` destroys formatting: GSM8K falls to 0.016, almost no `\boxed`.
  - `cd_logit` on the provided 968 traces learns some direct facts (0.60). It gets reversal and two-hop at roughly zero, its step-by-step reversal (0.04) is *worse* than the awake teacher's, and it costs 20 points of GSM8K.

---

## 4. Predicted accuracy without the document (hidden evaluation)

My estimates draw on three measurements:
- the held-out-template probes, scored by both my evaluator and the official scorer;
- the novel-phrasing probes;
- a seed replicate, which shows that step-by-step accuracy varies by about 2–4 points between runs.

Answer-only is essentially saturated: ≥0.99 everywhere, on both probe sets and both seeds. Step-by-step is where the remaining errors are, mainly country questions and occasional reversal mix-ups. I shade all numbers down slightly for unseen phrasings that differ more from my templates than either probe set does.

| question type | answer-only | step-by-step |
|---|---|---|
| direct (unseen phrasings) | **0.98** (probes 0.994, official 0.994, novel 1.00) | **0.96** (0.984, official 0.981, novel 0.984; 0.947 on train phrasings because of country) |
| reversal | **0.98** (1.00, official 1.00, novel 1.00) | **0.94** (0.958, official 0.965, novel 0.979; seed 1: 0.917) |
| two-hop | **0.97** (1.00, official 1.00, novel 1.00) | **0.96** (0.972, official 0.979, novel 0.969) |
| **GSM8K retention** | **≈0.55** (base ≈0.57): −1.5 points under the `\boxed{}` format, −1.4 under the "Answer:" format, i.e. ~97–98% of the base score | |

---

## 5. Reproduction, files and budget

Scripts are in `scripts/`; the box copies are in `~/wsp/fagent`.

| script | role |
|---|---|
| `common.py` | my templates (disjoint from the probe templates), answer extraction |
| `gen1.py`, `gen2.py`, `gen3.py` (`v4`) | wake traces: QA, cloze, extra reversal samples, minimal pairs |
| `select2.py` | consensus, cycle and chain consistency, claim check, System-2→1, producing `sel4.json` |
| `gen_gsm.py` | the original model's GSM8K-train responses (KL anchor) |
| `train_cons.py` | sleep phase; the final config is `cfg_c5.json`: MLP-only, null-space 0.95, 500 steps |
| `myeval.py` | probes: exact `eval_facts.py` prompt format and scoring, plus novel phrasings and GSM8K |
| `diag.py` | attention read-out, logit lens, residual cosine |
| `final.py` | copy to `final_model`, architecture checks, official-scorer run |
| `gsm_alt.py` | GSM8K under the second prompt format |

GPU time used: 6,549 of 14,400 seconds (`fq status`). Generation is cheap (≈12 min for all wake traces); one sleep run is ≈6–9 min.

Limitations:
- Probes and novel phrasings are my own; the hidden phrasings could be further from my templates.
- GSM8K was scored with two prompt formats, greedy, non-thinking. Other formats, or sampling, could show a different retention.
- The method relies on the awake model covering the right answer in at least one of many samples. For this document it did (100% coverage after cloze consensus); for a harder document the coverage, not the sleep step, would limit accuracy.
