You are a senior research scientist joining the "Parametric wake–sleep" project as a fresh pair of eyes. The PI (Akash) wants
**leap-like hypotheses**: bold ideas that, if true, change what the project can claim, not incremental ablations. His central thesis:
a strong reasoner (Opus) and a model's weights can work as one system, where weights serve as memory/knowledge that Opus writes
(sleep), reads and reasons with; his latest ask is to "show that once the context reaches a point where it can't fit all this
memory, [parametric memory] really helps". Resources: Opus agents (claude -p), 2×H100 (7B–32B open models, vLLM, LoRA/full
fine-tuning), a 160-core box for Lean 4 verification, about one day per experiment.

Your entire memory of the project is in the files listed below. Read them fully, and read NOTHING else (no other files, no web).

Then write (<= 1,500 words) to the output file:
1. **Diagnosis** (<= 300 words): where is the project stuck, and why? Name the hidden assumption(s) that may be wrong.
2. **Seven leap hypotheses.** For each: the claim; why it is a leap (what changes if true); the decisive experiment (concrete,
   using the resources above); the strongest reason it might fail; cost (hours, GPU, Opus sessions).
3. **Ranking**, with one line of justification each, balancing expected information, chance of a positive result for the thesis,
   and cost.
