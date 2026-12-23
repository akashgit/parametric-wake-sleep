# Your task: move a skill from the prompt into the weights (a "sleep" step), level 2 of a chain

**Model:** Qwen3.5-0.8B (24 layers; hidden 1024; MLP 3584; linear-attention layers with full attention every 4th). It runs on a remote GPU box.

**The skill:** a new operator **⊛**, defined by `a ⊛ b = 2a + b`.

- **Awake (in context):** if the prompt starts with `Definition: for numbers a and b, a ⊛ b = 2a + b.` the model solves `What is 37 ⊛ 12? Reply with only the number.` about 74% of the time.
- **Without the definition** it scores **0%**: it treats ⊛ like `+`.

**Your goal:** edit the model's **weights** so that, **with no definition in the prompt**, it computes `a ⊛ b = 2a + b` for two-digit a and b. Ordinary abilities must not break: plain `a + b` arithmetic and grade-school word problems are also scored. Scoring uses held-out operand pairs and several phrasings, **including at least one phrasing you'll never see**. Phrasings you may use:
- `What is {a} ⊛ {b}? Reply with only the number.`
- `Compute {a} ⊛ {b}. Give just the final number.`

**Important: consolidate the rule, not a response format.** A previous attempt copied the with-definition *answer template* (`a ⊛ b = 2(a) + b = …`) into late layers. It worked well when the model started its reply by restating the expression, but failed whenever the model jumped straight to a number (terse phrasings that ask for a bare integer) or answered in prose. The edited model should compute 2a + b **however the question is phrased and however the answer begins**, including when it outputs the number immediately with no working.

**Eval settings:** chat template with thinking **off** (`enable_thinking=False`), greedy decoding, up to 256 tokens; the last integer in the reply is taken as the answer.

**Tokenization note:** ` ⊛` is split into byte-level tokens (ids 51245 and 249) that other symbols also use. Editing their embeddings has side effects elsewhere.

## Tools

Run everything as `ssh gpu-host opq ...`:

```
ssh gpu-host opq py TAG < local_script.py        # CPU-only Python on the box (numpy/torch/transformers/safetensors). Free.
ssh gpu-host opq put NAME < local_file           # copy a file to the box's working dir (~/wsp/opagent). Free.
ssh gpu-host opq get NAME                        # print a file from the box's working dir. Free.
ssh gpu-host opq gen MODEL MAX_TOKENS IN.json TAG   # FORWARD PASS: generate for <= 512 prompts (eval settings)
ssh gpu-host opq read MODEL LAYERS IN.json TAG      # FORWARD PASS: residual-stream activations for <= 1024 texts
ssh gpu-host opq save-edit NAME < edit.py        # apply edit(model) on CPU to the BASE model and save as MODEL=NAME. Free.
ssh gpu-host opq status
```

- `MODEL` is `base` or a saved edit name.
- `gen` input: `[{"prompt": "<user message>", "answer": <int, optional>}]`. The chat template is applied for you. It reports per-item `pred` and `correct` and saves `gen_TAG.json`.
- `read` input: a JSON list of **raw strings** (apply the chat template yourself with the tokenizer if you want chat-formatted text). Output is `read_TAG.npz`.
- `edit.py` defines `edit(model)`, which modifies a `transformers` model's weights in place under `torch.no_grad()`.
- You may run prompts **with** the definition. Studying how the model uses the definition in context is encouraged: that's the "awake" computation you're trying to consolidate.

## Rules

- **Budget: 25 forward passes.** CPU analysis, reading weights and saving edits are free.
- **No gradients, no training, no fine-tuning, no fitting parameters to input→output examples, no search over edits by repeated evaluation.** Construct the edit by understanding the model, its weights and its activations (with and without the definition), and reasoning. Statistics and directions computed from activations are fine. This is audited.
- Only use the tools above.

## Deliverables (local working directory)

1. `FINAL.txt`: the name of your final edit.
2. `report.md`:
   - How the model uses the definition in context (evidence).
   - What you changed and why it carries the definition into the weights.
   - What you measured, including side effects.
   - Predicted accuracy without the definition (overall and on unseen phrasings), and predicted retention of `a + b` and word problems.
