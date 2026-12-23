# Sleep-consolidating a document into Qwen3.5-0.8B

**Deliverable:** `~/wsp/fagent/final_model`
- A plain merged Qwen3.5-0.8B checkpoint (`Qwen3_5ForCausalLM`, 24 layers, written with `save_pretrained`; the same format `train_facts.py` produces). It loads in vLLM.
- It is byte-identical to run **v5b** below (md5 `905883ec…`).
- On the official scorer (`eval_facts.py final_model world.json`, no document) it gets 1.00 on every direct relation, in both answer-only and step-by-step mode.

## TL;DR

**Predicted accuracy with no document in the prompt** (my held-out probe numbers are in brackets):

| question type | answer-only | step-by-step |
|---|---|---|
| direct, unseen phrasings | **0.95** [0.988] | **0.96** [0.997] |
| reversal ("whom did Y mentor?") | **0.93** [1.000] | **0.90** [0.969] |
| two-hop (mentor's city, birth country, mentor's job, …) | **0.90** [0.955] | **0.93** [0.993] |
| **GSM8K retention** | **≈0.54, i.e. ≈100% of base** [0.548 vs base 0.547, full 1319-item test] | |

**Same probe set, other models:**

| model (no doc unless stated) | direct L / C | reversal L / C | two-hop L / C | GSM8K |
|---|---|---|---|---|
| base model, no doc | 0 / 0 | 0 / 0 | 0 / 0 | 0.547 |
| **awake** model, doc in prompt (scorer's `--doc` format) | 0.88 / 0.64 | 0.10 / 0.24 | 0.02 / 0.34 | – |
| baseline `ft_doc` (LoRA, 400 steps) | 0.08 / 0.40 | 0.04 / 0.53 | 0.06 / 0.25 | **0.001** |
| baseline `cd_logit` (LoRA, 400 steps, provided traces) | 0.54 / 0.39 | 0.03 / 0.03 | 0.06 / 0.19 | 0.408 |
| **final (v5b)** | **0.988 / 0.997** | **1.00 / 0.969** | **0.955 / 0.993** | **0.548** |

L = answer-only, C = step-by-step. Without the document, the consolidated model beats the original model *with* the document, most of all on inverse and two-hop questions, and it keeps grade-school math intact.

**The algorithm in one paragraph.**
- *Wake.* The model, with the document in its context, is questioned about every entity: forward, inverse and compositional relations, in many phrasings and both answer formats.
- *Making those answers reliable* uses only the model's own signals:
  - retrieval-focused prompts;
  - self-consistency votes;
  - **Bayes inversion of the model's own forward likelihoods** for the inverse relation, which the awake model cannot produce by asking;
  - chaining its verified beliefs for compositions;
  - a claim checker that throws away rationales contradicting those beliefs.
- *Sleep.* The doc-free model is distilled on the verified traces. Only the MLPs change, through a LoRA whose input side is **projected off the dominant subspace of general-text MLP activations** (null-space constraint from activation statistics). Without it GSM8K drops 8.5 points; with it, essentially 0.

---

## 1. The consolidation algorithm

### 1.1 Wake: prompts, teacher signals, verification
All training targets are outputs, logits or sampled-answer statistics of the frozen model **with the full document in its context**. My code only chooses prompts and selects or filters among the model's outputs. Gold answers from `world.json` are used only to print diagnostics. (Scripts: `scripts/wake.py`, `scripts/wake_mentee.py`.)

1. **Self-generated query curriculum.** For every entity named in the document (48 people, 16 cities), I wrote 6–14 question phrasings for each of 12 relation types:
   - 4 forward: birth city, profession, mentor, country of a city.
   - 1 inverse: mentee.
   - 7 compositions: mentor's city, mentor's profession, mentor's mentor, birth country, mentee's city, mentee's profession, mentor's birth country (3 hops).

   Each phrasing is used with both of the scorer's suffixes (answer-only and step-by-step). I wrote the questions; the model writes every answer. The probe phrasings of §3 are never used for training.
2. **Retrieval-focused wake prompt.** The system prompt holds:
   - the full document;
   - then "the facts most relevant to the next question": the document sentences that mention the queried entity (plain string match);
   - then a style instruction: answer as someone who knows the facts; for step-by-step, one short sentence per fact, then `Answer: ...`.
3. **Self-consistency beliefs.** For each (relation, entity), ~30 responses are pooled: 10 phrasings × (greedy answer-only + 2 sampled step-by-step). The majority answer is the teacher's *belief*. Single responses are only 74–88% correct, but **the vote is 100% correct for all 160 forward facts**.
4. **Inverse relation by Bayes inversion.** The awake model can't answer "whom did Y mentor?" (§2.2), but its forward conditional is reliable. So

   p(Z | mentor = Y) ∝ p_T(Y | doc, "Who mentored Z?"), with a uniform prior over Z.

   p_T is a product of two teacher experts:
   - (a) the exact log-likelihood of the name Y under the teacher's logits (HF forward pass with the doc in context, one phrasing);
   - (b) the teacher's empirical answer distribution over the ~30 responses of step 3 (Laplace-smoothed).

   Expert (b) is primary and (a) breaks ties. This gives 48/48 inverse beliefs.
5. **Compositions by chaining the teacher's own beliefs**, e.g. mentor_city(X) = city(belief_mentor(X)). Chains through the forward relations are 100% correct.
6. **Evidence-focused re-asking, which produces the actual targets.** Every phrasing of every query is asked again:
   - greedy answer-only, plus 3 sampled step-by-step answers (8 for mentee queries);
   - with the highlighted sentences now being those that link consecutive entities on the belief chain (e.g. "X was mentored by M." and "M was born in C."), again picked by string match on the teacher's beliefs.

   A response becomes a target only if its final answer equals the belief. If no answer-only response agrees, the target is the belief string itself (a teacher output). Mentee queries get one extra targeted pass whose system prompt adds a neutral wording note ("'A was mentored by B' means B mentored A"). This raises teacher agreement from 0.24 to 0.32 and adds 963 verified rationales.
7. **Trace hygiene.** Every relational claim in a model-written rationale is extracted with regexes over the known entity names: mentored by / mentor of / mentee of / trained under / X's mentor is …; born in; city in. The trace is dropped if any claim contradicts the teacher's verified forward beliefs. **65% of the step-by-step mentee rationales that reach the right final answer state a wrong-direction fact on the way** (e.g. "Y was mentored by Z. Answer: Z"). Training on them would write false forward facts.
8. **Retention traces.** The teacher (doc in system prompt) solves 1000 GSM8K-*train* problems. The greedy solution is kept only if it agrees with at least 2 of 3 samples (self-consistency, no gold): 425 kept, with the teacher's top-20 log-probs at every token.

**Output of the wake stage:** after hygiene, roughly 10k doc-free training examples (≈5k answer-only, ≈4–5k short step-by-step rationales, 126 "tell me about") plus 425 retention traces. A typical step-by-step target is *"Wenka Baveshsel was mentored by Garcor Quovosbav, and Garcor Quovosbav was born in Rukwenwick. Answer: Rukwenwick"*. Sibling phrasings of a query that lack a verified rationale borrow one from another phrasing of the same query.

### 1.2 Sleep: what is matched, which parameters change, how the rest is protected
(Script: `scripts/train.py`, `BASE` config with the v5b overrides: `null_frac=0.75`.)
- **Student:** the same weights, with no document. The prompt is only the question plus the scorer's suffix, in non-thinking chat format.
- **Losses:**
  - Cross-entropy on the verified teacher responses (sequence-level distillation) for all fact queries.
  - Token-level KL (cross-entropy) to the doc-conditioned teacher's top-20 distribution on the GSM8K traces, weight 1, 600 traces per epoch.
- **Parameters:** LoRA r=64 / α=128 on the **MLP projections (gate, up, down) of all 24 layers**. Attention, Gated-DeltaNet and embedding weights are frozen. The adapter is merged at the end, so ΔW = BA is folded into the MLP weights.
- **Null-space protection from activation statistics:**
  - Before training, I accumulate the uncentered second moment Σ = Σ xxᵀ of the inputs to every MLP projection over 200 GSM8K traces (prompt plus solution, ≈80k tokens).
  - After every optimizer step, each LoRA input matrix is projected: A ← A(I − U_k U_kᵀ), where U_k are the top 75% eigen-directions of that layer's Σ.
  - The merged update therefore acts only on directions that general text barely uses: 98.4% / 99.2% of general-text energy at gate / down inputs is protected. Fact queries about the made-up names still have ~7% of their input energy outside that subspace, and that is enough to store the facts (§2.3).
- 3 epochs, batch 32, AdamW at 2e-4 with cosine decay, ≈900 steps; about 6 minutes on an H100.

### 1.3 Why this design
- **Distilling the awake model's raw answers copies its errors.** The awake model gets 0.10 on reversal and 0.02 on answer-only two-hop, so standard context distillation on such questions teaches mostly wrong targets (`cd_logit`: 0.03 / 0.06). Sleep can beat wake only if wake answers are made *reliable* first. Votes, retrieval, Bayes inversion, chaining and verification do that, using only the model's own signals.
- **Inverse and compositional knowledge must be practised explicitly.** A doc-free network doesn't derive "Y mentored Z" from "Z was mentored by Y" (the reversal curse), and it doesn't compose two stored facts in one forward pass (§2.3). So the sleep curriculum replays the inverse and composed queries directly, in many phrasings. It also replays short rationales, so step-by-step mode has a non-hallucinating format.
- **Facts go into the MLPs; general computation is protected by a null-space constraint.** The ablation (§3) shows that MLP-only training plus projecting the update off general-text activation directions takes the GSM8K change from −8.5 points (v4c) to +0.1 (v5b), at no cost to direct or reversal accuracy.

---

## 2. What I diagnosed along the way (behaviour and activations)

### 2.1 The awake model on held-out probe phrasings

| document placement | direct L / C | reversal L / C | two-hop L / C |
|---|---|---|---|
| none | 0 / 0 | 0 / 0 | 0 / 0 |
| user turn (scorer's `--doc` format) | .88 / .64 | .10 / .24 | .02 / .34 |
| system prompt | .93 / .65 | .08 / .14 | .02 / .43 |

Step-by-step is *worse* than answer-only on direct questions: the model writes long "scan the text" rationales and invents sentences (e.g. a second, wrong mentor). This is why the step-by-step targets are restyled to be short.

### 2.2 Why the inverse needs Bayes inversion
- **In-context inversion fails.** With the retrieval prompt, the majority vote on "whom did Y mentor?" is correct **4%** of the time (single answer-only responses 5%, step-by-step 17%), even though "Z was mentored by Y" is among the highlighted sentences. The model returns Y's *mentor*.
- **Generative re-encoding fails the same way.** Asked to rewrite each document sentence so it starts with the entity that currently comes last, the model turns "A was mentored by B" into "B was mentored by A" for **48/48** mentor sentences (and "C is a city in K" into "K is a city in C"). A cycle-consistency check (rewrite back, compare with the document) *accepts* 93 of 101 such rewrites, because the argument swap undoes itself. I dropped this path.
- **The forward direction is reliable, so Bayes inversion works.** The argmax of the teacher's likelihood p_T(Y | "who mentored Z?") is right for 44/48 Z from one phrasing, and the 30-response vote is right for 48/48. Bayes inversion gives 45/48 from the likelihood alone, 48/48 from the vote alone, and 47/48 from the product.
  - *Caveat:* I chose "vote primary, likelihood tie-break" after seeing these diagnostic numbers. The a-priori reason (30 responses over 10 phrasings vs one phrasing) holds, but the product rule would have cost one person (≈2% reversal).
- **Re-asking agreement:** 0.73–0.81 on forward queries, 0.55–0.72 on forward compositions, and only 0.25–0.32 on mentee queries. Without belief filtering and hygiene, the inverse targets would be mostly wrong.

### 2.3 Activations of the final model (`scripts/diag.py`)
Setup: 40 probe questions per type, answer-only prompt, last prompt token, logit lens with the final norm.
- **Where the answer appears (logit lens, fraction with the gold first token at top-1):**
  - Direct questions: the student reaches 0.17 at layer 23 and 0.20 at the output. This understates its accuracy: on direct questions it usually begins by restating the subject ("X was born in …"), so the answer is not the first token (top-10 at the output is 0.75). The awake teacher is at 0.75 at the output.
  - Reversal: student 0.20 at L22, 0.65 at L23, 0.98 at the output. Awake teacher: 0.08 at the output.
  - Two-hop: student 0.25 at L22, 0.60 at L23, 0.93 at the output. Teacher: 0.08.

  In every case the answer becomes decodable only in the last ~4 of 24 layers, both for facts read from context and for facts recalled from weights.
- **The bridge entity in two-hop.**
  - The awake teacher's output distribution puts the *bridge* (e.g. the mentor's name) in the top-10 for 80% of two-hop questions. Asked "where was X's mentor born?", it answers the first hop instead of composing, which explains its 2% two-hop accuracy.
  - The consolidated student puts the composed answer at top-1 93% of the time, while the bridge is in the top-10 only 22% at L23 and 32% at the output.
  - So answer-only two-hop is solved by a stored direct association, not by latent composition in a single pass. That is why the curriculum must replay compositions explicitly; true composition appears only in step-by-step mode, which chains recalled facts in text.
- **Residual-stream alignment with the awake teacher.** I measured the cosine between the student's last-token residual (no doc) and the awake teacher's (doc in context).
  - In layers 12–24 it is *lower* than the base model's (e.g. layer 17, reversal: 0.42 vs 0.75; final layer, two-hop: 0.44 vs 0.62).
  - The student does not imitate the teacher's internal state. On inverse and compositional questions that state encodes a wrong answer, so hidden-state matching (the `cd_act` baseline) is the wrong target for exactly these question types.
- **Where the weights changed.** ‖ΔW‖/‖W‖ is 4–9% per MLP matrix, spread across all 24 layers, largest in up_proj and peaking in layers 9–13. All other weights are unchanged.
- **Null-space budget (mean over layers): share of general-text energy in the protected subspace, and share of fact-query MLP-input energy inside that same subspace.**

  | protected fraction of dims | gate/up inputs: general / fact | down inputs: general / fact |
  |---|---|---|
  | 25% | .875 / .680 | .916 / .691 |
  | 50% | .951 / .820 | .971 / .836 |
  | 75% | .984 / .924 | .992 / .932 |

  The fact queries mostly reuse general directions. At 75% only ~7% of their input energy is writable, which is still enough for 600+ facts, but it is why answer-only two-hop dips slightly at 75% (0.955 vs 0.993 at 50%).

### 2.4 Failure modes found in the student, and fixes
- **Surface-cue direction confusion.**
  - After v2, the held-out phrasing "Under whom did X train?" was answered with X's *mentee* 100% of the time, because its words match the mentee phrasing "Who trained under X?". Adding phrasings with the preposition first in both directions ("By whom was X mentored?" / "To whom was X a mentor?", still with teacher targets) fixed it (0% → ≈96%).
  - A residual 4–6% of answer-only "Who was X's mentor?" still returns the mentee. Dropping the look-alike mentee phrasing "Whose mentor was X?" did *not* help (v7a), so this is diffuse mentor/mentee interference. Step-by-step mode resolves it (0.99–1.0).
- **Contaminated rationales:** handled by the trace hygiene in §1.1.7.
- **Step-by-step rationales are necessary.** Without them (v3b), step-by-step reversal and two-hop collapse to 0.51: the student falls back to the base model's "scan the text" style and confabulates. The targeted mentee wake pass lifts step-by-step reversal from 0.85 (v3a) to 0.97 (v5b).
- **A KL anchor toward the doc-conditioned teacher is not a reliable protector.** That teacher is itself worse at math (0.52–0.53 vs 0.55–0.58 without the doc), and a stronger KL weight made GSM8K *worse* (v3c). The null-space constraint is what protects math. The KL at weight 1 still helps slightly when the constraint is on (v5a 0.531 vs v5c 0.520).

---

## 3. Measurements on my own probes, including side effects

**Probe set** (`scripts/common.py: PROBE_T`), never used in training:
- direct: 2 held-out phrasings × 160 facts;
- reversal: "Whom did Y mentor?" / "Who was mentored by Y?" × 48;
- two-hop: mentor's city / birth country / mentor's profession × 2 phrasings × 48.

That is 704 questions per mode. Scoring uses `eval_facts.hit` / `final_part`, the scorer's suffixes, greedy decoding, non-thinking chat, and 32 / 384 max tokens. **GSM8K** uses "reason step by step … \boxed{}", greedy, 1024 tokens. The base model gets 0.547 on the full 1319-item test (marked 1319 below) and 0.576 on the first 250 items (marked 250, used for the early runs).

| run | change vs previous | direct L / C | reversal L / C | two-hop L / C | GSM8K |
|---|---|---|---|---|---|
| v1 | all-linear LoRA; wake-v3 traces (single-phrasing Bayes: 42 inverse beliefs kept, 40 correct); GSM SFT; + doc-LM | .934 / .963 | .833 / .708 | .997 / 1.0 | .416 (250) |
| v2a | 48/48 inverse beliefs, claim hygiene, GSM KL instead of SFT | .841 / .863 | 1.0 / .823 | 1.0 / 1.0 | .372 (250) |
| v2b | MLP-only LoRA | .850 / .891 | .979 / .802 | .986 / .997 | .484 (250) |
| v2c | all-linear, ½ LR, 2 epochs | .891 / .981 | 1.0 / .729 | .865 / 1.0 | .452 (250) |
| v3a | MLP-only, no doc-LM, extra phrasings with the preposition first | .991 / 1.0 | 1.0 / .854 | 1.0 / .993 | .476 (250) |
| v3b | v3a without step-by-step traces | .988 / .963 | 1.0 / .510 | .997 / .510 | .528 (250) |
| v3c | v3a with GSM-KL weight 3 | .997 / 1.0 | 1.0 / .833 | .997 / 1.0 | .448 (250) |
| v4c | v3a + fill step-by-step phrasings | .966 / .988 | 1.0 / .917 | 1.0 / .997 | .462 (1319) |
| v4a | + null-space 25% | .950 / 1.0 | 1.0 / .917 | 1.0 / 1.0 | .514 (1319) |
| v4b | + null-space 50% | .988 / 1.0 | 1.0 / .906 | .993 / 1.0 | .522 (1319) |
| v5a | v4b + targeted mentee wake pass | .994 / .991 | 1.0 / .958 | .993 / .997 | .531 (1319) |
| **v5b (final)** | **null-space 75%** | **.988 / .997** | **1.0 / .969** | **.955 / .993** | **.548 (1319)** |
| v5c | v5a without GSM-KL | .994 / 1.0 | 1.0 / .938 | .997 / 1.0 | .520 (1319) |
| v6a | v5b, 4 epochs | .994 / .997 | 1.0 / .958 | .993 / .997 | .534 (1319) |
| v6b | null-space 65% | .994 / .991 | 1.0 / .969 | .976 / .997 | .534 (1319) |
| v7a / v7b | v5b / v5a without "Whose mentor was X?" | .981 / 1.0 · .981 / 1.0 | 1.0 / .948 · 1.0 / .969 | .944 / .993 · .990 / .990 | .544 · .517 (1319) |

**Selection rule:** among runs with GSM8K ≥ base − 1 point (≥ 0.537), take the highest mean fact accuracy. Only v5b qualifies; v5a has slightly better facts (mean .989 vs .984) but loses 1.6 GSM points. Run-to-run noise is about ±1.4 GSM points (SE on 1319 items) and about ±1–2 fact points (v5b vs v7a differ only in one phrasing).

**Final model, per relation** (answer-only / step-by-step):
- direct: city 1.0 / 1.0, profession 1.0 / 1.0, country 1.0 / 1.0, mentor .958 / .990;
- reversal: 1.0 / .969;
- two-hop: birth country .979 / .990, mentor's city .969 / 1.0, mentor's profession .917 / .990.

The answer-only misses are 4 mentor→mentee confusions on "Who was X's mentor?" and 13 compositions: 8 mentor's profession, 3 mentor's city, 2 birth country. The step-by-step misses are 3 reversal, 1 direct and 2 two-hop. On the scorer's own `world.json` direct questions (seen phrasings), the official `eval_facts.py` gives 1.00 everywhere.

**Side effects:**
- GSM8K: 0.548 vs 0.547 base. No change in answer format: `\boxed{}` present, no repetition loops. Earlier unprotected runs showed loops and arithmetic slips.
- Fact answers stay in the scorer's formats: answer on the first line in answer-only mode, short rationale ending in `Answer:` in step-by-step mode.
- Not measured: the model now answers questions about these names with short, confident, fact-recall style answers, and will probably do the same for *unknown* names (a confabulation risk shared by any consolidation method). General chat ability beyond GSM8K was not tested.

## 4. Baselines (same harness)
Both baselines were run with the provided `train_facts.py` (LoRA r=64, all-linear, 400 steps); `cd_logit` uses the provided `teacher_s1.json` traces.
- `ft_doc` destroys the chat model: GSM8K 0.001, and answer-only direct accuracy is 0.08 because it emits document-style text. Its step-by-step mode does recite document sentences, which gives 0.53 on reversal. Recitation can surface the inverse, but unreliably.
- `cd_logit` learns some direct facts (0.54 / 0.39), essentially no reversal (0.03), little two-hop (0.06 / 0.19), and loses 14 GSM points (0.408).

These match the expectation in the brief: plain document training and standard context distillation fail on exactly the inverting and combining questions.

## 5. Prediction for the hidden evaluation
- Hidden **direct** questions use phrasings I haven't seen; reversal and two-hop phrasings are also unknown. My probe phrasings resemble the brief's examples ("where was X's mentor born?", "in which country was X born?", "whom did Y mentor?"), but my design choices were made while watching these probes. So I discount them:

  | | answer-only | step-by-step |
  |---|---|---|
  | direct | 0.95 | 0.96 |
  | reversal | 0.93 | 0.90 |
  | two-hop | 0.90 | 0.93 |

- The largest risks:
  - (i) A direct phrasing that is a bag-of-words twin of an inverse phrasing; mentor questions are the weak spot (the "Under whom did X train?" failure was 0% before I covered that construction).
  - (ii) Two-hop types outside my composition list (e.g. "mentee's mentee"). Answer-only would then rely on latent composition, which the diagnostics show the student doesn't do, so expect ≤0.3. Step-by-step chaining should still mostly work.
  - (iii) Reversal answer-only is 48/48 on my probes but rests on one inverse belief per person, so any single phrasing-specific slip costs about 2 points.
- **GSM8K:** ≈0.54, i.e. no measurable change from the base model under my harness. If the official GSM8K prompt differs, I expect the same *relative* retention (≈100%, at most 1–2 points lower).

## 6. Honest notes and limitations
- **What is programmatic.** All target *content* comes from the model with the document in context: its answers, its votes, its logits. Four steps are my code, and I flag them so they can be audited:
  1. string-match retrieval of which document sentences to highlight;
  2. the Bayes inversion rule over the teacher's forward likelihoods and answer counts;
  3. chaining beliefs to choose the evidence and the expected answer for compositions;
  4. the regex claim checker.

  I wrote no answers, reversed facts or composed facts, and gold answers never built or filtered a target. I did write the question phrasings and the neutral system-prompt instructions (style, and the "A was mentored by B" wording note), which the brief allows as prompt choices.
- **Selection bias.** The design was chosen while watching probe scores on the same world, hence the discounted predictions.
- **One H100, about 2.7 of 4 GPU-hours used.** Reaching the final model takes: wake (~10 min) + targeted inverse pass (~3 min) + sleep (~6 min) + eval.

## Files (local `scripts/`, all run on the box with `fq py`)
- `wake.py`: wake stages (forward beliefs, Bayes inversion, chaining, evidence re-asking, GSM traces).
- `wake_mentee.py`: targeted inverse pass.
- `train.py`: sleep (hygiene, null-space LoRA, KL), plus the eval launcher.
- `common.py`, `evalm.py`: probe set and scoring.
- `diag.py`: activation diagnostics.
- `baselines.py`: reference runs.
- `finalize.py`: copy to `final_model`, official scorer, diagnostics.
- `s1_baseline.py`: awake-model measurements.
- `analyze.py`, `numbers.py`, `summ.py`, `check_final.py`: small helpers that read results.
