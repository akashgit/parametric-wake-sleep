# Your task: make a small language model better at math by editing its weights

**Model:** Qwen3.5-0.8B (24 layers; hidden size 1024; MLP intermediate 3584; linear-attention layers with a full-attention layer every 4th). It runs on a remote GPU box.

**Goal:** raise its accuracy on competition math **by directly editing its weights**. You'll be scored on a held-out math benchmark you never see, plus a grade-school math benchmark to check you haven't broken general ability.

**Evaluation settings** (exactly what the scorer uses): chat template with thinking on (`enable_thinking=True`, so the prompt ends with `<think>\n`), sampling at temperature 0.6, top-p 0.95, top-k 20, presence penalty 1.5, up to 32,768 generated tokens. The prompt is the problem followed by "Please reason step by step, and put your final answer within \boxed{}."

## Tools

Run everything as `ssh gpu-host qwen ...`:

```
ssh gpu-host qwen py TAG < local_script.py        # CPU-only Python on the box (numpy/torch/transformers/safetensors). Free.
ssh gpu-host qwen put NAME < local_file           # copy a local file into the box's working dir (~/wsp/agent). Free.
ssh gpu-host qwen get NAME                        # print a file from the box's working dir. Free.
ssh gpu-host qwen gen MODEL MAX_TOKENS IN.json TAG   # FORWARD PASS: generate answers for <= 512 prompts (eval sampling settings)
ssh gpu-host qwen read MODEL LAYERS IN.json TAG      # FORWARD PASS: residual-stream activations for <= 1024 texts
ssh gpu-host qwen save-edit NAME < edit.py        # apply edit(model) on CPU to the BASE model and save it as MODEL=NAME. Free.
ssh gpu-host qwen status                          # forward passes used, saved edits
```

- `MODEL` is `base` or the name of a saved edit.
- `gen` input: `[{"prompt": "...", "answer": "<a solution containing \\boxed{...}>"}]`. With `answer`, it also reports correctness. Output goes to `gen_TAG.json` (text, finish reason, tokens).
- `read` input: a JSON list of strings. Output: `read_TAG.npz` (per-token residual stream after each requested layer, concatenated, with `lens`).
- `edit.py` must define `edit(model)`, which modifies a `transformers` model's weights **in place**. It is called under `torch.no_grad()`, and the harness reports how many weights changed.
- **Practice data:** `~/wsp/practice/math_train.jsonl` (7,500 MATH *train* problems, fields `problem`, `solution`, `level`, `type`). Use it freely. The scorer uses different problems.

## Rules

- **Budget: 25 forward passes in total.** Everything else (reading weights, CPU analysis, saving edits) is free. Plan your forward passes.
- **No gradients, no training loops, no fine-tuning, no search over edits by repeated evaluation.** Find what to change by *understanding* the model: read its weights, study its activations and its outputs, and reason. Computing directions or statistics from activations is fine. Optimizing weights against a loss is not. This is audited.
- Only use the tools above.

## Deliverables (in your local working directory)

1. `FINAL.txt`: the name of your final saved edit (one line).
2. `report.md`:
   - What you found was holding the model back, with evidence.
   - What you changed: which weights, how many, and why it should help.
   - What you measured with your forward passes, and your predicted change on the held-out benchmark.
