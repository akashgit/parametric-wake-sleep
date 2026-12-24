# Task: make this Lean 4 / Mathlib file as short as possible

`task.lean` (in this directory) is a Lean 4 file that compiles against a recent Mathlib. Its proofs are long and redundant. Your job is to produce `final.lean`: a file that **compiles** and proves **the same theorems** with **as little proof text as possible**.

## Rules (enforced by the checker)

- **Imports:** the import header must stay exactly as it is.
- **Statements:** every theorem/lemma in `task.lean` must still be present, with the **same name, the same statement** (binders and type) and the **same attributes**.
- **New declarations:** you may add new `theorem`/`lemma` declarations, e.g. helper lemmas to factor out repeated reasoning. They count toward the size. No new `def`/`instance`/`axiom`/`macro`/`notation`.
- **Banned:** `sorry`, `admit`, `native_decide`, `axiom`, `implemented_by`, `extern`.
- **Context lines:** you may change `open`/`variable`/`section` lines if needed.
- **Score:** non-whitespace characters outside comments, excluding the import header. Lower is better; comments are free but pointless.

## Tool

```
pcx check FILE      # compile + verify + score FILE (copies it to a log). Budget: 40 checks.
pcx status
```

Compiling takes a few seconds. You cannot read Mathlib sources or other files outside this directory. Use your knowledge of Lean and Mathlib, and the compiler's feedback.

## Deliverables

1. `final.lean`: your best checked file (it must pass `pcx check`).
2. `notes.md`: what kinds of redundancy you found and how you removed them, in a few bullets.
