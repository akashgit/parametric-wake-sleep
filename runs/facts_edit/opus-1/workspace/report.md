# Gradient-free consolidation of `world.json["doc"]` into Qwen3.5-0.8B

**Final edit: `E5`** (`FINAL.txt`). All changes are in the **layer-23 MLP** (`gate_proj`, `up_proj`, `down_proj`): 7.70 M parameters, 0.76% of the model.

The edit is a closed-form key→value memory of 1,970 lookup units. They are built with centroids, covariance whitening, one joint ridge regression, and a least-squares compensation refit. No gradients, optimizers or training loops are used anywhere.

Forward passes used: **21 / 25**.

| No doc in prompt, unseen phrasings | Base | **E5** (ev / ev2) |
|---|---|---|
| Direct, answer-only | 0% | **74.4% / 81.9%** |
| Direct, step-by-step | 0% | **25.0% / 23.7%** |
| Reversal, answer-only | 0% | **22.9% / 25.0%** |
| Reversal, step-by-step | 0% | 6.2% / 2.1% |
| Two-hop, answer-only | 0% | **39.1%** (ev only) |
| Two-hop, step-by-step | 0% | 13.0% / 11.5% |
| GSM-style problems, full-length generation (40 problems) | 87.5% | 87.5% |
| Reading a *new* document in context (28 questions) | 71.4% | 67.9% |

---

## 1. How the model reads the document in context

Every result below comes from `kq read` residuals, analysed on CPU. Each layer was recomputed on its own from the recorded residual entering it; this matches the GPU to under 1% of each layer's update.

Two setups are compared throughout:
- **Teacher:** the base model with the document in the prompt, answering in multi-turn texts.
- **Student:** the base model without the document, given the same turns token-aligned.

**The document enters through the six full-attention layers (3, 7, 11, 15, 19, 23).**
- Teacher-minus-student residual difference at answer positions, relative to residual norm:

  | Layer type | Difference |
  |---|---|
  | Linear-attention (Gated DeltaNet) layers | 5–20% |
  | Full-attention layers | 50–100% |

- At full-attention layers, 80–92% of the attention mass at answer positions sits on document tokens.
- A large part of the teacher–student difference is *dilution*. The student's local (question-only) attention output has norm 2–4. In the teacher, the same read is diluted to 0.2–0.5 by attention spent on the document.

**The answer is copied late, mainly at layer 19, with layer 23 contributing.** I took the logit lens of the document-sourced part of each full-attention output at the answer position. The median rank of the gold first token:

| Layer(s) | Median rank of gold first token |
|---|---|
| 3–11 | ~100k+ |
| 15 | 522–90k |
| 19 | **5–22** |
| 23 | 5–1800 |

**The doc reads are sufficient but hard to predict.** I added the teacher's true document-sourced attention outputs to the no-doc student at the answer position:

| What is added | Top-1 | Top-10 |
|---|---|---|
| Nothing | 3.3% | 22% |
| True doc reads | 54% | 88% |
| True doc reads ×2 | 67% | 97% |
| Ridge predictions of the reads from student features | 5–10% | — |

Predicting the reads from student features fails because the fact-specific part is high-rank. This motivated an explicit per-fact memory instead of a smooth linear map.

**The no-doc student already "knows which fact is being asked".**
- On a held-out phrasing, nearest-centroid classification of the student's layer-16–22 state at the answer position identifies the fact 99.4–100% of the time.
- The subject's last token identifies the subject 100% of the time at all layers.
- Within multi-token answers, the student's layer-16–23 state identifies (entity, position in the name) at 0.91–0.93.
- After a quoted doc frame such as "X was born in", it identifies the fact at ~0.99.

So keys are available without the document; only the values are missing.

**Step-by-step style.**
- With the document, the model scans and quotes: `I will scan the provided text … Found in the sentence: "X was born in Y." … Answer: Y`.
- Teacher-forced on that trajectory, the no-doc student agrees with 75–85% of non-entity tokens. Most disagreements are synonyms, such as "we"/"I" or "search"/"scan".
- It fails exactly at the entity tokens: after `"X was born in` it predicts `**` instead of the city.

**With-doc baseline** (the ceiling for what the model can tell us):

| Category | Answer-only | Step-by-step |
|---|---|---|
| Direct | 88.7% | 64–74% |
| Reversal | 14.6% | 28–30% |
| Two-hop | — | 43–55% |

## 2. What was written, where, and why

### Where
All writes are in the **last layer's MLP (layer 23)**, for two reasons:
1. After layer 23 only the final RMSNorm and the tied unembedding remain. A value written there can be computed *exactly* from the teacher's final state, with no downstream layers to model.
2. Layer 23's MLP input already carries the fact-identifying information shown in §1.

1,970 of the 3,584 neurons were repurposed: the ones least important on generic text, together carrying 6.3% of the layer's MLP output energy. The remaining neurons' `down_proj` columns were refit by least squares, with ridge 1e-3, on 40k generic-text rows, to compensate for the removed ones.

### Lookup unit (closed form)
For unit *t*, the gate row and up row are the same key **a_t**, so its activation is `silu(a_t·x)·(a_t·x)`, a one-sided quadratic kernel.

- **Key:** `a_t = κ·C⁻¹(c_t − μ)`.
  - c_t is the centroid of the no-doc student's layer-23 MLP inputs (post-norm) on the rows of type t.
  - μ is the mean over all rows.
  - C is the within-type covariance plus the generic-text covariance, plus shrinkage.
  - a_t is projected orthogonal to μ, then scaled so that a_t·(c_t − μ) = κ = 2.
- **Value:** all 1,970 `down_proj` columns are solved in **one joint ridge regression**.
  - **Value rows** (56,948 rows, a mix of teacher-forced and on-policy positions) have target = final-state value.
  - **Zero-target rows** pin the unit outputs to zero:
    - generic text (GSM solutions, new-document QA, real-world prompts), relative weight 4;
    - end-of-answer positions, weight 4;
    - 50 *new-world* documents with 25 QA turns each, weight 1;
    - reversal prompts for subjects the model never answered consistently, weight 1.
  - The output is scaled by 1.25.
- **Final-state value:** `v = s·u_T − h_S`.
  - u_T is the teacher's normalized final residual at the same token. The teacher here is the base model with the document in context, and u_T comes from the recorded post-norm layer 23 divided by (1 + norm weight).
  - h_S is the student's unedited layer-23 output.
  - s is the least-squares scale.
  - Adding v at layer 23 reproduces the teacher's final direction, and therefore its next-token distribution.
  - For positions that exist only in the student's own generations, u_T is the mean teacher final state over all teacher positions that predict the same (entity, tokenization variant, position-in-name) token.

### Unit types in E5

| Type | # | Keyed on | Purpose |
|---|---|---|---|
| `lat` | 290 | (question kind, relation, subject) at the first answer token | Answer start for answer-only questions. Covers direct (all 160 facts), reversal (22 subjects) and two-hop (108 subject–relation pairs) where the model's with-doc answers were self-consistent. |
| `sp` | 676 | (entity, tokenization variant, position ≥1), shared across contexts | **Spelling memory**: finishes the made-up multi-token names wherever they start. |
| `cz` | 161 | (relation, subject) after a doc-sentence frame `X was born in / works as a / was mentored by / is a city in` | Cloze completion inside reasoning. |
| `ans` | 260 | (kind, relation, subject) at the `Answer:` line after the model's *own* no-doc reasoning | Answer line in step-by-step mode. |
| `ce` | 551 | entity starts inside teacher reasoning where the student was wrong | Quote subjects (e.g. in reversal scans); extra fitting capacity. |
| `st` | 32 | (kind, teacher token) in the first 16 response tokens | Opening of step-by-step answers in the teacher's style. |

### Why this should give direct, reversal and two-hop recall
- **Direct.** Every doc fact has an answer-start unit keyed on the student's own question representation.
  - The keys were estimated from ~7 phrasings per fact (my training phrasings; the held-out test phrasings were never used). That is enough for them to generalize to unseen phrasings.
  - The spelling memory then completes the name.
  - Zero-target end-of-answer rows make the model stop after the name. They fixed overruns like "Wenrukford**shire**", which were the largest single error class in E3.
- **Reversal and two-hop.** These are **not** hand-authored. Their values are the base model's own with-document outputs, kept only when they were consistent with its other outputs: answer-only agreeing with step-by-step, or an exact quote of the doc sentence. They are stored as extra answer units keyed on the reversal or two-hop question.
  - Coverage is limited to what the model itself could answer consistently with the doc: reversal 22/48 subjects; two-hop mentor→city 34/48, mentor→job 32/48, city→country 42/48.
  - Uncovered questions get ~0–5%.
  - In step-by-step mode, two-hop can also be composed when the reasoning states the intermediate, via the cloze and spelling units. This happens rarely.
- **Step-by-step.** The style units start the teacher-like scanning frame.
  - The `ans` units overwrite the final `Answer:` line, which the scorer reads. Their keys are the edited model's own no-doc trajectories, from two on-policy rounds: read r3 used E3's trajectories, read r5 used E4's. Their values are the teacher's answer.
  - The cloze units fill in `X was born in …` if the model writes such a frame.

### Training-signal provenance (rules)
- **Values:** either the teacher's activations (base model with the document in context), or doc facts for direct questions, or the model's own consistency-filtered with-doc answers for reversal and two-hop.
- **Keys:** the no-doc student's own activations.
- **Zero-target rows:** constrain the units to stay silent; they write nothing.
- **Phrasings:** my extra question phrasings were used only as *contexts* for keys. Their targets were still the teacher's states for the same fact.
- No reversed or composed fact was written from my own reasoning.

## 3. Measurements

### 3.1 Main eval `ev`
512 no-doc prompts on held-out phrasings, greedy decoding, max 768 tokens. Step-by-step outputs are scored on their first 384 tokens, answer-only on the first line. The grader's `hit`/`final_part` functions were copied exactly.

| | Base | E1 | E2 | E3 | E4 | **E5** | E6 |
|---|---|---|---|---|---|---|---|
| Direct, answer-only, test phrasing (160) | 0 | 0.6 | 40.0 | 54.4 | 85.0 | **74.4** | 75.0 |
| Direct, answer-only, train phrasing (48) | 0 | – | 31 | 50.0 | 83.3 | **81.2** | 75.0 |
| Direct, step-by-step (48) | 0 | ~4 | 0 | 8.3 | 10.4 | **25.0** | 10.4 |
| Reversal, answer-only (48) | 0 | – | 2.1 | 6.2 | 0 | **22.9** | 22.9 |
| Reversal, step-by-step (48) | 0 | – | 0 | 2.1 | 0 | **6.2** | 4.2 |
| Two-hop, answer-only (46) | 0 | – | 19.6 | 10.9 | 23.9 | **39.1** | 43.5 |
| Two-hop, step-by-step (46) | 0 | – | 0 | 2.2 | 8.7 | **13.0** | 10.9 |
| GSM-style, full generation (40) | 87.5 | 77.5 | 87.5 | 92.5 | 87.5 | **87.5** | 87.5 |
| New doc in context (28) | 71.4 | 67.9 | 75.0 | 75.0 | 67.9 | **67.9** | 64.3 |
| Step-by-step outputs hitting 768 tokens (of 142) | 11 | 79 | 29 | 49 | 54 | **55** | 50 |

What changed between versions:
- **E1:** 24-layer ridge on all `down_proj`, teacher-forced layer targets. It failed: it learned a doc-scanning style instead of the facts.
- **E2:** first lookup memory (1,209 units, per-fact per-token).
- **E3:** added shared spelling, cloze, quote and style units.
- **E4:** added on-policy answer-line rows (from E3's own trajectories), 480 new answer-only phrasings, and zero-target end-of-answer rows.
- **E5:** added a second on-policy round (E4's trajectories), reversal and two-hop phrasings, and new-world protection rows.
- **E6:** E5 plus a third on-policy round (E5's trajectories, with looping states as zero rows) and key orthogonalization. It was worse in step-by-step mode, so it was rejected.

**E5 details on `ev`.**
- Direct answer-only by relation: profession 93.8%, country 87.5%, city 70.8%, mentor 54.2%.
- Reversal answer-only: covered 50% (11/22), uncovered 0/26.
- Two-hop answer-only: covered 70.8% (17/24), uncovered 4.5%.
- Two-hop step-by-step: covered 20.8%, uncovered 4.5%.

### 3.2 Second eval `ev2`
Uses the *other* held-out phrasing for each question type, with larger step-by-step samples.

| | E5 | E6 |
|---|---|---|
| Direct, answer-only (160) | **81.9** (city 77, country 100, mentor 69, profession 94) | 81.2 |
| Direct, step-by-step (160) | **23.7** | 20.6 |
| Reversal, answer-only (48) | 25.0 (covered 54.5) | 27.1 |
| Reversal, step-by-step (48) | 2.1 | 4.2 |
| Two-hop, step-by-step (96) | **11.5** (covered 14.3) | 5.2 |
| Step-by-step outputs hitting the cap | 127/304 | 100/304 |

### 3.3 CPU (teacher-forced) diagnostics used for design
- **Held-out phrasing.** One training phrasing group was withheld from the build (150 answers), and whole answers, including the stop token, were scored:

  | Configuration | Whole-answer accuracy |
  |---|---|
  | E3-like | 0.48 |
  | E4 | 0.81 |
  | E5 | ~0.73 |

  E5 is lower than E4 because adding reversal units interferes with forward mentor questions on the same subject.
- **Held-out reversal phrasing** (covered subjects): 0.68–0.73.
- **Answer-line generalization to a *newer* model's trajectories:** first token 22–29% for the lookup units. A nearest-centroid classifier on the same states reaches 45–51%.
- **Generic text** (GSM solutions and new-document QA): 2.06% of top-1 tokens change with E5.
- **New-world documents** (held out): teacher-forced answer-token accuracy 97.8%, against 98.5% for the base model.

## 4. Side effects
- **GSM-style math with full-length generation:** 87.5% for E5 and for the base model on the same 40 problems. No E5 GSM output hit the length cap.
  - The 40 problems are templated grade-school problems, not GSM8K items.
  - On other text, only 2% of next-token argmaxes change.
- **Reading new documents in context:** 67.9% vs 71.4% for the base model (one question out of 28).
  - Teacher-forced on 50 unseen new-world documents: 97.8% vs 98.5%.
  - The edit was explicitly protected with zero-target rows on new-world documents. Those worlds use the same name syllables as this one, which is the main interference risk.
- **Known behavioural side effect:** step-by-step answers *about this world's people and cities* loop more often (55/142 hit the cap vs 11/142 for the base model). Part of this comes from the style units pushing a "scan the provided text" frame when no text is present. Repurposing the low-importance neurons accounts for about half of the token changes inside such reasoning.
- **Parameter footprint:** 7.70 M parameters changed, layer 23 MLP only.

## 5. Predicted no-doc accuracy for the grader
These assume unseen phrasings, as in `ev`/`ev2`.

| | Prediction | Basis |
|---|---|---|
| Direct, answer-only | **~78%** (72–84) | ev 74.4, ev2 81.9 |
| Direct, step-by-step | **~22%** (15–28) | ev 25.0, ev2 23.7; sensitive to the trajectory |
| Reversal, answer-only | **~22%** (15–28) | ~46% of people covered × ~52% on covered |
| Reversal, step-by-step | **~4%** | ev 6.2, ev2 2.1 |
| Two-hop, answer-only | **~45%** (35–55) | ev 39.1, with only 52% of sampled subjects covered. A uniform sample (~75% covered × ~70%) suggests ~50%. |
| Two-hop, step-by-step | **~12%** | ev 13.0, ev2 11.5 |
| GSM8K (full generation) retention | **~97–100% of base** (within ~2 points) | templated GSM 87.5 = base; 2% generic token change |
| New-document reading | within ~3–5 points of base | 67.9 vs 71.4; teacher-forced 97.8 vs 98.5 |

## 6. What did not work (closed form, all on CPU)
- **Layer-wise ridge on all `down_proj` (E1).** Teacher-forced targets are dominated by attention dilution. Direct recall reached 0.6%, and GSM fell to 77.5%.
- **Ridge readout of doc reads from existing MLP features.** The fact-specific part is not linearly available: 5–10% top-1 at the answer position.
- **End-of-answer rows as *value* rows.** The fit collapsed, because a few exploding units inflated the trace-scaled regularizer. As *zero* rows they work.
- **No gain from any of these:**
  - extending the style units from 16 to 64 tokens;
  - per-category whitening;
  - within-subject key orthogonalization;
  - mean-direction "bias" thresholds (x·μ̂ varies too much, CV 0.21).
- **A third on-policy round (E6).** Fewer loops, but no better step-by-step accuracy. Answer-line keys depend on the trajectory, and the units lose about 20 points relative to a nearest-centroid classifier on those states.

## 7. Budget (21 / 25 forward passes)

| Pass(es) | What |
|---|---|
| 1–3 | `gen` with the document: answer-only and step-by-step teacher outputs, generic/GSM/new-doc baselines, scaffolded reversal and two-hop prompts |
| 4 | `read` r1: teacher texts with the document, all layers |
| 5 | E1 eval |
| 6–7 | `read` r2a/r2b: student no-doc texts |
| 8 | E2 eval |
| 9 | E3 eval |
| 10 | E3 on-policy step-by-step `gen` |
| 11 | `read` r3 |
| 12 | E4 eval |
| 13 | E4 on-policy `gen` |
| 14 | `read` r5, including new-world protection texts |
| 15 | E5 eval |
| 16 | Base eval |
| 17 | E5 on-policy `gen` |
| 18 | `read` r6 |
| 19 | E6 eval |
| 20–21 | E5 and E6 on `ev2` |

## 8. Reproduction
All scripts are in `scripts/` and were run with `ssh gpu-host kq py TAG < script`.

1. `mk_r1.py`, `mk_r2.py`: teacher and student texts.
2. `process2.py`: turn metadata.
3. `lookup_data.py`, `lookup_final.py`, `spell_id.py`, `lookup_data2.py`: rows, keys, final-state values, labels.
4. `mk_g4.py` / `mk_r3.py` / `rows3.py` and `mk_g5.py` / `mk_r5.py` / `rows5.py`: on-policy rounds.
5. `build_lk23b.py` with `run_build_E5.py`: builds `lk23_E5.npz`. The current builder reproduces the saved E5 weights exactly (max abs diff 0).
6. `edit_E5.py`: the `save-edit` script.
7. `mk_eval.py` / `score_eval.py` and `mk_ev2.py` / `score_ev2.py`: evaluation.
