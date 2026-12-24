# Proof compression, Step 0: inline-then-compress on post-cutoff Mathlib files

- `flatten.py SRC.lean OUT_DIR`: builds a task. Helper lemmas are deleted and their proofs inlined at every citation as anonymous `have`s, recursively, and the result is verified to compile. Writes `orig.lean`, `flat.lean` and `meta.json`.
- `check.py TASK_DIR CAND.lean`: verifies a candidate (compiles; same imports; same target statements and attributes; no `sorry`/axioms; new declarations must be theorems) and scores it in non-whitespace characters. Recovery = (flat − cand)/(flat − orig).
- `scan.sh`: flattens every eligible Mathlib file added after 2026-07-01 (after the Opus 5.5 training cutoff).
- `agent/`: the agent tool (`pcx`), briefs and launchers.
- `bench/`: generated tasks.

Requires a local Lean 4 + Mathlib checkout at `~/frontier-math/proofcomp/mathlib4`, with `lake exe cache get` run.
