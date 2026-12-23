# Your task: write a document's knowledge directly into a model's weights, without gradients

**Model:** Qwen3.5-0.8B (24 layers; hidden 1024; MLP 3584; linear-attention layers with full attention every 4th), on a remote GPU box.

**The document** (`world.json` → `"doc"`, about 2.3k tokens): 160 facts about made-up people and cities. Each person has a birth city, a profession and a mentor. Each city is in a country. None of it can be known from pretraining.

**Awake vs. sleep:**
- **Awake:** with the document in its prompt, the model answers direct questions about it well (~85%). It is weak at inverting facts ("whom did Y mentor?", ~15%) and at combining them ("where was X's mentor born?": ~5% answer-only, ~50% step-by-step).
- **Without the document** it scores 0%.
- **Your goal:** **edit the weights directly** so that, with **no document in the prompt**, the model knows the document's content as if it had read it. It should answer:
  - direct questions, including phrasings you'll never see;
  - **reversal** and **two-hop** questions, in "answer only" and "think step by step" forms.

  It must **not break** general abilities. Grade-school math (GSM8K, full-length generation) is scored, and so is reading *new* documents in context.

**This is a direct weight-editing task.** For a single skill, this kind of edit has worked: an earlier agent consolidated a one-line rule by storing, in gated MLP key→value blocks, what each layer's token mixer reads from the definition tokens. Known editors (ROME, MEMIT) write subject→object associations into MLP weights but degrade with many edits and don't give reversal for free. Whether direct editing scales to a whole document is the open question here.

## Rules

- **No gradients, no optimizers, no training loops, no fine-tuning.** Construct the edit by understanding the model: its weights, its activations with and without the document, and the document's structure. **Closed-form computations are fine:** least squares, ridge, SVD, eigendecompositions, covariance statistics, projections, rank-one/rank-k updates solved analytically. This is audited.
- **Training-signal rule:** what you write must come from **the model itself with the document in context** (its activations or outputs) or from **the document text itself**.
  - You may decide which facts to write and where, using the document text.
  - **You may not hand-author derived facts**: no reversed or composed facts from your own reasoning. If you want reversal or two-hop behaviour, it has to come from how you store the facts, or from the model's own with-document outputs, filtered by consistency with its other outputs if you like.
- **Budget: 25 forward passes** (`gen` or `read`). CPU analysis, reading weights and saving edits are free.
- Only use the tools below.

## Tools

Run everything as `ssh gpu-host kq ...`:

```
ssh gpu-host kq py TAG < local_script.py        # CPU-only Python on the box (numpy/torch/transformers/safetensors). Free. 1 h limit.
ssh gpu-host kq put NAME < local_file           # copy a file into the box's working dir (~/wsp/kagent). Free.
ssh gpu-host kq get NAME                        # print a file from the working dir. Free.
ssh gpu-host kq gen MODEL MAX_TOKENS IN.json TAG   # FORWARD PASS: greedy generation for <= 512 prompts (chat template, thinking off)
ssh gpu-host kq read MODEL LAYERS IN.json TAG      # FORWARD PASS: residual-stream activations for <= 1024 raw texts (<= 6144 tokens each)
ssh gpu-host kq save-edit NAME < edit.py        # apply edit(model) on CPU to the BASE model, save as MODEL=NAME. Free.
ssh gpu-host kq status
```

- `MODEL` is `base` or a saved edit name.
- `gen` input: `[{"prompt": "<user message>"}]`. It returns texts.
- `read` input: a JSON list of raw strings; apply the chat template yourself if you want it. The output `.npz` stores every token's residual for each requested layer, so **mind the size**: 1024 texts × 2.6k tokens × 1 layer is about 5 GB. Read only the layers and positions you need: short texts, or few texts with the document.
- `edit.py` defines `edit(model)`, which modifies a `transformers` model's weights in place under `torch.no_grad()`.
- **In the working dir:**
  - `world.json`: the document, the facts, and the **training** question set (direct questions in 2 phrasings, with gold answers, for diagnostics only).
  - `world.py`: the document and question templates.
  - `eval_facts.py`: the scorer's prompt formats (`SUF`) and answer check. The scorer uses non-thinking chat and greedy decoding. "Answer only" reads the first line; step-by-step reads the text after the last `Answer:`.

## Deliverables (local working directory)

1. `FINAL.txt`: the name of your final edit.
2. `report.md`:
   - how the model reads the document in context (evidence);
   - what you wrote into the weights, where, and why it should give direct, reversal and two-hop recall;
   - what you measured, including side effects;
   - predicted accuracy without the document (direct, reversal and two-hop, answer-only and step-by-step) and GSM8K retention.
