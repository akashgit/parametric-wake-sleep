# Sleep for Qwen3.5-0.8B: gradient consolidation plus closed-form construction

Three checkpoints are in `~/wsp/cagent/`. All three are standard Qwen3.5-0.8B `save_pretrained` checkpoints with the same architecture, and they load in vLLM (verified by the official `eval_facts.py`, §7).

| model | what it is | weights changed by |
|---|---|---|
| `final_grad` (= `ckpt_g2`) | self-verified wake → MLP-only LoRA SFT (+ KL to GSM traces); LoRA input directions restricted to a low-general-energy subspace | optimizer steps only (projection onto a protection subspace) |
| `final_construct` (= `ckpt_c9`) | closed-form key→value memory: 2,400 repurposed neurons in the layer-23 MLP | closed-form computation only (centroids, whitening, ridge, least-squares refit); no optimizer |
| `final_combined` (= `ckpt_p3a`) | `final_grad`, then a closed-form **interference-removal** construction applied to its update: dW' = dW·Sf(Sf + λSg)⁻¹ for every MLP matrix (λ = 0.3) | optimizer steps, then one closed-form solve |

All numbers below come from my own probes. They use held-out phrasings that I never trained on (a few model-level choices were made on them, see §8), greedy decoding, the scorer's `SUF`, `hit` and `final_part`, answer-only capped at 32 tokens and step-by-step at 384. There are 1,600 closed-book questions (direct / reversal / two-hop × 2 templates × all subjects). Composition uses 12 synthetic new documents × 8 people (4 two-hop relations × 2 templates, plus 2 reading questions), with the new document alone ("nd") or both documents ("both") in context. GSM8K is the first 500 test problems, full-length generation (2,048 tokens).

## Headline

| no doc unless stated | base | awake (doc in ctx) | **construct** (c9) | **grad** (g2) | **combined** (p3a) |
|---|---|---|---|---|---|
| direct, answer-only / step-by-step | 0 / 0 | .836 / .675 | .584 / .155 | .992 / .991 | .992 / .992 |
| reversal, answer-only / step-by-step | 0 / 0 | .089 / .167 | .214 / .016 | 1.00 / .995 | 1.00 / 1.00 |
| two-hop, answer-only / step-by-step | .005 / 0 | .013 / .383 | .258 / .060 | .961 / .986 | .951 / .986 |
| composition, new doc only (A / S) | .018 / .010 | – | .029 / .029 | .934 / .992 | .926 / .992 |
| composition, both docs (A / S) | .035 / .355 | – | .027 / .315 | .921 / .990 | .908 / .987 |
| reading the new doc itself (A) | .958 | – | .833 | 1.00 | 1.00 |
| GSM8K (500) | .572 | – | .528 | .558 | **.572** |
| GSM8K (all 1,319) | .556 | – | .528 | .531 | **.564** |

A = answer-only, S = step-by-step.

**In one sentence:** gradients do the learning. Construction, as a closed-form solve over the model's own activation statistics, is best used to remove the part of the learned update that acts on general text. On the full GSM8K test set that takes the gradient model from .531 back to base level (.564 vs base .556, a +3.3-point gain), at a cost of about 0.3 points of mean fact accuracy. As a standalone memory, construction reaches 58% direct answer-only but cannot compose with a new document. As a residual memory, as an initialization, or as a training subspace on top of gradients, it never improved fact accuracy beyond noise. Usually it cost general ability.

---

## 1. Wake (shared by all three models)

Every target comes from the base model with the document in context, or from the document text. The same wake file (`wake.json`) feeds all three models.

1. **Teacher prompts.** The document goes in the system prompt, followed by the document sentences that string-match the question's names (retrieval by string match, no answers), followed by a style instruction ("answer naturally… one short plain sentence per relevant fact… `Answer: ...`"). The prompt also carries a wording note that defines what "A was mentored by B" means; it is a definition of the relation, not an answer. 114 training phrasings over 12 relations; the probe phrasings are disjoint.
2. **Self-consistency.** Each forward fact (city, profession, mentor, country) is asked many times in several phrasings and modes. Beliefs are the majority vote: 1.0 / .99 / .99 / 1.0 agreement with gold (gold checked only as a diagnostic), against .72–.89 for single samples.
3. **Reversal by cycle-consistency.** The teacher is poor at "whom did Y mentor?" (awake .09). The mentee belief is obtained by inverting the teacher's own forward vote distributions (Bayes inversion over the mentor votes, requiring an injective assignment). This gives 96/96 consistent mentees, all of which agree with gold (checked only as a diagnostic). The reversed facts are computed only from the model's own forward answers; none is hand-written.
4. **Two-hop by chaining beliefs.** For example, mentor_city(n) = city(mentor(n)), with both hops being the teacher's beliefs (.98–1.0 vs gold).
5. **Evidence-focused re-asking.** Each question is asked again with the relevant sentences highlighted, and responses are kept only if their final answer equals the belief. That yields 23.8k closed-book examples (answer-only and step-by-step). Step-by-step rationales also pass a regex claim checker: any stated mentor / city / country / profession claim must agree with the beliefs, and a hallucinated person rejects the response.
6. **Composition curriculum.** I generated 120 synthetic new documents (seed 1000, 8 new people each, with this world's entities as mentors and birth cities). The teacher sees both documents plus evidence. New-doc reading beliefs come from the teacher's votes, and composition answers are chained from the new-doc belief and the world belief (chain accuracy .90–.95). I added one filter on the prompt text: people stated in inverted phrasings ("X mentored N", "C is the city where N was born", "Born in C: N") are dropped, because the teacher misreads them (reading accuracy .74–.77 vs ≥ .93 for other phrasings).
7. **GSM8K-train traces** from the base model, kept if correct (318 traces, top-20 logprobs stored), for KL and for general-text statistics.

## 2. Gradient sleep (`final_grad` = g2)

- **Trainable parameters:** LoRA on every MLP matrix (r = 64, α = 128), with attention frozen; 21.2M trainable.
- **Optimization:** lr 2e-4, 3 epochs, batch 32.
- **Loss:**
  - CE on all closed-book examples, with answer variants re-sampled per epoch;
  - 40% of composition examples and 15% of reading examples per epoch; 25% of these use both documents (three concatenation orders);
  - KL to the base model's top-20 distribution on 600 GSM traces per epoch.
- **Protection:** each LoRA A matrix is projected after every step onto the 25% of input directions with the least general-text energy (eigenvectors of the general-text second moment of that matrix's inputs). This is "projecting updates onto protection subspaces", which the gradient-only rule allows.
- **g1 vs g2:** g1 and g2 differ only in the share of both-document contexts (6% → 25%). That raised comp-both answer-only from .854 to .921. It cost a little comp-nd answer-only (.947 → .934), and mean fact accuracy rose from .971 to .976 (GSM500 .550 → .558).

## 3. Construction (`final_construct` = c9)

### What was written

- **Location:** all edits are in the layer-23 MLP. 2,400 of its 3,584 neurons are repurposed (those least important on generic text, carrying 9.3% of the layer's output energy). The kept neurons' `down_proj` is refit by least squares to compensate.
- **Unit:** gate row = up row = key a_t, so a unit's activation is silu(a_t·x)(a_t·x).
- **Unit types:**

| type | # | keyed on | rows |
|---|---|---|---|
| `lat` | 800 | (relation, subject) at the first token of an answer-only reply, for all 9 relations (direct, reversal, two-hop) | wake answer-only examples, teacher-forced |
| `sp` | 814 | (entity, offset, token): completes multi-token made-up names wherever they start | answer-only replies and wrong-student positions in reasoning |
| `cz` | 376 | (relation, subject) after a quoted frame such as "X was born in" inside reasoning | step-by-step wake examples |
| `oans` | 410 | (relation, subject) at the `Answer:` line after **the construct model's own** no-doc reasoning (one on-policy round from c8) | c8's own CoT on training phrasings; the answer line is set to the wake belief |

- **Keys:** category-centred whitened centroids of the student's own layer-23 MLP inputs:

  a_t = κ · C⁻¹ (c_t − m_cat)

  C is the within-type covariance (pooled over all categories) plus the generic-text covariance plus shrinkage. m_cat is the mean of that category's centroids. a_t is made orthogonal to the global mean direction and to the category offset (m_cat − μ), then scaled so that a_t·(c_t − m_cat) = κ = 2.
- **Values:** v = |h_S| · u_T − h_S.
  - u_T is the **teacher's own normalised final residual at the aligned position**: the base model with the document in its system prompt, multi-turn, teacher-forced on the same response.
  - Where the teacher's top-1 disagrees with the target (16% of `lat` rows), and for on-policy rows, u_T falls back to the teacher's mean final direction for that token.
- **Solve:** one joint ridge regression for all `down_proj` columns (ridge 1e-4, output scale 1.25). Zero-target rows:
  - generic GSM text, weight 4 (relative);
  - end-of-answer positions, weight 4;
  - new-document reading answers, weight 1;
  - correct positions inside reasoning, weight 0.3;
  - `Answer:` lines that the student already copies from its own reasoning, weight 1.
- **Selection:** design choices were selected on **held-out training phrasings**: about one template in five (chosen by hash) was excluded from the fit and scored on first-token accuracy against the teacher's belief. Gold was never used for selection.

### How the design got there

This matters for interpreting the ablation.

| version | change | direct A / S | reversal A | two-hop A | read new doc | GSM500 |
|---|---|---|---|---|---|---|
| c2–c4 | first design (prototype values, global-mean keys, `lat` rows mixed with step-by-step answer lines, ridge 1e-2) | .09–.10 / .05–.07 | ≤ .02 | ≤ .05 | .30–.90 | .53–.54 (200) |
| c5 | direct relations only | .111 / .055 | .016 | .029 | .875 | .57 (200) |
| c6 | held-out selection; category whitening rejected (held-out .12 pooled vs .07–.09 category) | .086 / .041 | 0 | .053 | .906 | .524 |
| c7 | exact teacher values + separate units for step-by-step answer lines (replace mode) | **collapse** (.002) | – | – | .21 | .228 |
| c8 | **category-centred keys**, ridge 1e-4 / scale 1.25, no units on copied answer lines | .552 / .109 | .156 | .251 | .948 | .538 |
| **c9** | + on-policy answer-line units, pooled whitening | **.584 / .155** | **.214** | **.258** | .833 | .528 |

Three bugs or design errors made c2–c6 nearly useless. c8 fixed them:

1. **Mixed `lat` types.** The `lat` type mixed answer-only first tokens with `Answer:` lines at the end of teacher-forced reasoning. On those lines the no-doc student is already right 88% of the time, because it copies the answer it stated in the reasoning. On answer-only first tokens it is right 2.4% of the time. The centroids therefore sat between two clusters, and the reported fit (.16 → .28) was mostly the easy rows.
2. **Shared answer-position offset.** The answer-position state is extremely stereotyped: every prompt ends with the same template tokens. So c_t − μ for every answer unit is dominated by a shared offset. The right unit still has the largest pre-activation (key identification .79 on held-out phrasings), but all 800 units fire together on every answer row. The ridge solve then sees nearly collinear features and returns an average value. Centring each category on its own mean and projecting out the offset doubled held-out accuracy (.14 → .26).
3. **Over-regularization.** Ridge 1e-2 was too strong once the keys were collinear-free. The prior's 1e-4 with scale 1.25 took held-out first-token accuracy from .26 to .44 (c9: .49).

## 4. Combination

### 4.1 What works: closed-form interference removal on the gradient update (`final_combined`)

- **The solve.** For each MLP matrix W (gate, up, down) of every layer, the learned update dW = W_G − W_base is replaced by the ridge solution

  dW' = argmin_D E_fact‖Dφ − dWφ‖² + λ·E_gen‖Dφ‖² = dW·Sf(Sf + λSg)⁻¹

  Here Sf and Sg are the second moments of that matrix's inputs φ, measured **in the trained model**: Sf on 1.73M tokens of fact contexts (4,000 closed-book wake traces, 1,000 composition traces, 200 both-document traces), Sg on 129k tokens of GSM traces.
- **What it is.** This is exactly the construction machinery: activation statistics plus one ridge solve per matrix, with no optimizer. Gradient descent finds an update that carries the facts, but it also moves the MLP outputs on general inputs. The projection keeps the update's action on fact inputs and removes its action on general inputs, in one closed-form step.
- **Measured effect at λ = 0.3:** the update keeps 96% of its output energy on fact inputs but only 62% on general inputs.

| | λ | direct A / S | reversal A / S | two-hop A / S | comp-nd A / S | comp-both A / S | GSM500 |
|---|---|---|---|---|---|---|---|
| g1 (grad) | – | .991 / .981 | 1 / 1 | .966 / .983 | .947 / .991 | .854 / .993 | .550 |
| p2a = proj(g1) | 0.3 | .992 / .988 | 1 / .995 | .952 / .982 | .939 / .991 | .836 / .993 | .568 |
| p2b = proj(g1) | 1 | .992 / .989 | 1 / .990 | .917 / .984 | .923 / .991 | .805 / .995 | .564 |
| p1a = proj(g1), small stats | 1 | .992 / .986 | 1 / .995 | .932 / .983 | .927 / .992 | .805 / .995 | .586 |
| p1b = proj(g1), small stats | 10 | .989 / .989 | .927 / .880 | .646 / .969 | .602 / .945 | .477 / .982 | .544 |
| **g2 (grad)** | – | .992 / .991 | 1 / .995 | .961 / .986 | .934 / .992 | .921 / .990 | .558 |
| **p3a = proj(g2)** | 0.3 | .992 / .992 | 1 / 1 | .951 / .986 | .926 / .992 | .908 / .987 | **.572** |
| p3b = proj(g2) | 1 | .992 / .992 | 1 / .984 | .911 / .986 | .900 / .992 | .879 / .984 | .584 |

**Seed replicate.** The full g2 recipe was rerun with seed 1 and given the same projection:

| | direct A / S | reversal A / S | two-hop A / S | comp-nd A / S | comp-both A / S | mean facts | GSM500 | GSM8K 1,319 |
|---|---|---|---|---|---|---|---|---|
| g2, seed 0 | .992 / .991 | 1 / .995 | .961 / .986 | .934 / .992 | .921 / .990 | .976 | .558 | .531 |
| p3a, seed 0 | .992 / .992 | 1 / 1 | .951 / .986 | .926 / .992 | .908 / .987 | .973 | .572 | .564 |
| g2, seed 1 | .991 / .981 | 1 / .995 | .964 / .982 | .913 / .992 | .911 / .982 | .971 | .540 | .518 |
| p3a, seed 1 | .992 / .986 | 1 / .990 | .947 / .984 | .909 / .992 | .895 / .984 | .968 | .554 | .567 |

The combination's effect replicates: GSM8K (1,319) +3.3 and +4.9 points, back to or above base (.556), for −0.3 points of mean fact accuracy in both seeds. Seed-to-seed variation of the gradient model is up to ~2 points on single metrics (comp-nd A .934 vs .913, direct S .991 vs .981), so fact differences of ≤ 2 points between gradient variants (g1 / g2 / gi1 / pi2 / x3) are within noise.

- **Trade-off.** λ trades latent multi-hop for general ability: the step-by-step and direct numbers are flat in λ, while answer-only mentor_mentor falls .88 → .84 → .75. At λ = 10 the facts degrade broadly.
- **Choice of λ.** I chose λ = 0.3 (p3a). Of the two values tried on g2, it is the one that keeps answer-only two-hop within 1 point of g2 while returning GSM8K to the base level. p3b has the best GSM8K but loses 5 points of answer-only two-hop and composition.

### 4.2 What did not work (honest negatives)

| combination | idea | result |
|---|---|---|
| x1: residual construction on g1 | layer-23 lookup units only for facts the gradient model still gets wrong | direct A .991 → **.534**: answer-format mismatch (bare-name targets vs the model's sentence answers) made 44% of rows look "wrong" |
| x2a / x2r: residual construction on p2a (fixed targets) | same, add / replace values (pre-c8 construction design) | direct A .992 → .880, two-hop A .952 → .685, comp-both A .836 → .628–.702. Units fire on student contexts the zero rows do not cover |
| **x3**: residual construction on p3a with the **fixed** design (c9 keys / values) | 181 units, only for (relation, subject) types p3a still gets wrong at least once | harmless but useless: direct and reversal unchanged, two-hop A .951 → .948, comp-nd A .926 → .918, comp-both A .908 → .904, GSM500 .572 → .562. Even on their own training rows the residual answer units do not help (.861 → .807 first-token): the remaining errors are not stable (relation, subject) lookups |
| gc1: construction-derived subspace for gradients | LoRA input directions = top generalized eigenvectors of fact vs general energy (Sf vs Sg) instead of "least general energy" | composition A better (.947 → .962, both .854 → .911); direct mentor A .99 → .82 (mentor/mentee swaps); GSM500 .550 → .538 |
| **gi1**: construction as initialization | gradient sleep (g2 recipe) started from `final_construct` (c9) | facts equal to g2 (mean .977 vs .976; comp-nd A .951 vs .934, comp-both A .901 vs .921), but GSM500 **.490** (g2 .558): the construction's general-text damage persists and grows under training |
| pi1 = proj(gi1), dW vs base model | interference removal on everything, including the repurposed neurons | **destroyed** (GSM 0, direct .17): repurposed neurons are not a small update, and projecting them breaks them |
| pi2 = proj(gi1), dW vs construct init | interference removal of the gradient part only | mean facts .975, GSM500 .522: projection recovers +3.2 points of GSM from gi1, but the construction's own cost remains |

## 5. Ablation: what each part contributes

**Construction alone (c9).** It turns the doc-conditioned model's own states into a lookup memory:
- 58% direct and 21% reversal answer-only, against 84% and 9% for the awake model with the document in context. Reversal is better than awake because the values come from cycle-consistent beliefs.
- Step-by-step is weak (.16): the model's own no-doc reasoning wanders into contexts that no key covers. One on-policy round helped (+5 points).
- Composition with a new document is ~0 (.03). The answer to "where was N's mentor born?" requires a key on (relation, bridge entity read from context); the memory keys on question states that never contain that bridge.
- Composition with both documents in step-by-step mode (.315) is just the base model reading both documents (.355).
- Side effects:
  - GSM8K −4.4 points on 500 problems; −2.8 on all 1,319 (.528 vs .556).
  - Reading a new document answer-only drops from .958 (base) to .833, because some units fire on reading contexts. c8, without on-policy units, kept reading at .948.

  These costs are hard to avoid without an optimizer: each unit is a hard-coded key, and the zero rows only cover contexts I collected.

**Gradients alone (g2).**
- ≥ .99 direct and reversal in both modes, .96 / .99 two-hop, .93 / .99 composition with the new document, .92 / .99 with both documents.
- Cost: GSM8K −1.4 points on 500 problems and −2.5 on all 1,319 (.531 vs .556), even with KL and null-space protection.

**What the combination adds.**
- Starting from g2, the closed-form interference-removal step recovers GSM8K to the base level: +1.4 on 500 problems, and **+3.3 on all 1,319** (.531 → .564; base .556). It costs 1.0 point answer-only two-hop, 0.8 answer-only composition, 1.3 both-document answer-only composition, and nothing on direct or reversal.
- Replications:
  - the same step on g1 gave +1.8 GSM (500) for −1.4 two-hop A;
  - on a second seed of g2 it gave +4.9 on GSM8K (1,319) for −0.3 mean facts.
- It is cheap: one statistics pass and 72 small solves, about 3 minutes.
- It does **not** add fact accuracy. No form of construction I tried improved the gradient model's knowledge beyond seed-level noise:
  - residual memory (pre-fix and fixed designs);
  - a construction-derived training subspace;
  - construction as initialization.

  Every gain on facts in this study comes from the gradient side. Construction's useful role in the combination is the opposite of a memory: it removes the gradient update's side effects.

**Mean fact accuracy** (10 numbers in the headline rows above, unweighted):

| | construct c9 | grad g2 | combined p3a |
|---|---|---|---|
| mean fact accuracy | .169 | .976 | .973 |
| GSM500 | .528 | .558 | .572 |
| GSM8K (1,319) | .528 | .531 | .564 |

## 6. Activation diagnostics

### 6.1 Where the doc-conditioned model holds the facts: activation patching

- **Setup** (`patch_diag.py`, 48 people × 4 relations, cloze answer prefix):
  - teacher = base model with the doc in context; student = base model without it;
  - at layer l I add (h_teacher − h_student) to the student at either all subject-name tokens, the last subject token, the final position, or the whole shared suffix;
  - metric: top-1 on the answer's first token.

| patched at | layers 1–13 | layer 15 | 17 | 19 | 21 | 23 |
|---|---|---|---|---|---|---|
| subject-name tokens (all or last) | 0 | 0 | 0 | 0 | 0 | 0 |
| final position, city | 0–.04 | .13 | .10 | **1.00** | 1.00 | .98 |
| final position, mentor | 0 | .04 | .04 | .69 | .67 | .88 |
| teacher itself (city / mentor / mentee / mentor's city) | | | | | | .98 / .88 / .10 / 0 |

- **No enrichment at the subject.** The doc-conditioned model never writes the document's facts into the subject's representation. Patching the subject tokens has no effect at any layer.
- **Late retrieval.** The model retrieves at the answer position through attention in layers 15–19 (full attention at 15 and 19), and the fact is fully present from layer 19.
- **Consequences:**
  - (a) A weight memory has to produce the answer from the question state at the answer position, which is why construction writes in layer 23 with keys at the answer position.
  - (b) The teacher has no internal representation of reversed or two-hop facts to copy (mentee .10, mentor's city 0). Reversal and two-hop targets must come from consistency over its forward answers, as in wake steps 3–4.
  - (c) The gradient model solves the same problem differently. In composition it reads the bridge entity at layer 15 and looks up its attribute in layers 21–23 (§6.4), so its fact storage works on any entity that attention delivers. That is why g2 composes at .93–.99 while c9 is at .03.

### 6.2 Construction keys

On held-out training phrasings, c8/c9 have key identification .73–.79 (the right unit has the largest pre-activation among answer units), first-token accuracy after the edit .44–.49, and generic-text top-1 .961 → .959. With global-mean keys, identification was equally good (.79), but every unit fired on every answer row (§3, bug 2). Construction fit on training rows (c9): spelling units .04 → .90, cloze .19 → .67, answer-only .03 → .55, on-policy answer lines .07 → .76. Zero rows .994 → .954; generic rows .961 → .947.

### 6.3 Where each model's update acts (`diag_upd.py`)

Relative MLP-output perturbation per layer, on general-text inputs versus fact-context inputs:

rel(l) = Σ_m tr(dW_m S dW_mᵀ) / tr(W_m S W_mᵀ), with S = Sg or Sf.

| | layers changed | mean rel. on general inputs | mean rel. on fact inputs | fact / general |
|---|---|---|---|---|
| construct (c9) | 23 only (rel 0.81 general, 1.24 fact) | .0339 | .0516 | 1.5 |
| grad (g2) | all 24 | .00024 | .00443 | 18.5 |
| combined (p3a) | all 24 | .00015 (−37%) | .00426 (−4%) | **27.8** |

Per layer, the gradient update's effect on fact inputs grows in the upper half (layers 0–15 ≈ .0015–.0044; layers 16–22 ≈ .005–.0126; layer 23 .0028). Its effect on general inputs is flat at ≈ 2–4·10⁻⁴.

Construction rewrites layer 23 wholesale, since it repurposes 2,400 of 3,584 neurons. Its output on general inputs moves by 81% of the original layer's output energy, and its fact/general selectivity is only 1.5×. That is the mechanistic reason for its GSM and reading side effects: one layer, hard keys, and nothing downstream to absorb errors.

The closed-form step cuts the gradient update's general-input effect by 30–45% in every layer (37% on average) while keeping 96% of its fact-input effect. This is consistent with the GSM8K recovery in §4.1.

### 6.4 How the trained models compose, and what the construction units do (`diag.py`)

**Setup:** composition prompts are "Where was the mentor of N born?" with a new document in context and no world document: 96 probe-document people, and 480 training-document people for centroids. All measurements are at the last prompt position, after each layer.

| after layer → | 13 | 14 | **15** | 17 | 19 | 20 | 21 | 22 | 23 (final) |
|---|---|---|---|---|---|---|---|---|---|
| bridge identification, base / construct | .02 | .02 | .24 | .26 | .30 | .29 | .25 | .27 | .22 / .26 |
| bridge identification, grad / combined | .02 / .01 | .13 / .09 | **.95 / .95** | .95 | .95 | .95 | .94 | .94 | .94 |
| answer top-1 (logit lens), grad / combined | 0 | 0 | 0 | 0 | 0 | 0 | .10 / .11 | .33 | .61 / .60 |
| bridge in top-10 (lens), grad | 0 | 0 | 0 | .02 | .26 | .29 | .33 | .60 | .86 |
| bridge in top-10 (lens), base | 0 | 0 | 0 | 0 | .33 | .35 | .41 | .57 | .99 |

Bridge identification is a nearest-centroid classifier of the bridge entity (N's mentor), with centroids from training documents and testing on held-out documents.

- **Composition is "read at 15, look up at 21–23".** After the full-attention layer 15, the gradient-trained models represent the bridge entity read from the new document in a consistent, linearly identifiable way (.95, and it transfers across documents). The base model's representation of it is weak (.24–.30). The second hop (bridge → attribute) then appears only in layers 21–23. That matches §6.3: the gradient update's effect on fact inputs is largest in layers 16–22, downstream of the layer-15 read.
- **Why gradients compose and construction cannot.** The gradient update stores the fact lookup in a form keyed on the entity representation that attention delivers, and that representation can come from either document. Construction's keys are layer-23 question states from wake questions, which never contain a bridge from a new document (comp-query unit firing 0.14 units/prompt, see below).
- **Closed-book answers emerge at the very end in every model.** Two-hop first-token top-1 for grad is 0 up to layer 20, then .04 / .16 / .40 / .86 over layers 20–23. Construct: everything happens in layer 23 (direct first token 0 → .79, reversal → .40, two-hop → .35, all at the final layer only). Direct first-token lens numbers for the gradient models are low (.06) only because they answer in sentence form ("X was born in …"), so the first token is not the answer.
- **The construct units are selective.**

  | | mean units active (> 1) per position | mean max activation |
  |---|---|---|
  | closed-book fact query (answer position) | 55.9 | 3.9 |
  | composition query | 0.14 | – |
  | GSM text (per token) | 0.08 | 0.11 |

  So construction's GSM8K cost (−2.8 on 1,319) is mostly not units firing on math. It comes from **removing** the repurposed neurons: 9.3% of layer-23 importance on generic text, compensated by least squares. This also fits c8 vs c9: c8 had 1,985 units (6.5% importance, GSM500 .538) and c9 has 2,400 units (9.3%, GSM500 .528).

## 7. Official scorer and predicted accuracy

`eval_facts.py` on the `world.json` questions: the given training-question set, direct questions only, in the two given phrasings. This run is also the vLLM loading check, and all three checkpoints loaded and ran.

| world.json direct questions | city | country | mentor | profession | all, answer-only | all, step-by-step |
|---|---|---|---|---|---|---|
| final_construct | .615 / .151 | .641 / .266 | .417 / .031 | .766 / .078 | .603 | .105 |
| final_grad | 1.0 / 1.0 | 1.0 / 1.0 | .990 / .984 | .990 / .984 | .994 | .991 |
| final_combined | 1.0 / 1.0 | 1.0 / 1.0 | .990 / .984 | .990 / .990 | .994 | .992 |

(Cells are answer-only / step-by-step.)

**Predicted official accuracy** (held-out phrasings, no document):

| | construct | grad | combined |
|---|---|---|---|
| direct, answer-only | 50–60% | 97–99% | 97–99% |
| direct, step-by-step | 10–18% | 96–99% | 96–99% |
| reversal, answer-only | 15–23% | 95–100% | 95–100% |
| reversal, step-by-step | 0–3% | 95–100% | 95–100% |
| two-hop, answer-only | 20–27% | 92–96% | 91–95% |
| two-hop, step-by-step | 4–8% | 95–99% | 95–99% |
| composition, new doc only | 1–5% | 85–95% (A), 93–99% (S) | 84–94% (A), 93–99% (S) |
| composition, both docs | 2–5% (A), 25–33% (S) | 85–93% (A), 93–99% (S) | 84–92% (A), 93–99% (S) |
| GSM8K (200) | ≈54% (50–58) | ≈54% (50–58) | ≈57% (53–61) |

**Reasons for the ranges:**
- My probes use two unseen templates per relation. The official phrasings may be further from my 114 training phrasings, which matters most for construction (keys are phrasing-sensitive: held-out-template accuracy .49 vs probe .58).
- Composition is the most uncertain. My probe documents use one sentence template, and the official new documents may use inverted phrasings ("X mentored N"). I filtered those from training because the teacher itself misreads them. I expect several points lower if they appear.
- GSM8K on 200 problems has a standard error of about ±3.5 points.

## 8. Rules and provenance

- **Targets:**
  - Training targets (CE): the teacher's own responses (base model with the doc in context), kept only when consistent with the teacher's majority-vote beliefs.
  - KL targets: base-model GSM traces.
  - Constructed values: the teacher's final residuals at aligned positions, or its per-token mean final direction.
- **Reversal and two-hop beliefs** are computed from the teacher's own forward vote distributions (Bayes inversion / cycle consistency) and by chaining its beliefs. Nothing was written from my reading of the document.
- **Gold answers** in `world.json` were used only to print diagnostics and evaluate.
- **Selection:**
  - Hyper-parameters inside a construction build were selected on held-out training phrasings with teacher-belief targets.
  - Model-level choices were made on my probe results: g2's data mix, λ = 0.3, c9 over c8, and p3a as the submitted combination.

  This is mild test reuse on my probes. The official phrasings are unknown to me and were never used, and the predictions in §7 allow for it.
- **My own inputs:** prompts (question templates, teacher instructions, the relation-wording note), synthetic new documents used as *contexts* (their answers come from the teacher's reading and chaining), a regex claim checker that only rejects responses, and a prompt-text filter for inverted phrasings.
- **Same wake data for all three models.** `final_construct` uses the wake examples, teacher activations and GSM traces. `final_grad` uses the wake examples and GSM traces. `final_combined` uses `final_grad` plus wake/GSM statistics.
- **Rule compliance:**
  - `final_construct` saw no optimizer.
  - `final_grad` changed only by optimizer steps, with a per-step projection of LoRA A onto a protection subspace.
  - `final_combined` = optimizer steps + one closed-form solve.

## 9. Budget

GPU-script time used: **11,570 s of 21,600** (`cq status`).

| step | time |
|---|---|
| wake stage (once) | ~18 min |
| gradient model | ~16–25 min |
| projection (statistics + 72 solves) | ~3 min |
| construction build with variant selection | ~10 min |
| full eval (probes + composition + GSM500) | ~1–2 min |

**Final pipelines:**
- `final_grad`: wake + 25 min.
- `final_combined`: `final_grad` + 3 min.
- `final_construct`: wake + 2 construction builds + one on-policy generation, ≈ 25 min.

## 10. Files

All scripts are in `scripts/` locally and in `~/wsp/cagent/` remotely:
- `cc.py`: shared helpers and templates.
- `wake.py`: wake stage.
- `sleep_grad.py`: gradient sleep; wrapper `run_g2.py`.
- `proj.py`: closed-form interference removal.
- `construct.py`: closed-form layer-23 memory; wrappers `run_c8.py` and `run_c9.py`.
- `onpol.py`: on-policy traces.
- `evalc.py`: probes, composition and GSM.
- `patch_diag.py`, `diag.py`, `diag_upd.py`: diagnostics.
- `finalize.py`: copies the finals and runs the official scorer, full GSM8K and the diagnostics.
- Logs: `log_*.txt`. Per-run evals: `eval_*.json`. Diagnostics: `diag_final.json`, `diag_upd.json`, `patch_diag.json`. Official scorer outputs: `ef_final_*.json`.
