# Pre-sleep leap list (written 2026-12-25 ~16:30, BEFORE the meta-sleep phase; baseline for comparison)

Context in my head right now: weights-as-facts memory failed (H3/H8/H5); weights-as-index worked for retrieval but didn't help
compression (H11 vs H5); text skills memory (library.md) is the big effect (Frames 0.666 vs 0.773); a prover slept on Opus's edits
shortens unseen proofs (24/48) and recovers ~16% of the text-memory gap (H13-lite); H13 2x2 (cap/rag x prover) running.

1. **Self-improving dream loop (no Opus):** prover dreams shortenings, Lean-verified wins become new sleep data, re-sleep, repeat
   (expert iteration). Does the skill compound beyond Opus's edits?
2. **Opus designs the skills consolidation** (Exp E, but for skills): Opus agent with a GPU and the edit data, objective = prover's
   Lean-verified shortening on held-out files. It may choose DPO (shorter vs longer), RL against Lean, whole-file targets, etc.
3. **Whole-file sleep:** train on (file -> Opus's compressed file) instead of per-proof pairs, so weights learn cross-declaration
   restructuring (the ~84% the per-proof prover can't reach).
4. **Prover as Opus's tool** (`skill shorten <decl>`) inside the session, verified, free of the check budget; Opus offloads local golf
   and spends its budget on restructuring.
5. **Skills read-back:** a model slept on the library notes regenerates the notes relevant to the current file (vs BM25 rag).
6. **Bigger skills prover** (32B, same recipe on edits): is the 16% ceiling capability-bound?
7. **Context distillation of the library into the prover** (teacher = prover with library.md in context, student without).
