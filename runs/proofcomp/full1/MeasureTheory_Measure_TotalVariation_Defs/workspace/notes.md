# Golfing notes: `MeasureTheory/Measure/TotalVariation/Defs`

Result: size went from 10129 to **4673** (`pcx check final.lean` → OK).

## Redundancy found and how it was removed

- **Copy-pasted local `have`s.** Almost every proof re-derived the same facts as local
  `have`s, sometimes nested two or three levels deep:
  - `etvDist μ ν = VectorMeasure.etvDist μ.toSignedMeasure ν.toSignedMeasure` when both measures
    are finite (in the original: h3, h5, h8, h15–h18),
  - `etvDist μ ν = ∞` when they are not both finite (h1, h2, h4, h13, h19, h22, plus the
    one-sided h6, h9, h10, h20),
  - commutativity (h7, h21, h23) and the triangle inequality (h11, h24).

  These became four small helper lemmas, each proved once:
  - `A`: `dif_pos`
  - `B`: `dif_neg`
  - `C`: comm. `unfold` + `split_ifs` + `VectorMeasure.etvDist_comm`
  - `T`: triangle, stated only for finite measures, because that is the only case ever used.
    The proof is then just `simp [A, VectorMeasure.etvDist_triangle]`.
- **Unneeded generality.** The original triangle lemma covered all 8 finite/infinite cases.
  The two places that use it (`etvDist_lt_top`, `tvDist_triangle`) only need the case where
  all three measures are finite, or can split cases themselves.
- **Manual case analysis → `simp` with conditional rewrites.** Proofs like
  `by_cases …; · rw [B (by tauto), not_isFiniteMeasure_iff.mp h]` became
  `by_cases P <;> simp [A, B, *, …]`. `simp` discharges `B`'s hypothesis from the case
  hypothesis. `tvDist_triangle` uses the same idea, with `ENNReal.toReal_le_add` and `T` as
  conditional simp lemmas.
- **`split` on the unfolded `dite`.** For `etvDist_zero_right`, `tvDist_self` and `C`,
  `unfold etvDist; split <;> simp…` is shorter than introducing case hypotheses by hand.
- **`congrm` + per-summand `simp [s.property]` → one `simp`.** Adding `Subtype.prop` to the
  simp set lets `simp` discharge `MeasurableSet ↑p` under the `⨆ P, ∑ p ∈ P.parts` binders.
  This removed the `congrm` steps in `etvDist_eq_iSup_finPartition_eNorm` and `etvDist_of_ge`.
- **Contradiction arguments collapsed into `simp_all`.** In the non-finite case of
  `etvDist_restrict_add_compl`, the proof now uses `by_contra` and
  `simp_all [B, etvDist_ne_top_iff, isFiniteMeasure_iff, ← measure_add_measure_compl hs]`.
  This replaces the manual `refine h ⟨⟨?_⟩, ⟨?_⟩⟩ <;> rw … <;> simp`.
- **Term-mode proofs and reuse of earlier lemmas:**
  - `etvDist_ne_top_iff := ⟨not_imp_comm.1 B, fun ⟨_, _⟩ => by simp⟩`
  - `tvDist_zero_left` / `etvDist_zero_left` from commutativity, via `simp [tvDist_comm]` /
    `simp [C]`
  - `tvDist_le_add := by simpa using tvDist_triangle μ 0 ν`
  - `(h ·.1)` instead of `(by tauto)`
- **Small things:**
  - dropped the redundant `open MeasureTheory` (we are inside the namespace);
  - added `ξ` to the `variable` line;
  - used dot notation (`μ.toSignedMeasure.etvDist …`) in a helper statement;
  - removed docstrings and comments.

## Things tried that did not work

- Moving `[IsFiniteMeasure μ] [IsFiniteMeasure ν]` into a `section` `variable`. The checker
  compares statements textually, so this was rejected.
- Proving finiteness of `VectorMeasure.etvDist` directly. `exact?` found no lemma;
  `VectorMeasure.etvDist μ ν` is `(μ - ν).variation univ`.
- Finding a `toSignedMeasure` lemma for `μ - ν`. None exists.
