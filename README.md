# Parametric Wake–Sleep: can models talk to each other in weights and activations?

LLM agents today collaborate almost entirely by **exchanging text**. This repo tests a different channel. Can one model (Claude Opus, "A") **communicate with another network ("B") by reading its activations and writing its weights directly**? And can that channel do something text can't: take a skill that exists only *in context* and **consolidate it into weights**?

The framing is a **wake–sleep** loop:

- **Wake** is in-context reasoning. The skill lives in the prompt and the activations, and is lost when the context ends.
- **Sleep** is parametric consolidation. The skill is written into the weights, so it no longer needs to be in context.

The motivation is long-horizon reasoning, such as very long machine-generated proofs. A model that can only reason in context has to keep re-deriving everything it uses. A model that can periodically sleep its intermediate results into its weights would not.

All experiments share one protocol. **A is never allowed gradients, training loops, or input→output training examples.** It gets a small budget of forward passes into B and unlimited CPU time to read B's weights and recorded activations. Then it must write an edit. Every edit is scored on held-out data A never saw, and against gradient-based, blind-search and white-box baselines.

> Full design rationale, pre-registered predictions and dated results: [`docs/research-log.md`](docs/research-log.md).

---

## Key findings

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Can A learn to "speak" in B's activation space? | **Yes**, about as well as a strong black-box optimizer | E0a |
| 2 | Can A add a new skill to a trained network by editing its weights, with zero examples? | **Yes**, exhaustively correct on a small transformer, where SGD needs ~10k examples | E0c v3 |
| 3 | Are activations necessary, or do weights suffice? | **Activations are necessary:** 4/4 succeed with activations, 1/4 with weights only | E0c v3, weights-only arm |
| 4 | Does it work on a real LLM? | **Yes.** Qwen3.5-0.8B on MATH-500, thinking mode: 22.4% → 57.6% | Step 4 |
| 5 | Can an in-context **skill** be "slept" into weights? | **Yes.** It matches the with-context model, generalizes to an unseen phrasing, and causes no catastrophic interference, unlike label fine-tuning | Consolidation (⊛) |
| 6 | Can **knowledge** (a document of facts) be slept into weights? | **Yes.** Gentle context distillation reaches the awake level. An Opus-designed verify-then-consolidate algorithm **beats** it: reversal 96–100%, two-hop 98%, against 14–19% and 50% for the awake model | Facts |
| 7 | Can a strong model **reason through** a small model's weights as its memory? | **Yes.** Opus answers 60/60 questions with no document by querying the consolidated Qwen (0/60 with plain Qwen) | Read-back |
| 8 | Does slept knowledge compose with new in-context reasoning? | **Yes, if** sleep imitates the context or verifies content. **No** if it fits labels (~1%) | Chaining, mixed facts |
| 9 | Can sleep repeat (continual learning)? | **Partly.** Gradient sleeps overwrite earlier ones; gated modular edits keep them but leak into general ability | Level-2 chain |
| 10 | Do independent edits compose? | **Not naively.** They can be *transported* into each other's coordinate system | Composition, repair |
| 11 | Can Opus write a **document** into weights *without gradients*? | **Storage yes, usability no.** A closed-form layer-23 memory gives answer-only recall near the awake level (74% held-out), plus reversal 29% and two-hop 58%, both above awake. But step-by-step recall is 21% and composition with a new document is 0% | Gradient-free knowledge editing |
| 12 | Does **combining** construction with gradients beat either? | **For general ability, yes; for facts, no.** On a 320-fact world: gradients alone ~99% everywhere, including composition with a new document (93% CoT). Construction alone 61%. Gradients followed by a closed-form interference-removal solve keep facts and return GSM8K to base (56.4 vs 53.1, full test, replicated on 2 seeds) | Combination |

## Experiments

Each experiment section below says what it tests, how, the result, and what it means.

### E0a: the activation channel (`ws/`, `configs/`, `tools/`)

**Testing:** whether A can discover a working "vocabulary" for a frozen random MLP that it can query only as a black box.

**How:**
- B is a small random MLP that lives only in a server's memory. A sends input vectors and sees B's outputs, with a fixed query budget.
- **Free mode:** find an input that B classifies as each of 19 classes, with a confidence margin.
- **Separable mode:** invent a vector for each digit so that B(vec[a] + vec[b]) = a + b for *all* pairs. This is a compositional code: A must invent digit "words" that B adds correctly.
- A shuffle ablation (scrambling A's vectors) checks that success is causal.

**Result:**

| | Free (budget 300) | Separable (budget 1000) | Separable (budget 3000) |
|---|---|---|---|
| Opus | **100%** (3/3) | 60 / 82 / 60% | **100%** |
| Haiku | 35% | | |
| Random search | ~38% | | |
| Evolution strategies | | ~8% | |
| Fitted surrogate + optimize | 100% | ~87% | 93–94% |

**Meaning:** A can learn to talk to B through its input/activation channel. It does about as well as a strong surrogate-model optimizer, and partly does so by reinventing one. This establishes the channel. On its own it doesn't show anything text-based optimization couldn't do.

### E0c v3: add a skill to a trained transformer (`e0c3/`)

**Testing:** whether A can teach a network a skill it doesn't have by editing its weights, without training examples.

**How:**
- B is a 2-layer transformer (d=128, 401k params) trained on 3-digit addition. It gets 100% on addition and 0.25% on subtraction.
- A gets B's weights and can run B to record activations. It must produce an edit that makes B subtract, either **in place** (same architecture) or by **widening** the MLPs.
- Scoring is exhaustive: all 500,500 subtraction pairs with a ≥ b, and all 10⁶ addition pairs.

**Result:**

| | Subtraction | Addition kept | Training examples |
|---|---|---|---|
| SGD (with addition replay) | 3% / 55% / 99.9% | yes | 100 / 1k / 10k |
| **Opus, 4 runs** | **100% exhaustive in 4/4** | 4/4 (one run introduced 1 error in 10⁶) | **0** |

**Meaning:** A succeeded by understanding B and then reusing parts of it. It found that layer 0 is a↔b symmetric, which is the core obstacle for subtraction, that the carry is computed from B's own previous output digit, and which residual directions are unused. It then built borrow circuits out of B's existing digit-mover heads and spare dimensions.

### E0c v3, weights-only arm: are activations necessary?

**Testing:** whether A can do the same thing from weights alone.

**How:** same task, but A may **not run B at all**. It gets no activations and no accuracy checks, works purely algebraically from the weight matrices, and submits blind.

**Result:**

| Run | Subtraction | Addition | A's own prediction |
|---|---|---|---|
| widen-s1 | 100% | 100% | ~90% |
| inplace-s1 | 0% | 100% | ~70% |
| inplace-s2 | 0.06% | 100% | **100%** (claimed a proof) |
| widen-s2 | 0.2% | 100% | ~0–1% |

The one success used an idealized simulation of layer 0 in its self-check, which is a gray zone under the rules. Read strictly, the result is 0/4.

**Meaning:**
- **Preserving behaviour can be done from weights.** Addition survived in every run, because "my edit is silent on addition" can be proven algebraically. **Writing new behaviour needs observation.** All failures came from B's actual internal signals, which A could only estimate.
- **Calibration also collapses without activations.** One run "proved" 100% and got 0.06%.
- In wake–sleep terms, the activation (wake) channel is how A learns B's internal language. The weight (sleep) channel only works once A has that.

### Step 4: editing a real LLM (`step4/`, `remote/`)

**Testing:** whether this works on a real language model.

**How:**
- The setup follows *Sparks of Weight-Space Programming* (Takehi, Teoh, Zhang, Khattab, 2026): Qwen3.5-0.8B, 25 forward passes, no gradients. Thinking mode, T=0.6, 32k tokens.
- Scored on held-out MATH-500 and GSM8K.

**Result:**

| | MATH-500 | answers hitting the 32k cap | GSM8K |
|---|---|---|---|
| base, thinking | 22.4% | 93% | 35.8% |
| base, non-thinking | 49.2% | 11% | 56.6% |
| run 1 (thinking re-enabled under the non-thinking template, plus a loop-exit trigger) | **61.2%** (non-thinking template) | 14% | 74.6% |
| run 2 (project out "doubt" and "repeat" directions in layers 11–22) | **57.6%** (thinking) | 25% | 75.8% |

**Meaning:** the base model's thinking mode fails mostly by looping until it hits the token cap. A diagnosed this from activations, for example by locating a "doubt" direction and a "repetition" direction. It then removed the failure surgically, changing between 4k and a few hundred thousand weights.

### Consolidation: sleeping a definition into the weights (`consol/`, `remote/op/`)

**Testing:** the sleep step itself. Can a skill that exists only in context be moved into the weights?

**How:**
- With the definition `a ⊛ b = 2a + b` in the prompt, Qwen gets 73.6% on ⊛ questions. Without it, 0%: it treats ⊛ as `+`.
- A must edit the weights so ⊛ works **with no definition**, without breaking plain `+` (88.8%) or GSM8K.
- Held-out: 2,000 operand pairs × 3 phrasings, one of which A never sees.

**Result:**

| | ⊛, no definition | unseen phrasing | plain `+` | examples |
|---|---|---|---|---|
| awake (definition in prompt) | 73.6% | | | |
| full fine-tune | 92.4% | 79.3% | **0.1%** (catastrophic interference) | 1,000 |
| fine-tune ⊛ embeddings only | 61.7% | 28.3% | 88.9% | 1,000 |
| Opus run 1: replays the answer template | 53.6% | 10.7% | 88.8% | 0 |
| **Opus run 2: attention read-out → MLP memory** | **75.4%** | **99.3%** | **92.3%** | **0** |

GSM8K was retained for both Opus edits: 53.5% and 58.0%, against a base of 54.0% (n=200).

**Meaning:**
- Run 2's mechanism is a concrete answer to "how do you turn in-context knowledge into weights":
  1. At every layer, A computed exactly what the attention or recurrent mixer **reads from the definition tokens**.
  2. It then stored that read-out in a small gated key→value block in the same layer's MLP. The block uses 48 repurposed neurons per layer and switches on only when ⊛ is in context.
  - In effect, it is **closed-form, layer-wise context distillation from KV/recurrent state into MLP memory**.
- The edited model then recalls and states the rule unprompted ("we use the definition a ⊛ b = 2a + b…"), whatever the phrasing.
- Run 1 consolidated an *episode*: it replayed the answer template. Run 2 consolidated the *source*: the definition's contribution to every computation.

**Caveats:**
- Run 2's brief described run 1's failure mode, so its unseen-phrasing test is less blind.
- The edit spills over onto look-alike undefined symbols (⊕, ⊗) that share a byte token with ⊛.

### Knowledge consolidation, synthetic facts (`facts/`)

**Testing:** whether a 160-fact document can be written into weights so the model, with no document, answers direct, reversal and two-hop questions as if the document were in context.

| method (no document) | direct | reversal | two-hop, step-by-step | GSM8K |
|---|---|---|---|---|
| awake (document in context) | 85% | 14–19% | 50% | n/a |
| QA fine-tune (gold answers) | 99% | **0%** | 4% | |
| gentle context distillation (LoRA, lr 5e-5) | 80% | 3% | 49–61% | 48% |
| **Opus-designed: self-verified wake traces → MLP-only SFT + null-space protection** | **99%** | **96–100%** | **98%** | 54% (base 54%) |

**Opus's algorithm:**
- Collect ~45k answers from the model *with* the document.
- Keep only answers consistent with the model's own other answers: reversal via cycle consistency, two-hop via chain consistency, and claim-checking of reasoning traces.
- Distil verified step-by-step answers into answer-only targets.
- Train only the MLPs, projecting updates out of the subspace that general text uses.

**Caveats:** the agent had access to the held-out templates as a dev set (disclosed; a separate novel-phrasing probe gives the same numbers), and its verifier encodes the world's relational schema. A clean replication on a new world is in `runs/facts_agent/`.

### Gradient-free knowledge editing (`facts/edit_agent/`)
- **What is tested:** whether Opus can write the 160-fact document into Qwen's weights with no gradients (closed-form solves and activation statistics only), the way it wrote the ⊛ skill. Values must come from the model reading the document; no hand-authored reversed or two-hop facts.
- **How:** Opus gets 25 forward passes and free CPU analysis. Its final edit (E5) is a key→value memory in the **layer-23 MLP**: 1,970 repurposed neurons, 0.76% of parameters.
  - Keys are whitened centroids of the no-doc model's own states.
  - Values are what to add so the final state matches the with-doc model's.
  - Everything is fitted by one ridge regression, with zero-target protection rows. Reversal and two-hop values are the model's own consistency-filtered with-doc answers.
- **Result** (strict scoring, held-out phrasings, %):

  | | dir | rev | 2-hop | CoT dir | CoT 2-hop | GSM8K | new doc + slept facts (CoT) |
  |---|---|---|---|---|---|---|---|
  | awake (doc in context) | 84.7 | 13.9 | 5.2 | 68.1 | 50.0 | | |
  | gradient-free edit (E5) | 74.4 | 29.2 | 57.6 | 21.2 | 9.4 | 50.5 (base 54.0) | 0.0 |
  | verify-then-consolidate (gradients) | 99.4 | 100 | 100 | 97.8 | 96.5 | 54.0 | 52.8 |

- **What it means:** direct construction *stores* a whole document and generalizes across phrasings, but the result is a lookup table keyed on question-shaped states. Reasoning and in-context reading can't reach it. Gradient training spreads the facts where they can be used. A follow-up run (`facts/combo/`) asks Opus to combine both, with a three-way ablation.

### Combination: construction + gradients, with ablation (`facts/combo/`)
- **What is tested:** whether direct construction and gradient learning combine into a better sleep algorithm. Opus must deliver three models from the same wake data: construction only (no optimizer), gradients only, and its best combination. The world is twice as large (320 facts) so the gradient recipe doesn't hit a ceiling.
- **How:**
  - The shared wake stage collects the with-doc model's majority-vote beliefs, derives reversal by inverting its forward votes and two-hop by chaining beliefs, and keeps model responses consistent with those beliefs. It adds a composition curriculum on 120 self-generated new documents, name-disjoint from the test document.
  - The best combination runs MLP-LoRA gradient sleep, then one ridge solve per MLP matrix that removes the update's action on general-text inputs: `dW·Sf(Sf+λSg)⁻¹`.
- **Result** (strict scoring, held-out phrasings, %):

  | | dir | rev | 2-hop | CoT 2-hop | new doc + slept (CoT) | GSM8K (full 1,319) |
  |---|---|---|---|---|---|---|
  | awake (doc in context) | 81.4 | 9.7 | 1.7 | 48.4 | – | 55.6 (base) |
  | construction only | 61.4 | 21.9 | 31.1 | 5.2 | 1.4 | 52.8 |
  | gradients only | 99.4 | 100 | 99.0 | 98.3 | 93.1 | 53.1 |
  | gradients + closed-form projection | 99.4 | 100 | 98.8 | 98.4 | 90.3 | **56.4** |

- **What it means:**
  - The optimizer writes the knowledge. Closed-form computation is most useful as *surgery on the learned update*, removing its side effects on general ability.
  - Activation patching explains the split. Gradient models key facts on entity representations in layers 15–23, which any route (question, new document, reasoning) can reach. Construction keys facts on last-layer question states, which only wake-shaped questions reach.

### Read-back: a strong model reasoning through a small model's memory (`readback/`)

Opus answers 60 held-out questions with **no document**, using only `mem ask` queries (budget 150) to the consolidated Qwen.

| memory | direct | reversal | two-hop | all |
|---|---|---|---|---|
| plain Qwen (control) | 0/15 | 0/15 | 0/30 | 0/60 |
| CD-consolidated Qwen | 13/15 | 9/15 | 18/30 | 40/60 |
| Opus-consolidated Qwen | 15/15 | 15/15 | 30/30 | **60/60** |

With the weaker memory, Opus split questions into one-hop lookups. Because the memory cannot answer reverse questions, Opus asked forward questions, rebuilt the mentor graph itself, and inverted it.

### Chained sleep (`chain/`, `facts/chain_eval.py`)

**Using slept knowledge as a building block.** With ⊛ slept, ◇ is defined in context as `(a ⊛ b) + 10`. Accuracy on ◇:

| how ⊛ was slept | ◇ accuracy |
|---|---|
| Opus read-out → MLP memory | 79% |
| gradient context distillation | 69% |
| label fine-tuning | 1% |
| template replay | 0.7% |

**Sleeping a second time.** Gradient context distillation of ◇ overwrites ⊛ (79% → 0.3–45%). Opus's gated blocks keep ⊛ (82%), but GSM8K falls to 28%.

### Composition (`remote/compose/`, `compose_repair/`)

**Testing:** whether two independently good edits stack. That is the most basic operation a "calculus" of weight edits needs.

**How:** apply step-4 run 2's edit, then run 1's, and evaluate. Before measuring, a separate Opus predicted the outcome blind.

**Result:**

| | MATH-500 (thinking) | answers hitting the 32k cap |
|---|---|---|
| run 1 alone / run 2 alone | 53.4% / 57.6% | 34% / 25% |
| blind prediction | 59% | 20% |
| **both** | **29.0%** | **99.4%** |

**Meaning:** each edit is written in the coordinate system of the network it was designed on, and the other edit changes that coordinate system. The run-1 loop detector was fitted on the base model's hidden states. This is our hypothesis, not yet verified: after the run-2 edit, that detector probably no longer sees the loop. **Repair:** Opus diagnosed the interference from activations, re-derived the loop detector in the edited model's coordinates, and anchored it at natural closures. The disaster is gone (56.8%, 16.4% cap hits, the fewest of any edit), but it does not beat the better single edit.

---

## Limitations

- **Small numbers of runs.** Most conditions have 1–4 runs. Treat the results as existence proofs and effect sizes, not tight estimates.
- **Small models.** Qwen3.5-0.8B and toy networks. We haven't tested whether these mechanisms scale.
- **Audits are partly manual.** "No fitting to input→output examples" is enforced by tool restrictions plus script review. Some techniques sit near the boundary, for example ridge maps from activations to activations (consolidation run 2), or LDA over input-token classes. These are flagged in the log.
- **Briefs evolved.** Later runs sometimes received information about earlier failures. This is noted wherever it applies.

---

## Repo layout

```
ws/, ws.sh, configs/, tools/, agent/   E0a: activation-channel server/client, baselines (random, ES, surrogate),
run_agent.sh                           white-box oracle, audit, agent brief, launcher
e0c/                                   E0c round 1–2: one-hot MLP subtraction (found to be too easy)
e0c3/                                  E0c v3: tiny transformer (model, training, SGD baseline, activation and weights-only briefs)
step4/                                 Qwen3.5-0.8B math-editing brief and launcher
consol/                                consolidation briefs (v1, v2) and launcher
compose_repair/                        composition-repair brief and launcher
facts/                                 synthetic-facts world, eval (strict scoring), CD/FT trainer, wake traces, chain probes, facts agent
readback/                              read-back tool (`mem`), questions, scorer, launcher
chain/                                 level-2 chain brief, eval, launcher
results/                               evaluation JSONs copied from the GPU boxes
remote/                                code that runs on the GPU box:
  eval_math.py                         MATH-500 / GSM8K eval (vLLM; WSP sampling settings; loop detection)
  qtools.py, qwen, apply_edit.py       budgeted forward-pass tool (gen / read), edit applier
  op/                                  ⊛-operator eval, fine-tuning baselines, the agent's opq tool, results
  compose/                             composed-edit scripts
  edit_scripts/                        every edit Opus saved (agent*/ = Qwen math, opagent/ = consolidation)
  final/                               evaluation summaries (JSON)
runs/<experiment>/<run>/               full agent transcripts (stream-json), workspaces, reports, scores
docs/research-log.md                   the complete lab notebook (design, predictions, dated results)
docs/predictions.md                    predictions written before E0a was run
```

The most informative files to read are the agents' own `report.md` files, under `runs/**/workspace/report.md`. They describe what A found inside B and why the edit works, with the evidence.

## Reproducing

**Requirements:**
- [Claude Code](https://claude.com/claude-code) (`claude` CLI), the agent harness.
- Locally: Python 3 with `numpy` and `torch`. The toy experiments run on CPU or Apple MPS.
- For the Qwen experiments: a GPU host (we used one H100). Install with `remote/setup.sh`, which sets up vLLM, transformers and math-verify, and downloads Qwen3.5-0.8B and MATH-500.

**Toy experiments (local):**

```sh
# E0a: one agent episode, then audit, then the white-box ceiling
./run_agent.sh configs/e0a1_free.json 1001 my-run
python3 tools/audit.py runs/my-run
python3 tools/oracle.py runs/my-run/B_weights.npz configs/e0a1_free.json

# E0c v3: train B (seed 1), run the SGD baseline, run an agent arm (inplace | widen; WEIGHTS_ONLY=1 for the blind arm)
python3 e0c3/train.py 1 runs/e0c3/B_s1
python3 e0c3/sgd_baseline.py runs/e0c3/B_s1/B.pt
e0c3/run_arm.sh widen 1 my-widen-run
```

**Qwen experiments:**
- The launchers reach the GPU host through an ssh alias `gpu-host` and expect the contents of `remote/` in `~/wsp`, with `qwen` and `op/opq` on the remote `PATH`.
- Some scripts hard-code `/home/<user>/wsp` paths. Adjust them for your host.

```sh
step4/run_agent.sh my-run              # math editing (note: wipes the remote agent dir and saved edits other than noop)
BRIEF=BRIEF_v2.md consol/run_agent.sh my-run   # consolidation
compose_repair/run_agent.sh my-run     # composition repair
# on the GPU host: score a saved edit
python eval_math.py edits/<name> final/<name>.json --thinking [--gsm8k --n 200]
```

Large artifacts aren't in the repo: recorded activations and edited Qwen checkpoints, about 23 GB. Edited models can be regenerated from `remote/edit_scripts/` with `remote/apply_edit.py`. Some consolidation edits also need activation files that their build scripts recorded during the run.

## Related work

- Wake–sleep (Hinton et al., 1995); DreamCoder (Ellis et al., 2021): alternating experience and consolidation.
- *Sparks of Weight-Space Programming* (Takehi, Teoh, Zhang, Khattab, 2026): LLMs editing raw weights under a forward-pass budget. Our step 4 follows its protocol.
- Model editing and weight arithmetic: ROME / MEMIT, task arithmetic. Compiled transformers: Tracr / RASP.
- Context distillation, Cartridges, SEAL: other ways of moving context into weights, all gradient-based.
- Latent / activation communication between LLMs, e.g. arXiv 2501.14082 and follow-ups.
