# Shortening `task.lean` (Dynamics / HittingTime)

Score: 22926 → **5898** (`pcx check final.lean`: OK).

## Redundancy found

- **Unfolding equations copied into every proof.** About 30 proofs started with a local
  `have hN : ∀ f A t₀ t₁, hittingBtwn f A t₀ t₁ = if … then … else … := by intro …; exact rfl`
  (same for `hittingAfter`). I deleted all of them. The `ite` is now reached directly:
  `if_pos h` / `if_neg h` unify through the definition (their `Decidable` argument is
  implicit, so the classical instance needs no special handling), or `rw [hittingBtwn]` when
  a tactic proof needs it.
- **The same five auxiliary facts re-proved in nested `have`s**, often 3–4 levels deep and
  repeated in nearly every lemma:
  `hittingBtwn ≤ t₁`, `t ≤ hittingBtwn` (lower-bound criterion),
  `hittingBtwn ≤ t` for a visit `t ∈ [t₀,t₁]`, `hittingAfter ≤ t` for a visit, and
  `u ≤ hittingAfter` (lower-bound criterion). Each is now one top-level helper lemma
  (`hB`, `X`, `Y`, `P`, `Q`), proved once. They sit in a nested `section` whose single
  `variable [ConditionallyCompleteLattice ι]` replaces five copies of that binder.
- **Lemmas re-derived instead of reused.** `hittingBtwn_eq_sInf_of_exists`, `hittingBtwn_mem`,
  `hittingBtwn_le_of_mem`, `start_le_hittingBtwn_of_exists`, and the "≤ iff visit" fact
  were re-proved inline inside later lemmas. Later proofs now just call the earlier
  theorems (e.g. `hittingBtwn_eq_hittingBtwn_of_exists` uses `hittingBtwn_end_monotone`,
  `hittingAfter_bot_le_iff` uses `hittingAfter_mem_of_ne_top` plus
  `WithTop.untopA_le_iff`).
- **Case splits that a term can avoid.** `by_cases`/`split_ifs`/`simp` blocks became short
  terms: `if_neg λ ⟨_, _, h⟩ ↦ h` for the `_empty` lemmas, `ite_eq_right_iff` for
  `hittingBtwn_eq_end_iff`, `not_not.1 λ g ↦ h.ne (if_neg g)` to recover a visit from
  `hittingBtwn < t₁` or `hittingAfter ≠ ⊤`, `byCases … (if_neg h).le` for `hB`, and
  `le_antisymm` built from the helpers for the `univ`/`bot_top` lemmas. The `_lt_iff` lemmas
  use a contrapositive with the lower-bound helper instead of `rw` plus `grind`.

## Context and syntax savings

- A single `open Set Classical` replaces the three `open scoped Classical in` lines.
  Because `em` then becomes ambiguous, `hB` uses `byCases`.
- The shared variables `{f A t₀ t₁ t}` are declared once at namespace level. The Basic
  section only adds `[Preorder ι] [InfSet ι]` and is a `noncomputable section`, so the
  defs drop their `noncomputable` keyword. The Inequalities and OrderBot sections no longer
  re-declare these variables. This changes the order of implicit arguments in
  `hittingBtwn_eq_sInf_of_exists` and the two `bot_le_iff` lemmas; the checker accepted it.
  Docstrings were dropped.
- Smaller savings: `λ`/`↦` instead of `fun`/`=>`, `‹_›` instead of naming the
  `split_ifs` hypothesis, one-letter hypothesis names, membership in `Icc t₀ t₁ ∩ f ⁻¹' A`
  as a single hypothesis, `(csInf_mem (s := {t | _}) h).2` (the set has to be given for
  unification to work), `Eq.trans_le/trans_ge (if_pos …)`, and `.antisymm`.

## Tried and dropped

`grind` for the `lt_iff` lemmas (failed), `Function.mtr` (not in this Mathlib),
`WithTop.coe_untopA` (not in this Mathlib), `⟨⟩` for `x ∈ univ`, and `.not_lt` on helper
results (field notation fails on the unfolded `LE`).

`if_pos`/`if_neg` emit deprecation warnings (Mathlib now suggests `ite_eq_left` /
`ite_eq_right`); they are warnings only, and the check passes.
