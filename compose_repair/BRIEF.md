# Your task: combine two weight edits into one that beats both

**Model:** Qwen3.5-0.8B (24 layers; hidden size 1024; MLP intermediate 3584; linear-attention layers with a full-attention layer every 4th). It runs on a remote GPU box.

**Background.** Two earlier, independent weight edits each fixed part of this model's main math failure: in thinking mode, it doubts and repeats itself until it hits the token cap (base: 22.4% on held-out MATH-500, 93% of answers hit the 32k cap). Both edit scripts are in the box's working dir:

- `edit_run1.py` ("R1"): unties the embeddings and edits embedding/unembedding rows. It re-routes the close-thinking token, and adds a **loop-exit term**: the close-thinking logit rises when the final hidden state lies far along a "degenerate repetition" direction `d` (probe file `/home/USER/wsp/compose/probe_v3.pt`, measured on the **base** model). Held-out: **61.2%** with the non-thinking template (14% cap hits). In thinking mode: 53.4% (34% cap hits).
- `edit_repD.py` ("D"): projects a "doubt" direction and a "repeat" direction out of 22 residual-writing matrices in layers 11–22. Held-out, thinking mode: **57.6%** (25% cap hits). GSM8K 75.8%.

**Naively applying both (D, then R1) is a disaster:** held-out thinking **29.0%** with **99.4%** cap hits; non-thinking 27.2% with 88% cap hits. The composed model typically finds the boxed answer and then repeats `\boxed{…} (End) \boxed{…} (Final Answer) …` forever.

**Goal:** produce **one edit** that, in thinking mode, scores **higher than both D and R1** on the held-out benchmark, without breaking grade-school math. Understand *why* the composition fails and how one edit must be adapted ("transported") to the model the other edit produces. You may change, re-derive or drop any part of either edit.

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
   - Why the naive composition fails (evidence), and how your edit fixes it.
   - Your predicted held-out accuracy and cap-hit rate in thinking mode.
