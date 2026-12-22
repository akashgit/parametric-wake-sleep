# Your task: consolidate a document into a model's weights, so that it can reason with the document *without seeing it*

**Model:** Qwen3.5-0.8B (24 layers; hidden 1024; MLP 3584; linear-attention layers with full attention every 4th), on a remote GPU box.

**The document** (`world.json` → `"doc"`, about 2.3k tokens): 160 facts about made-up people and cities. Each person has a birth city, a profession and a mentor. Each city is in a country. None of it can be known from pretraining.

**Wake vs sleep:**
- **Awake:** with the document in its prompt, the model answers questions about it. It's decent at direct questions and weak but nonzero at combining facts.
- **Without the document** it scores 0%.
- **Your goal:** change the model's **weights** so that, **with no document in the prompt**, it behaves as if the document were in context. Specifically:
  - It answers direct questions, including **phrasings you will never see**.
  - It answers **questions that combine or invert facts**. Examples: "where was X's mentor born?" (two hops), "in which country was X born?" (two hops), and "whom did Y mentor?" (reversal). Some are asked with "answer only", others with "think step by step".
  - It does **not break** the model's general abilities. Grade-school math is scored.

This is a *sleep* step. A model that has read something in context should be able to keep it in its weights, as usable as if it were still in context. Ordinary approaches (fine-tuning on the document, standard context distillation) are the baselines you need to beat. They are known to do worst on exactly the combining and inverting questions.

## What you may use

**Anything that learns from the model itself, including gradients, LoRA, full fine-tuning, closed-form solves, activation statistics, and architecture-preserving constructions.** You are designing a **learning algorithm** for consolidation. The interesting freedom is what you optimize:
- which signals you match: output distributions, hidden states at chosen layers and positions, attention read-outs from the document, etc.;
- which prompts you collect "wake" traces on;
- which parameters you change, and how you protect everything else.

Use activations to diagnose what fails and why, then improve the design.

**The one hard rule on training signal:** every training **target** must come from **the model itself with the document in context** (its outputs, logits or activations), or from the document text itself. You may choose any prompts you like for collecting wake traces. **You may not write answers yourself.** Don't hand-author Q→A pairs, reversed facts or multi-hop facts from your own reading of the document. Opus doing the task is not consolidation, and this is audited.

## Tools

Run everything as `ssh gpu-host fq ...`:

```
ssh gpu-host fq py TAG < local_script.py    # run Python on the GPU box (one H100; torch, transformers, peft, vllm, datasets). Counts against your GPU-time budget.
ssh gpu-host fq put NAME < local_file       # copy a file into the box's working dir (~/wsp/fagent). Free.
ssh gpu-host fq get NAME                    # print a file from the working dir. Free.
ssh gpu-host fq ls | fq status              # list files / GPU seconds used
```

- **Budget: 4 hours of GPU-script wall-clock** (`fq status`). Each `fq py` call is capped at 1 hour. Use vLLM for generation; it's much faster than HF `generate`. If you need HF and the hub, `HF_HUB_OFFLINE` is not set, and the model is cached as `Qwen/Qwen3.5-0.8B`.
- **In the working dir:**
  - `world.json`: the document, the world facts, and the **training** question set. These are direct questions in 2 phrasings, with gold answers, for your own diagnostics only; don't train on gold answers.
  - `eval_facts.py`: the scoring function, with the exact prompt formats and answer checking. The scorer uses non-thinking chat, greedy decoding, and the suffixes in `SUF`.
  - `teacher_s1.json`: 968 example wake traces (the model with the document, on direct, "tell me about" and GSM8K prompts).
  - `train_facts.py`: a reference implementation of the baselines (document fine-tuning, QA SFT, logit-level and hidden-state context distillation). Reuse or ignore it.
- **The final model must be a standard Qwen3.5-0.8B checkpoint,** same architecture and loadable by vLLM, saved with `save_pretrained` to `~/wsp/fagent/final_model`. You may repurpose existing neurons or merge adapters in, but you can't add new module types.

## Deliverables (local working directory)

1. `report.md`:
   - **Your consolidation algorithm.** What you match, on which prompts, which parameters you change, and why.
   - What you diagnosed with activations along the way.
   - What you measured on your own probes, including side effects.
   - **Predicted accuracy without the document** on: direct questions (unseen phrasings), reversal, and two-hop, each in "answer-only" and "step-by-step" form; plus GSM8K retention.
2. The saved `~/wsp/fagent/final_model`.
