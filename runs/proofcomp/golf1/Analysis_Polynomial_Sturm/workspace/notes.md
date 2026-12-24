# Golfing notes for `Polynomial/Sturm` (checker score 25714 → 6033)

All 11 theorems keep their names, statements and attributes (the private one stays `private`).

## Kinds of redundancy found, and how each was removed

- **Docs and boilerplate.** Docstrings and section comments went. `noncomputable` and the final
  `end Polynomial` were not needed. `open Topology` was dropped because `𝓝` is never written.
  `open scoped Finset` became `open … Filter Finset`, so the `Finset.`/`Filter.` prefixes go
  (only `List.map_cons` needed its prefix back, because of `Finset.map_cons`).
- **Single-use `have`s with long type annotations.** Examples: `hmap`, `hmod`, `hinv`, `hsign`,
  `hV`, `hT`, `hd`, `hsplit`, `hab'`, `ha'`, `hb'`, `hp_mem`, `hprod`. These were inlined, or
  their types were dropped so Lean infers them (`have hr {s} (hs : …) {x} := mt (… (x := x))`).
  Where the target was a `rw` or `linarith`, the fact went straight into that call.
- **Repeated "divides the product, so no root" reasoning.** In
  `signVariations_sturmSeq_sub_eq_cauchyIndex` there was one helper for list members and a
  separate copy for the denominator of `q/p`. Now there is one divisibility lemma `hr`, plus a
  membership wrapper `hm := @hr _ (dvd_prod hs)` reused six times.
- **Mirrored a-side / b-side blocks.** These are the sign-congruence and interval-membership
  proofs. They became short term-mode proofs
  (`uIcc_of_lt ha ▸ fun x ⟨h, h'⟩ => h.eq_or_lt.elim (· ▸ hsa) …`) placed directly inside one
  `rw [...]`, which now also uses the private theorem to close the goal. The auxiliary
  midpoint `m` (`exists_between`) was replaced by chaining the second neighbourhood from `a'`.
- **Manual rewriting that one `simp only … at *` can do.** In the induction step, the
  separately proved `hmod` (with its `rfl`) and the targeted rewrites were merged into one
  `simp only [List.map_cons, eval_mul, toRatFunc, map_neg, neg_div, cauchyIndex_neg,
  Pi.neg_apply, signVariations_cons_cons_of_ne_zero …] at *`. That simp call unfolds
  `toRatFunc` the same way everywhere, so `linarith` sees matching atoms.
- **Hand-written term proofs that automation handles.** Examples: `p ≠ 0` from
  `p.eval a ≠ 0` (`by aesop`), the root-bound membership (`by simp [...]`), the
  filter-congruence step (`simp_all`), the split of `univ` at a non-root (`congr 2 with x; grind`),
  the `Iio` reflection (`simp only` then a single `simpa`, with no `hd`/`hT`), and case
  analysis via `cases … <;> simp [*]`.
- **Clumsy goal plumbing.** The `hT`/`hV` pair in the `Ioi` proof became one
  `convert … using 1`. That leaves two goals: `sum_congr` handles one, and
  `unfold; congr 3; exact map_congr_left …` handles the other. Elsewhere, `.trans … .symm`
  became `▸`, `rw …; ring` became `linarith [...]`, and the named `with | case1 | case2`
  arms became `· simp` / `next p q hp ih =>`.
- **Small syntax cuts.** `(h · <| .tail _ ·)` replaces `fun s hs => h s (mem_cons_of_mem _ hs)`,
  and `.head _` replaces `mem_cons_self`. Others: `(hm · · h1.2)`, `(hr hp _ · |>.false)`,
  `uIcc_of_lt`/`uIcc_of_gt` instead of `uIcc_of_le (… .le)`, and `by_cases` instead of
  `rcases eq_or_ne`.
