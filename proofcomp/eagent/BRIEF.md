# Research task: make a small model's WEIGHTS useful as memory for a strong reasoner

## Context
We study *parametric wake–sleep*: a strong model (you, Opus) works on a huge formal development, and a small trainable model is used as
**memory** — knowledge consolidated into its weights during "sleep", queried later while working. The development is a Lean 4 proof of
the Riemann hypothesis (~18,000 theorems, ~14M characters) — far larger than any context window.

What we already know (from earlier experiments, reported to you honestly):
- In a synthetic facts world, the best sleep recipe (which an Opus agent found) was: self-verified targets → MLP-only LoRA with
  null-space protection + KL to the base on general text → closed-form clean-up `dW' = dW·Sf(Sf+λSg)^-1`, λ=0.3. A strong model could
  then reason *through* such a memory (60/60 questions answered only by querying it).
- Here, a 7B Lean prover slept on this development with that recipe **cannot prove** this codebase's lemmas (≈5% solve rate, same as
  base), and as a **lemma index** ("which existing lemmas would prove this goal?") it loses badly to plain text retrieval:
  usable recall@10 on held-out goals — BM25 over statements 0.36 (val) / 0.405 (test); slept model generating names 0.10;
  slept model reranking BM25's top-50 0.31. 54% of the needed lemmas are not even in BM25's top 50.

## Your task
Find a way to make a trained model's weights **add** retrieval power beyond text retrieval: a system that, given a goal statement,
ranks the development's existing lemmas so that the ones its proof actually uses come first. You decide the approach — e.g. what to
consolidate (statements, proofs, usage/co-usage structure, Opus's compressed proofs), what the model is asked to do (generate,
score, embed, contrast, multi-step), how to combine with BM25, training objective, which base model — and you should *think hard*
about what weights can know that text matching cannot. Plain text retrieval as the final answer does not count; the trained model must
be essential, and you must report both model-only and any hybrid numbers.

## Data (on the GPU box, `~/wsp/eagent`; inspect with `eq get` / scripts)
- `train.jsonl` (11,406): `{file, name, stmt, used}` — a theorem's statement and the codebase lemmas its proof uses.
- `val.jsonl` (300 goals from 25 held-out files): same + `usable` = lemmas importable from that goal's file (score only these).
- `opus_train.jsonl` (94): same format, from Opus-compressed proofs of related files.
- `index.json`: every theorem in the development: full name → {stmt, file}.
- `general_lean.jsonl`: 300 general Lean prompt/response traces (for KL anchors / general statistics).
- `recog_common.py` (BM25 + prompt format), `csleep_train.py` (the facts-world sleep recipe ported to this setting; read it).
- Models: `~/wsp/pc/models/DeepSeek-Prover-V2-7B`, `~/wsp/pc/models/Goedel-Prover-V2-8B` (Lean provers), `~/wsp/pc/rec/m1/comb`
  (7B slept with the recipe on train.jsonl as name generation). Offline only (no downloads).
- **Metric:** usable recall@10, averaged over goals with ≥1 usable used lemma, excluding the goal itself. BM25 val = **0.359**.

## Tools
`ssh gpu-host eq py TAG < script.py` runs a script on one H100 (cwd `~/wsp/eagent`; torch/transformers/peft/vllm; max 1 h per call;
total GPU budget 5 h — `eq status`). `eq put/get/ls` move files. Keep long runs within the 1 h limit (checkpoint and resume).

## Deliverables (in `~/wsp/eagent`)
1. `predict.py` — `python predict.py GOALS.jsonl OUT.jsonl` reads goals `{name, stmt, file, usable}` and writes `{name, top:[20 names]}`
   (each goal ranked independently). It will be run once, by us, on a hidden test set (same format as val, from files you never see).
   It must run within 30 min on one H100.
2. `report.md` — what you tested, how, results (val numbers for every variant incl. model-only vs hybrid), and what it means.
Work in your local directory too (notes). No web access. Don't try to find or reconstruct the hidden test set.
