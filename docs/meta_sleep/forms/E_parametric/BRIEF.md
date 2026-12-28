# Your task: answer a research question using a small model as your only memory

You worked on a research project ("parametric wake–sleep") for about a week, but you no longer remember any of it. A small language model (Qwen3-8B) has **absorbed the project's full written record into its weights**: the research log, every experiment report and notes file, the README, the status and prediction files, and the Lean notes libraries. It is now your **only** source about the project. You cannot read any files or use the web.

## Tool

```
ssh wsp2.minic mem ask "<any message>"     # one query to the memory model; returns its reply
ssh wsp2.minic mem status                  # queries used
```

- **Budget: 200 queries.**
- The memory model is small and imperfect. It may recall a number wrongly, mix up two experiments, or make something up with confidence. Answers to specific questions are more reliable than answers to broad ones. Cross-check anything important by asking in a second way.
- How you query is up to you: start broad ("list the main experiments"), then go deep on each, ask for numbers, caveats and what failed, and ask what was planned but never done.

## The question

**The original problem.** A machine-generated Lean 4 proof of the Riemann hypothesis (the "RH certificate") is ~17 million lines. A human-guided distillation (Sernau) brought it to ~300k lines (a "readable edition", 13.85M non-whitespace characters, and a "compact edition", 794 files / 113k lines). So the machine proof is mostly redundancy. The project's founding idea: the proof was that long partly because the model that wrote it had **no sleep phase**. It re-derived and carried everything in context and never consolidated what it learned into memory (text or weights).

For the last week we have run experiments on wake (in-context reasoning by Opus) and sleep (consolidating into text notes or into a model's weights), from tiny networks up to compressing files of the RH proof itself.

Using ONLY the memory you are given, answer:
1. **What have we learned** that bears on the original problem? Be specific; give numbers where your memory has them, and say how sure you are.
2. **What did we miss?** Wrong turns, unexamined assumptions, things we never tried.
3. **How would you now attack the original problem**, i.e. a much shorter and more understandable RH proof, ideally produced the way the founding idea suggests (a reasoner that sleeps)? Give a concrete plan: the first three experiments, what each would show, and the end state you are aiming for.

Write <= 1,500 words. Mark any claim you are unsure of with (?).

## Deliverables (in your current working directory)

1. `E_parametric.md`: your answer, headed `# Form E: parametric memory (weights)`.
2. `querying.md` (short, under 300 words): how you queried, what kinds of errors the memory made, and which parts of your answer you trust least.
