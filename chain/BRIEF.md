# Your task: move a skill from the prompt into the weights (a "sleep" step), level 2 of a chain

**Model:** Qwen3.5-0.8B (24 layers; hidden 1024; MLP 3584; linear-attention layers with full attention every 4th). It runs on a remote GPU box.

**Background: this model has already had one sleep.** An earlier consolidation wrote the operator `a ⊛ b = 2a + b` into its weights. With no definition in the prompt, it now answers `What is 37 ⊛ 12?` correctly most of the time, by recalling the rule from its weights. In the tools below, `base` refers to **this already-consolidated model**, not to the original Qwen.

**The new skill (level 2):** an operator **◇** that is defined **in terms of ⊛**: `a ◇ b = (a ⊛ b) + 10`, i.e. 2a + b + 10.

- **Awake (in context):** if the prompt starts with `Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.`, the model gets about 79% of ◇ questions right. It recalls ⊛ from its weights and composes it with the in-context definition.
- **Without any definition** it scores **about 0%** on ◇.

**Your goal:** edit the weights so that, **with no definition in the prompt**, the model computes `a ◇ b` for two-digit a and b. All of these must keep working:
- the earlier slept skill `a ⊛ b` (no definition);
- plain `a + b`;
- grade-school word problems.

The scorer also checks whether the model can **build on ◇ in turn**: a further operator defined in context in terms of ◇. A consolidation that behaves like the definition being present supports this; one that only maps questions to answers does not.

Scoring uses held-out operand pairs and several phrasings, **including at least one you'll never see**. Phrasings you may use:
- `What is {a} ◇ {b}? Reply with only the number.`
- `Compute {a} ◇ {b}. Give just the final number.`

**Consolidate the rule, not a response format.** The edited model should compute 2a + b + 10 however the question is phrased and however the answer begins.

**How the earlier ⊛ sleep was done (it worked well; you may reuse the idea or do something else).** At every layer, it recorded what the token mixer (attention or linear attention) *reads out from the definition tokens* when the definition is in context: C_l(p) = Mixer_l(h_def)[p] − Mixer_l(h_def with the definition tokens deleted)[p]. It then stored that read-out in each layer's MLP as a small gated key→value block. 48 low-use neurons per layer were repurposed; a ridge map went from the layer's no-definition MLP input to C_l(p), followed by an SVD truncation; and a gate fired only when ⊛ was in context. The previous agent's scripts for this are in `prev_cons_scripts/` in the working dir. Its data files are in `~/wsp/opagent/`, readable from `opq2 py` scripts. The earlier edit occupies some low-use neurons, so check which neurons are already in use before repurposing.

**Eval settings:** chat template with thinking **off** (`enable_thinking=False`), greedy decoding, up to 256 tokens; the last integer in the reply is taken as the answer.

**Tokenization note:** ` ⊛` and ` ◇` are split into byte-level tokens that other symbols share. Editing their embeddings has side effects elsewhere. Check the tokenizer.

## Tools

Run everything as `ssh gpu2 opq2 ...`:

```
ssh gpu2 opq2 py TAG < local_script.py        # CPU-only Python on the box (numpy/torch/transformers/safetensors). Free.
ssh gpu2 opq2 put NAME < local_file           # copy a file to the box's working dir (~/wsp/opagent2). Free.
ssh gpu2 opq2 get NAME                        # print a file from the box's working dir. Free.
ssh gpu2 opq2 gen MODEL MAX_TOKENS IN.json TAG   # FORWARD PASS: generate for <= 512 prompts (eval settings)
ssh gpu2 opq2 read MODEL LAYERS IN.json TAG      # FORWARD PASS: residual-stream activations for <= 1024 texts
ssh gpu2 opq2 save-edit NAME < edit.py        # apply edit(model) on CPU to the BASE model and save as MODEL=NAME. Free.
ssh gpu2 opq2 status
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
