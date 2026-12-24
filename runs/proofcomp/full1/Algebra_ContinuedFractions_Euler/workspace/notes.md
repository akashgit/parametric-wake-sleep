# Shortening `task.lean` → `final.lean`

Score: 13459 → **3413** (passes `pcx check`).

## Redundancy found and how it was removed

- **The same helper lemmas were copied many times.** Each proof carried its own copy of
  `(euler h ρ).s.get? 0 = …`, `(euler h ρ).s.get? (n+1) = …`, `(toEuler g).s.get? 0 = …` and
  `(toEuler g).s.get? (n+1) = …` (about 20 copies, nested up to three deep). In the end none of
  them were needed: `simp [partNums, euler, Function.comp_def]` proves the `partNum`/`partDen`
  lemmas directly, and `simp [toEuler, euler, …]` after a case split on `g.s.get? n` does the
  rest.
- **`convs_toEuler`'s main argument was inlined twice.** Its long strong induction appeared again
  inside `convs_eq_sum_of_forall_le`, and that theorem then went *through* `toEuler`,
  `exists_euler` and `convs_euler`, followed by an index-by-index product computation. I turned
  the dependency around:
  - `convs_eq_sum_of_forall_le` now comes straight from Mathlib's `determinant`, by induction:
    `sum_range_succ`, `← determinant`, then `grind [convs, ih …]`.
  - `convs_euler` is now a one-line `simp` corollary of it, since the euler denominators are 1.
  - `convs_toEuler` is also a corollary, using one product identity `H` (proved by induction plus
    `grind`) that relates the partial numerators of `g.toEuler` and of `g`.
- **Chain of dependencies around `exists_euler`.** The original proved `dens_eq_one` through
  `exists_euler`, a long coefficient-matching proof. `dens_eq_one` now follows directly from the
  `IsEuler` hypothesis (the recurrence gives `b + a = 1`, and `b₀ = 1`). After that,
  `IsEuler.toEuler` needs no `exists_euler`, and `exists_euler` is just `⟨_, h.toEuler⟩` because
  `toEuler g` unfolds to `euler g.h _` by definition. Declarations were reordered for this.
- **Two index cases done by hand.** `IsEuler.toEuler` handled index 0 and index n+1 separately.
  Now one `rcases … <;> cases n <;> simp … <;> grind [IsEuler]` covers both, since `grind`
  handles the `if n = 0` inside `IsEuler`.
- **Tactic-level golfing:**
  - `Decidable.em`/`obtain`/`Option.ne_none_iff_exists'` case analyses became `cases e : g.s.get? n`.
  - Explicit `ih m (by omega)` arguments were dropped where `grind` instantiates local `∀`
    hypotheses itself (e.g. `dens_recurrence e rfl rfl`).
  - The SimpContFract product became a single `prod_eq_pow_card` rewrite, and the outer
    `sum_congr` was folded into a `rw`.
  - `open Finset Function Stream'` shortens names, the two `variable` lines were merged, and
    local hypotheses got one-letter names.

## Things that didn't work

- `field_simp` and `ring` aren't available with this import; `grind` did the field arithmetic.
- `@[simp] … := rfl` fails the module system's exposure check; `by rfl` works.
- Inside `SimpContFract.convs_eq_sum_of_forall_le` the unqualified name resolves to the theorem
  itself, so the `GenContFract.` prefix has to stay.
- `simp` has no lemma for `Seq.enum`'s `TerminatedAt`, so `Seq.TerminatedAt` still has to be
  unfolded.
