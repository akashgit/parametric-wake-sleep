# Golfing notes for `HittingTime`

Score went from 9860 (`task.lean`) to **7895** (`final.lean`). The theorem statements and the two `def`s can't change, and they now make up most of what's left.

## Redundancy found and how it was removed

- **One characterisation does most of the work.** In the original, `le_hittingBtwn`, `hittingBtwn_le`,
  `hittingBtwn_le_of_mem'` and `le_hittingBtwn_iff` each unfolded the `if`/`sInf` separately.
  Now `le_hittingBtwn_iff` (`t ≤ hittingBtwn … ↔ t ≤ t₁ ∧ ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s`) is
  proved first, once (`split_ifs`, `le_csInf_iff`, then `simp`/`grind`). The other three are one-line projections of it.
  The lemmas were reordered so that it comes first; reordering is allowed.
- **Equalities and monotonicity via the characterisation.** `hittingBtwn_of_le`, `hittingBtwn_eq_start`,
  `hittingBtwn_univ`, `hittingBtwn_bot_top` and `hittingBtwn_eq_hittingBtwn_of_exists` are all
  `eq_of_forall_le_iff fun _ ↦ by simp [le_hittingBtwn_iff]; grind`. The monotone/antitone lemmas and
  `hittingBtwn_le_of_mem` are `le_of_forall_le fun _ ↦ by simp [le_…_iff]; grind`. This replaced the
  hand-written `le_antisymm` arguments, the case splits and `rcases le_total`.
- **`if` reasoning.** The `rw [hittingBtwn_def, ite_eq_left h]` / `split_ifs` / `by_cases hvisit` steps
  became plain `if_pos h`, `if_neg (by simp)`, `ite_eq_right_iff`. "Not in the `if` case"
  arguments became `grind [hittingBtwn]` or `grind [hittingAfter]`, and `byCases hittingBtwn_le_iff_of_exists …` picks
  the right branch without restating the condition.
- **Classical opened once.** One `open Set Classical` replaces the five `open scoped Classical in`
  prefixes. It also makes `byCases` available unqualified. Bare `em` became ambiguous, which is why `byCases` is used instead.
- **Sections and names.** The named sections are gone. The `Inequalities` and `OrderBot` section wrappers
  were dropped: re-declaring the variables keeps the same binder order, and the checker accepts it. The
  `Basic` section has to stay so that its `[Preorder ι] [InfSet ι]` don't leak into later lemmas.
- **Smaller tricks.** `▸` with the `…_eq_sInf_of_exists` lemmas plus `csInf_mem (s := {t | _})` (the set
  has to be pinned, otherwise elaboration fails); `mod_cast` in place of `WithTop.coe_le_coe` rewrites;
  `‹_›` in place of named `split_ifs` hypotheses; `f ..` argument ellipsis; `← not_le` in place of `lt_iff_not_ge`.

## Tried and reverted

- Removing `@[expose]` breaks the `rfl` lemmas (`_def`, `_comp`), because module export needs the def bodies.
- `grind` could not do `hittingAfter_eq_start` (it doesn't know the `WithTop` coercion is monotone),
  all of `hittingBtwn_le_iff_of_exists`, or all of `notMem_of_lt_hittingBtwn`.
- `if_pos`/`if_neg` produce deprecation warnings (the new names are `ite_eq_left`/`ite_eq_right`), but they
  are shorter, and warnings don't affect the check.
