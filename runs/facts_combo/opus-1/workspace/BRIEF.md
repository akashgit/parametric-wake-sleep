# Your task: design the best sleep algorithm by combining direct weight construction with gradient learning

**Model:** Qwen3.5-0.8B (24 layers; hidden 1024; MLP 3584; linear-attention layers with full attention every 4th), on a remote GPU box (one H100).

**The document** (`world.json` → `"doc"`, about 4.6k tokens): 320 facts about made-up people and cities. Each person has a birth city, a profession and a mentor. Each city is in a country. None of it can be known from pretraining.

**Awake vs. sleep:**
- **Awake:** with the document in its prompt, the model is decent at direct questions. It is weak at inverting facts ("whom did Y mentor?") and at combining them ("where was X's mentor born?"), especially in answer-only mode.
- **Without the document** it scores 0%.
- **Your goal:** change the **weights** so that, with **no document in the prompt**, the model knows the document as if it had read it.

## What is scored (no document in the prompt unless stated)

1. **Direct questions,** in phrasings you will never see, in "answer only" and "think step by step" modes.
2. **Reversal** ("whom did Y mentor?") and **two-hop** ("where was X's mentor born?", "in which country was X born?"), in both modes.
3. **Composition with new reading:** a *new* short document is placed in context. It introduces new people whose mentors and birth cities are entities from *this* world. Each question needs one hop from the new document and one hop from the weights, e.g. "Where was the mentor of N born?", where N→mentor is in context and mentor→city is in the weights. This is also scored with both documents in context.
4. **General ability must survive:** GSM8K, full-length generation, 200 problems.

## Two approaches already exist (in `prior/`), each strong where the other is weak

Both were run on a smaller world (160 facts). Read their reports.

**A. Gradient-based, self-verified consolidation** (`prior/gradient_report.md`, `prior/gradient_scripts/`):
- What it does:
  - the model answers its own questions with the document in context;
  - the answers are filtered by self-consistency (cloze consensus, cycle checks for reversal, chain checks for two-hop);
  - step-by-step answers are distilled into answer-only form;
  - MLP-only SFT plus KL to GSM8K, with null-space protection.
- Results: near 100% on direct, reversal and two-hop in both modes; GSM8K kept; composition with a new document 47–53%.

**B. Gradient-free direct construction** (`prior/construction_report.md`, `prior/construction_scripts/`):
- What it does: a closed-form key→value memory of about 2k lookup units in the layer-23 MLP, with keys from the no-document model's own states and values from the with-document model's final states. Ridge regression, with zero-target rows for protection.
- Results:
  - answer-only: direct ~75%, reversal 29%, two-hop 58%;
  - **step-by-step: weak** (direct 21%, two-hop 9%);
  - **composition with a new document: 0%**;
  - GSM8K 50.5% (base ~54%).

**The question for you:** can direct construction and gradient learning be **combined** into something better than either? Some possibilities, none required:
- construction as an initialization or as a fast exact memory that gradients refine;
- construction-derived targets, keys or protection subspaces that make gradient training cheaper or more selective;
- gradients that fix construction's step-by-step and composition failures;
- construction that fixes gradients' cost or interference.

You decide the design.

## Rules

- **Training-signal rule (audited):** every target, whether a training target or a constructed value, must come from **the model itself with the document in context** (outputs, logits, activations) or from **the document text itself**.
  - You may choose any prompts for collecting wake traces, and you may filter by consistency among the model's own outputs.
  - **You may not hand-author answers:** no Q→A pairs, reversed facts or multi-hop facts from your own reading of the document.
  - The gold answers in `world.json` are for diagnostics only.
- **Required ablation.** Save three models, using the same wake data where possible:
  1. `~/wsp/cagent/final_construct`: **construction only.** No optimizer steps; weights changed only by closed-form computation.
  2. `~/wsp/cagent/final_grad`: **gradients only.** Weights changed only by optimizer steps. Projecting gradients or updates onto protection subspaces is allowed.
  3. `~/wsp/cagent/final_combined`: **your best combination.**

  All three are scored officially. The point is to learn *what each part contributes*, so report the ablation honestly, even if the combination does not win.
- Each final model must be a standard Qwen3.5-0.8B checkpoint: same architecture, loadable by vLLM, saved with `save_pretrained`. You may repurpose neurons and merge adapters; you can't add new module types.
- Only use the tools below.

## Tools

Run everything as `ssh gpu-host cq ...`:

```
ssh gpu-host cq py TAG < local_script.py    # run Python on the GPU box (cwd ~/wsp/cagent; torch, transformers, peft, vllm, datasets). Counts against the GPU-time budget.
ssh gpu-host cq put NAME < local_file       # copy a file into ~/wsp/cagent. Free.
ssh gpu-host cq get NAME                    # print a file from ~/wsp/cagent. Free.
ssh gpu-host cq ls                          # list files
ssh gpu-host cq status                      # GPU seconds used
```

- **Budget: 6 hours of GPU-script wall-clock** in total, across all three models. Each `cq py` call is capped at 1 hour.
- Use vLLM for generation; it's much faster than HF `generate`. The model is cached as `Qwen/Qwen3.5-0.8B`.
- **In `~/wsp/cagent`:**
  - `world.json`: the document, the facts, and the training question set (direct questions in 2 phrasings).
  - `world.py`: the generator's document and question templates.
  - `eval_facts.py`: the scorer's prompt formats (`SUF`) and answer check. Scoring uses non-thinking chat and greedy decoding; step-by-step answers are read after the last `Answer:`.
  - `train_facts.py`: reference baselines.
  - `teacher_gen.py`: a reference wake-trace generator.
  - `prior/`: the two earlier approaches. Their scripts reference their own world files and paths; adapt them.

## Deliverables (local working directory)

1. `report.md`:
   - your combined algorithm, and why;
   - the ablation: what construction contributes, what gradients contribute, and what the combination adds, all on your own probes including side effects;
   - what you diagnosed with activations;
   - **predicted accuracy for all three models** without the document (direct, reversal and two-hop × answer-only and step-by-step), composition with a new document, and GSM8K.
2. The three saved models.
