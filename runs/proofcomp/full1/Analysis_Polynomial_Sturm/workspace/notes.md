# Shortening `task.lean` → `final.lean`

Score: **4514** (the task file was 25714; the checker reports the original, un-flattened Mathlib proof at 7878).

## Redundancy found and how it was removed

- **Copy-pasted helper chains.** Each of the 4 theorems re-proved every earlier result as nested `have`s
  (`h1` → `h2` → `h3/h4` → `h5/h6/h8` → `h7/h9` → `h10`). The core induction (`h1`) appears 6 times and the
  interval-shrinking argument (`h2`) 6 times. I pulled out three top-level lemmas, each proved once:
  - `L1`: the Sturm-sequence induction (Cauchy index = difference of sign variations when every entry is nonzero at both ends).
  - `L2`: the Tarski query on `Ioo a b` (shrink to `(c, d)`, then apply `L1`).
  - `L3`: the Tarski query on `Ioi a` (pick `b` beyond all roots, then apply `L2`).
- **Intermediate lemmas that weren't needed.** The general-`q` Tarski versions for `Iio` (`h7/h9`) and `univ` (`h10`)
  are gone.
  - `card_roots_Iio` is proved straight from `L3` applied to `p.comp (-X)` with `q = (-1).comp (-X)`.
  - `card_roots_univ` is the sum of the `Iio`/`Ioi` card theorems at a non-root `a`, split with
    `Finset.card_filter_add_card_filter_not`.
  - The main `Ioo`/`Ioi` theorems are one-line `simpa [tarskiQueryOn] using L2/L3 1 …`.
- **Small helper facts folded into automation.**
  - `hmap`: one `simp only [sturmSignVariations, ← List.map_map, signVariations_map_sign]`.
  - `hmod` (the Cauchy index of `-p % q` over `q`): `← cauchyIndex_div_mod` in a `simp only`, then `toRatFunc`,
    `neg_div`, `cauchyIndex_neg` and `Pi.neg_apply` inside one `push_cast` before `linarith`.
  - The `signVariations_cons_cons_of_ne_zero` rewrites and `eval_mul` go into that same `push_cast`.
- **Simpler arguments in `L2` and `L3`.**
  - In `L2`, the "no root of the sequence near `x`" fact is built straight into the eventually-filter. That removes
    the separate `hroot`.
  - Also in `L2`, the point `b'` is chosen inside `Ioo a' b`, so the midpoint `m` is no longer needed.
  - In `L3`, the root bound uses `exists_max_root` plus `exists_gt (a ⊔ c)` instead of `bddAbove` on an inserted finset.
  - The four sign cases in `L3` collapse into one `<;> simp`.
- **Surface golf.**
  - A `variable` line holds the binders the three lemmas share.
  - Hypotheses have one-letter names.
  - Code uses `obtain … | …`, `.1`/`.2`, `mt` and `.elim (· ▸ h)`, and `refine .trans … (… .trans ?_)` chains.
  - Some binder types are left out and inferred by unification (`have R {s} t x m`).
  - `p ≠ 0` side goals are closed with `by aesop`, and `by simpa` closes goals using hypotheses in context.
