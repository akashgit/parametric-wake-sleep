# The question (identical for every memory form)

**The original problem.** A machine-generated Lean 4 proof of the Riemann hypothesis (the "RH certificate") is ~17 million lines.
A human-guided distillation (Sernau) brought it to ~300k lines (a "readable edition", 13.85M non-whitespace characters, and a
"compact edition", 794 files / 113k lines). So the machine proof is mostly redundancy. The project's founding idea: the proof was
that long partly because the model that wrote it had **no sleep phase**. It re-derived and carried everything in context and never
consolidated what it learned into memory (text or weights).

For the last week we have run experiments on wake (in-context reasoning by Opus) and sleep (consolidating into text notes or into
a model's weights), from tiny networks up to compressing files of the RH proof itself.

Using ONLY the memory you are given, answer:
1. **What have we learned** that bears on the original problem? Be specific; give numbers where your memory has them, and say how
   sure you are.
2. **What did we miss?** Wrong turns, unexamined assumptions, things we never tried.
3. **How would you now attack the original problem**, i.e. a much shorter and more understandable RH proof, ideally produced the
   way the founding idea suggests (a reasoner that sleeps)? Give a concrete plan: the first three experiments, what each would show,
   and the end state you are aiming for.

Write <= 1,500 words. Mark any claim you are unsure of with (?).
