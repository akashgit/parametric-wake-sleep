# Library

## Process notes (from New/Spanning/Frames/Lengths.lean: 26.7k -> 11.6k non-ws chars, 3/4 checks)
- Biggest win by far: delete module doc `/-! -/`, all docstrings (on defs, structures and structure fields
  too, which the checker accepted) and comments. Fixed statements are usually the bulk of what is left.
- Safe removals: the trailing `end`s at EOF (namespaces/sections can stay open), `noncomputable section`
  when every noncomputable def already says `noncomputable`, and variables that no statement uses.
- Keep `omit [Inst] in` and any explicit `{A : Type} ...` binders on fixed lemmas: they shape the statement.
- A `section ... end` that scopes a shadowing variable (e.g. `{l : ℕ}` vs an outer `{l : Type}`) is needed;
  an anonymous `section`/`end` works.
- Non-fixed helpers can get short names (`xI`, `nP`, `sF`, `CongrBelow.fR`). Avoid single uppercase letters,
  which might clash with something in Lib.
- Lean keeps elaborating after an error in one declaration, so one check shows every failing proof. Batch the
  risky edits, then revert only the ones that failed.
- I could not read the sandbox (/tmp/pc/...) or Lib sources, and `cp`/python were blocked. Use Read/Edit/Write
  and `tr -d ' \n\t' < f | wc -m` to count.

## Proof-compression patterns that passed
- `have h : T := by tac` then `rw [h]` becomes `rw [show T by tac]`.
- Long algebraic `rw [show big = expr by simp only [..]; ring]; exact mem` became
  `have : _ ∈ S.ofSize (k) := mem_term; convert this using 1; simp only [..]; ring`. That way the RHS
  expression is never written out. Give the size explicitly in the `have` so autoParams such as
  `(hij : i ≤ j := by lia)` can run.
- Inline `have h_term (b) : <long type> := ...` into `fun b ↦ term` inside `Finset.sum` lemmas: unification
  with the goal fills `?f`. Avoid tactic blocks inside such lambdas when an autoParam `by lia` of an outer
  lemma depends on a size they would fix. Otherwise pass the size as a named arg `(j := i + 2)`.
- `rw [mul_apply']` before `dotProduct_mem_ofSize` is unnecessary: `(X * Y) a b` is defeq to a dotProduct,
  so the term applies directly.
- `simp [foo, h1, h2, h3]` with every local hypothesis listed becomes `simp [foo, *]`. Extra hypotheses were
  harmless in that file.
- Merge sibling branches with `rcases ... with rfl | h <;> simp [...]` or `by_cases h : c <;> simp [..]`.
- `have h : n = m := by simp [...]` then `lia` becomes `simp [...] <;> lia` (`<;>` is safe if simp closes it).
- `rwa [mul_one, Nat.add_sub_of_le hij] at h` became `simpa [Nat.add_sub_of_le hij] using ...`.
- `X.left.mpr h` becomes `X.1.2 h`, `Or.inl` becomes `.inl`, and `(Nat.le_succ_of_le hj)` becomes `(by lia)`.
- `have hzero : (M *ᵥ o) (inl b) = 0 := by simp [ho b hb]; rw [hzero, mul_zero, mul_zero]` becomes
  `simp [ho b hb]` on the whole goal.
- A `fun b hb ↦ by rw [lemma, h]` proof of `x = 0` becomes `fun b hb ↦ (lemma).trans h`.

## Lemmas of this development (New/Spanning/Frames/Lengths.lean, namespace New.Floors[.Size])
- `Size T` structure: fields `ofSize`, `mul_mem_ofSize`, `sum_mem_ofSize` (card n ≤ 𝔰.r+1),
  `neg_mem_iff_and_star_mem_iff`, `zero_one_mem_ofSize i : 0 ∈ _ ∧ 1 ∈ _`, `splitGram_and_inv_mem`.
- `mem_ofSize_mono (h) (hij : i ≤ j := by lia)`, `neg_mem_ofSize`, `star_mem_ofSize`, `sub_mem_ofSize : α-β ∈ i+1`,
  `dotProduct_mem_ofSize (hw : ∀ a, v a ≠ 0 → w a ∈ ofSize i) (hv : v ∈ vecsOfSize j) : w ⬝ᵥ v ∈ ofSize (i+j+1)`,
  `HasMatrixSize.{mono,one,sub,mul,mulVec,inv}`, `hasMatrixSize_splitGram : S.HasMatrixSize 1 T.splitGram`,
  `form_mem_ofSize : star v ⬝ᵥ J *ᵥ w ∈ ofSize (i+j+3)`, `form_sub_form_mem_ofSize`, `det_mem_ofSize`,
  `det_mem_ofSize_of_last_row`, `adjoint_apply_mem_ofSize`, `{mem,smul,sub,single}_mem_vecsOfSize`,
  `lengthLeAt_one_iff`, `lengthLeAt_mulVec_iff`.
- `CongrBelow l ω ω' := ∀ k, l ≤ level k → ω' k = ω k`; `.refl/.symm/.trans/.apply_eStar/.smul/.mulVec/
  .form_eq_left/.sub_smul/.form_sub_form`; `IsOrthogonalBelow l ω := ∀ b, b.val < l → ω (eStar b) = 0`;
  `.of_congrBelow/.smul/.mulVec/.congrBelow_mulVec`; `le_level_eStar b : ϱ ≤ level (eStar b)`.
- `coe_weylRatio` (diagonal), `weylRatio_inv`, `card_subtype_succ_le_floorOf_eq`, `IsHead.star_head`.
- Lib facts seen: `oppositeIndex_involutive_and_floorOf_level k` (a 3-way ∧), `floorOf_level_cases k`
  (feed to grind), `partialUnitriangularGroup_mulVec_eStar`, `mem_partialUnitriangularGroup.1 hs k n hle hor`
  (rw-able directly), `unipotentBelow_mulVec_apply hu hω k hk`, `U.form_mul_inv_eq x`,
  `IsHermitianUnit.isUnit.map detMonoidHom : IsUnit J.det`, `level` unfolds by `simp [level]`,
  `change 𝔰.ϱ ≤ 2 * 𝔰.ϱ - b` for `level (eStar b)`. The tactic `lia` is available.

## Process notes (New/Spanning/Frames/Levels.lean: 38.2k -> 18.8k, passed on check 2 and was improved on check 3)
- **Fixed `instance`s are compared by their BODY too** ("definition instance:: changed"): keep instance
  proofs byte-for-byte (I also kept the `--` comment inside, to be safe). Docstrings on defs, structures
  and fields can still go. Fixed theorems only need the same statement.
- `cp`, `ls .checks`, `cat` and multi-command Bash were denied. Only `rcx check` and `tr ... | wc -m` worked,
  so keep exact Edit strings around to revert. `replace_all` Edit on local hypothesis names (`h_split` -> `e7`)
  saved about 300 chars safely. Rename longer names first when one is a prefix of another (`h_formula` before
  `h_form`), and never rename binders that appear in fixed statements.
- Helpers that are not fixed (`floorIndexEnum_injective`...) were renamed `fI/mR/gI/fQ/iF/dS/fN`. Their
  `omit [..] in` lines could be dropped: the extra instance arguments are found at the use sites.
- Removing `section X` (no `end` at EOF) and unused `variable`s (`{ν ρ} [SFinite ν] {s} {S} (b)`) was fine.

## Patterns that FAILED (Levels)
- A `by` block as an argument whose type still has metavariables until later arguments are elaborated
  (e.g. `lemma_of_factor (by rw [groupMeasure, ...]) ...`): rw ran on a goal with mvars and failed. Keep a typed `have`.
- `⟨h1, by exact mul_mem ..⟩` against `t ∈ H ⊓ K`: the anonymous constructor unfolds to *Set* membership and
  `mul_mem`/`inv_mem` then fail to synthesize instances. Use `Subgroup.mem_inf.2 ⟨h1, by ...⟩`.

## Patterns that PASSED (Levels)
- `refine ⟨by fun_prop, b.lastCases (by simp ..) fun a ↦ ext_of_lintegral _ fun Φ hΦ ↦ ?_⟩`.
- `have h : A = B := by tac; rw [h]` became `rw [show A = B by tac, show C = D by tac2]`, even with multi-line tactic blocks.
- Typed `obtain ⟨..⟩ : ∃ .. := lemma` -> drop the ascription; `obtain ⟨a, b⟩ := (hs : s ∈ H ⊓ K)` works.
- `fun_cases floorMeasure` then case 1 handled separately, then `all_goals simp [lemmas.., *]`.
- `rw [← hμ]; exact ..` became `subst hμ; exact ..`. (I avoided `hμ ▸`.)
- Eq chains instead of calc: `(congr_lemma rfl fun x hx ↦ by rw [..]).trans <| (mp1.lintegral_comp hf).trans <|
  (mp2.lintegral_comp hf).symm.trans (congr_lemma rfl h).symm` (the `by` blocks run after unification).
- `simp [..] <;> grind` closed goals like `(∀ c : Fin n, a < c → a ≠ c) ∧ ...`, which the original proved
  with suffices + simpa.
- `obtain c | (k | z) | c := i <;> simp [.., show a.val ≤ 𝔰.n by grind]` merged 4 branches.
- Dropped type annotations: `let μ := ..`, `let V := {..} → A`, `set d := ..`, `∫⁻ x, f x ∂μ` (no `: T.G`),
  `let avg (y : T.G) := ∫⁻ x, f (x * y) ∂ρ` (no `: ℝ≥0∞`).
- `intro h; have q : X := ..; rw [h] at q; exact hne q.symm` became
  `exact fun h ↦ (by simp .. : _ ≠ 0) (by rw [← mp.map_eq, h, Measure.map_zero])`. rw matched `F.floorMeasure ↑⟨l,hl⟩`
  against `F.floorMeasure l`.
- Put `mconv_comm_of_ae (F.ae_floorMeasure_mem.mono lemma)` directly in a `simp only [...]` list (no typed have).

## Lemmas of this development (New/Spanning/Frames/Levels.lean, namespace New.Floors.PlaceData)
- `PlaceData ι T m` (extends HyperbolicBasis): `topFloorMeasure, measureH, levelUnit, closePairs, boxSet,
  positions`, `topFloorMeasure_mem_and_map_eq`, `measureH_mem_and_invariant_and_le_one` (3-way ∧).
- `floorMeasure l` (if l<ϱ: weylLaw ∗ heisenberg; =ϱ: top; =n: measureH; else dirac 1), `ae_floorMeasure_mem`,
  `lintegral_floorMeasure_congr` @[congr], `floorMeasure_top` @[simp], `partialGroupMeasure = descConv (η∗θ)`,
  `groupMeasure`, `quotientMeasureFrom l` @[simp], `measurePreserving_orbitPoint b`,
  `measurePreserving_mulVec_orbitPoint b hs`, `lintegral_floorMeasure_mul_right hS hf_inv hs`,
  `partialGroupMeasure_mconv_dirac (h : l+i=ϱ+2) hs`, `partialGroupMeasure_ne_zero`,
  `lintegral_mul_left_eq_of_factor`, `lintegral_weylRatio_mul`, `lintegral_partialGroupMeasure_weylElem_inv_mul`.
- Lib facts seen: `floorGroup_eq_bot (h : 𝔰.n < l)`, `exists_floorGroup_mul_unipotentBelow`,
  `exists_floorGroup_mul_floorUnipotent`, `exists_factor_orbitPoint`, `ae_mem_floorUnipotent`, `ae_descConv_mem`,
  `ae_mem_mconv hμ hν hS`, `mconv_comm_of_ae`, `lintegral_mconv_dirac`, `lintegral_mconv_symm`, `dirac_mconv_dirac`.

## Process notes (New/Spanning/Frames/TwoGauges.lean: 20.1k -> 10.2k, passed on check 3; check 4 = renames)
- **Inline non-fixed helper lemmas that have a single use** into the fixed lemma's proof. Their signatures
  (hK/h_near/hs binders) are large. That saved about 1.5k here (3 helpers became `have`s or proof bodies).
- One check shows the errors of every declaration, so after check 1 only the failing one needs work.
- **Indentation parse trap**: inside `by simpa using f x` a continuation arg on the next line must be indented
  past the column of `simpa`, not just past `by`. Otherwise you get "unexpected token '('; expected '⟩'".
- Bash: `tr -d ' \n\t' < f | wc -m` and `rcx check` worked. A grep chained with `;` was denied.
- `replace_all` renaming: a pattern with a trailing space (`"h_p "`) also eats the space. Rename to the bare name.

## Patterns that PASSED (TwoGauges)
- `obtain ⟨f, hf, hfl⟩ := hg` where `hg : S.InducedLengthLe ..` / `HasShortDual` (defs that unfold to ∃) needs no
  type ascription. The nested AgreesModulo is flattened too: `⟨ζ, hζ, h1, hζl, ζ', hζ', hζa⟩ := h_dual`.
- `have h := lemma args..` with no type, then `rw [A, B, C] at h` instead of stating a long size type.
  Forward `rw [hω₁.form_sub_form ho hζ h1 hζ'] at h` needs no `(T := T)` (the ← direction did).
- `convert mem_vecsOfSize_mono (j := <goal size>) (sub_mem_vecsOfSize (mono ..) (..)) using 1` then
  `simp only [ω₀, mulVec_add, mulVec_sub, mulVec_smul]; module`. The vector identity is never written out.
  convert elaborates without the goal, so give the outer `j :=` explicitly.
- `set ω₀ := e` (no `with`); then `simp [ω₀, ..]` / `simpa only [ω₀, ..]` unfolds it.
- Induction step: `convert ih .. (h.of_succ ..) using 1; ring` instead of `rw [show t + k*(j+1) = .. by ring]`.
  Use `(by lia)` for `a < j+1` side goals inside `fun a ha ↦ hg a (by lia)`.
- `obtain rfl := funext fun m ↦ h1 m (Nat.zero_le _)` substitutes ω := expr. `(by simp [IsOrthogonalBelow])`
  proves `IsOrthogonalBelow 0 v`.
- `rw [← zero_add i]; convert neg_mem_ofSize (h2 n) using 1` gets rid of a `0 + i` size mismatch.
- `rw [← inv_mul_cancel_left s g]; exact (hX.mul hY).mono (by nlinarith)`: the coercion of a T.G product to a
  matrix product is defeq, so no ascribed `have`.
- `rw [det_Z, Units.inv_mul_cancel_left, add_comm] at this; simpa using this`. Avoid simp on `(∏ ..)⁻¹`
  because simp distributes it (prod_inv_distrib, Units.coe_prod).
- `let Z := M.submatrix R fun d ↦ ..`, `let L := of fun b d ↦ ..`, `let X := x.val.val`, `(1 : Matrix _ _ A) m k`,
  `S.HasMatrixSize n g.val.val` (same term as `(g : Matrix ..)`): all fine without the long type.
- A whole `GaugesDifferLe.on_whole_space_of_hasShortDual` call with lambda args `fun a ha ↦ ⟨_, .refl _ _, ..⟩`.
  Put the object first as `(show S.GaugesDifferLe 1 1 (1*s⁻¹) j 0 from fun i ω hω _ ↦ ⟨..⟩).on_whole_space..`
  so r/g/g' are fixed before `(by simp)` runs, and pass `(c := ..)`.
- `choose p1 p2 hc using fun (a : Fin 𝔰.ϱ) (ha : a < j) ↦ lemma .. ha` (no typed `have` first).

## Patterns that FAILED (TwoGauges)
- `simpa using sub_mem (single_mem ..) (h : Mᵀ e ∈ ..)` against a goal with `1 *ᵥ Pi.single e 1`: simp sends
  `1 *ᵥ single` to a row of 1 (via mulVec_single_one), not to `Pi.single`. Keep the hypothesis in the same raw
  shape as the goal, `(1 : Matrix ..) *ᵥ single - M *ᵥ single`, so both normalise alike.

## Lemmas of this development (New/Spanning/Frames/TwoGauges.lean, namespace New.Floors.Size)
- `leadingMinor_mem_ofSize hξ hξ' hg hγg hj : leadingMinor (T.frameGram γ) j ∈ ofSize (9*n)`.
- `GaugesDifferLe.of_succ hr_star hr_size hg hg' h_dual h : GaugesDifferLe r g g' a (t + (4c+12))`,
  `.on_whole_space_of_hasShortDual hr_star hr_size hj hg hg' h_dual h : .. 0 (t + (4c+12)*j)`,
  `.hasMatrixSize_sub_one hr_star (h : GaugesDifferLe r g (g*x) 0 i) : HasMatrixSize (i+4) (r⁻¹ • (x - 1))`.
- With hK/hj/h_near/hs_near: `head_products_mem_ofSize .. : ∀ l ≤ j, ↑(∏ range l, p) ∈ ofSize (9n)`,
  `dual_mem_vecsOfSize .. hp ha : s *ᵥ single (eStar a) 1 ∈ vecsOfSize (8ϱ+1)`,
  `head_entries_mem_ofSize .. hp ha : p a ∈ _ ∧ (p a)⁻¹ ∈ _ ∧ ∀ i, s i (eStar a) ∈ ofSize (10n)`,
  `hasMatrixSize_of_isHead .. hp hs_unip : HasMatrixSize (60n²) g ∧ HasMatrixSize (99n²) (w_p⁻¹ * g)`.
- Lib facts seen: `U.form_mulVec_mulVec` (forward: `star (u*ᵥv) ⬝ᵥ J*ᵥ(u*ᵥw) = star v ⬝ᵥ J*ᵥw`),
  `U.form_mul_inv_eq`, `splitGram_mulVec_apply (e := ..) i hi`, `leadingMinor_frameGram_weylElem`,
  `leadingMinor_frameGram_partialUnitriangularGroup_mul`, `partialUnitriangularGroup_apply_eStar`,
  `det_eq_one_of_unitriangular (lev := id)`, `det_of_isLowerTriangular`, `inverse_star_unit`.
  `lia` knows `𝔰.n = 𝔰.ϱ + 1`, and nlinarith closes the size bounds.

## Process notes (New/Spanning/Frames/Correlations.lean: 24.6k -> 11.2k, passed on check 1, improved on checks 2 and 4)
- The first full rewrite passed as-is. After that, batch the micro-edits (an unknown failure shows as a 1-line error), revert, and recheck.
- Fixed `structure`s: the field docstrings could be dropped (passed). `theorem` -> `lemma` passed. Merging `{g y : T.G} {s : T.G}`
  into `{g y s : T.G}` keeps the binder order, so it passed. Do NOT merge in a way that reorders binders (e.g. k vs d).
- Three `variable` blocks with different binder orders were kept as `section ... end` / `namespace PlaceData` scopes
  inside a single `namespace New.Floors` (no `end`s at EOF). Opens that I dropped without trouble: `Function Filter` (sec 1; `↿` is
  global notation), `Finset`, and `Set` where unused.
- A helper that needs fewer instances than the section has: declare it BEFORE the `variable` line with its own binders
  (`lemma xO {A} [CommRing A] {𝔰 : Shape} {a : Fin 𝔰.ϱ} : ...`). That is shorter than an `omit [..] [..] [..] in` line.

## Patterns that PASSED (Correlations)
- Term-mode destructuring of defs that unfold to ∃ (`IsNear`): `let ⟨ξ, hξ, h⟩ := hy` and `⟨fun ⟨η, hη, h⟩ ↦ ⟨..⟩, fun ⟨..⟩ ↦ ..⟩`
  for an iff. Set-product membership as a pattern: `fun ⟨ξ, hξ, x, hx, e⟩ ↦ .. by rwa [← e, ..]` (no `open Pointwise` needed).
- `(h.measurableSet).congr <| Set.ext fun g ↦ ⟨.., ..⟩` (`MeasurableSet.congr` exists) instead of `have h_eq; rw [← h_eq]`.
- `hs1.inter ((isCompact ..).matrix.measurableSet.preimage (by fun_prop))` directly against `MeasurableSet Γ.positionsOfSize`
  (a sep-set def): the unifier solved both sets.
- `rw [lemma_with_hyp]` that leaves the hypothesis as a later goal: `rw [quotientMeasureFrom_eq_succ_mconv, mconv_apply_eq_lintegral]`
  ... `exact measurable_mul_const c measurableSet_isNear` at the end. This avoids writing the set type. Also
  `rw [.., integral_integral_swap]` then `· simp only [..]` and `exact hk.iQ.comp_measurable measurable_mul` (needed because
  standalone elaboration can't solve `uncurry ?f =?= g ∘ mul`). Goals come out [main, side goals in order]; bullets can be dropped.
- `rw [← setLIntegral_eq_of_support_subset (s := S)]` followed by
  `exact (lintegral_mono fun σ ↦ ih ..).trans (by rw [setLIntegral_const, pow_succ]; gcongr; simpa using hV ..)`.
- `filter_upwards [..] with x hx h using term`. `obtain rfl | hl : P ∨ Q := (by lia) <;> simp [*, union of both lemma lists]`
  (the parens are needed, otherwise `<;>` goes inside the `by`).
- `have hl k (hk : ..) : ..` (bare binder). Inline `have h_inl`/`hv` facts as simp args:
  `simpa [h_congr k (by grind [..]), show k ≠ inl a from fun h ↦ hk (by simp [h])] using h_short k`.
- Term-mode `have := hk.1; .integral_prod_right (by fun_prop)`. fun_prop sees a term-mode `have`.
- In `simpa [..]` of a merged two-stage simp (`hk.3 s h2` for conj plus unfolding of `partialCorrelation, descConv`), it worked in one call.
- `(heisenbergElem_mem_floorUnipotent a t).1` worked with no `(T := T)` once the expected type fixed T. Leave out `(l := l)` in rw when the
  other occurrence of the pattern is hidden inside a folded def.

## Patterns that FAILED (Correlations)
- `rw [show X = _ by rw [..]; exact ..]`: the inner rw's closing `rfl` assigns the `_` to the wrong thing. Write the RHS out.
- A simp arg `(fun h ↦ hk (by simp [h]) : k ≠ inl a)` gave "Type mismatch after simplification". Keep `show k ≠ inl a from ..`.
- Don't put `simp` lemma `hk.foo_eq (l := l)` without `(l := l)`: an unfolding equation for `F l` in terms of `F (l+1)` loops.

## Lemmas of this development (New/Spanning/Frames/Correlations.lean, namespace New.Floors)
- `PlaceData.IsNear j g := ∃ ξ ∈ partialUnitriangularGroup j, ξ * g ∈ F.boxSet`; `isNear_mul_iff` @[simp], `IsNear.anti`,
  `IsNear.of_floorGroup_mul h hx (hji := by first | rfl | lia)`, `measurableSet_isNear`, `quotientMeasureFrom_isNear_le`.
- `Gauge F extends Size T`: `loss`, `isCompact_ofSize j`, `two_le_loss`, `hasMatrixSize_boxSet hx : HasMatrixSize 1 x.val.val`,
  `.one_le_loss` @[simp], `.leadingMinor_mem_ofSize_of_isNear`, `.positionsOfSize`, `isBalanced_of_isNear`, `orbitPoint_mem_vecsOfSize`.
- `IsPairingKernel j k d` fields: 1 measurable, 2 equivariance, 3 conj_eq_self, 4 exists_lintegral_le, 5 isNear_of_..ne_zero;
  `.mono`, `.integrable_partialCorrelation_succ`, `.partialCorrelation_eq_integral_floorMeasure`, `.enorm_partialCorrelation_le`,
  `.partialCorrelation_mul_left`, `stronglyMeasurable_partialCorrelation` @[fun_prop]. `congrBelow_sub_one_mulVec`, `Size.mem_vecsOfSize_*heisenbergElem`.
- Lib facts seen: `mconv_apply_eq_lintegral hs`, `mem_ofPred_eq`, `integral_mconv hint`, `ae_descConv_mem`, `IsOrthogonalBelow.mulVec h hs hle`,
  `.congrBelow_mulVec hν k hk`, `floorGroup_apply_besselFrame`, `unipotentBelow_eq_besselU 𝔰.ϱ.le_succ`, `partialUnitriangularGroup_add_two_eq_besselU`.

## Process notes (New/Spanning/Frames/QuadricVolumes.lean: 26.3k -> 13.5k, passed on checks 3 and 4)
- Check 4's micro-edits all passed: `Place.modulus` -> `modulus` (Place is opened), `Function.Injective` -> `Injective` in proofs,
  `open BesselIndex in` -> `BesselIndex.level`, and a `have hz` inlined as a `show .. by split_ifs ..` simp arg inside `Fintype.sum_eq_single`.
- **Fixed names are matched TEXTUALLY as declared.** A fixed.json entry `Gauge.foo` must be written `lemma Gauge.foo` OUTSIDE
  `namespace Gauge` (inside it gives "missing target"). Entries without a prefix (`exists_blocks`) were declared inside `namespace Gauge`: keep them there.
  So `end Gauge` comes before the `Gauge.`-prefixed ones (the body still resolves `Gauge.*` names unqualified).
- **Binder names in fixed statements ARE compared** ("statement of X changed"). A `replace_all` of `h_ne` -> `hN` also hit `h_near`
  -> `hNar`. Before a replace_all, check that the pattern is not a substring of any statement binder.
- Bash: `cat`, `grep`, `ls` and `cp` all denied. Only `tr -d ' \n\t' < f | wc -m` and `rcx check` worked. Read context.lean with the Read tool.
- Non-fixed lemmas that are unused in the file (e.g. `PlaceData.lintegral_floorQuadricMeasure_eq` and its helper) can simply be deleted.
- A `section`/`omit [..]`/`end` block for fixed lemmas whose statements omit instances must stay (the omit changes the statement).

## Patterns that PASSED (QuadricVolumes)
- Inlining a single-use helper with a huge hypothesis (`hΦ`, duplicated from the caller) into the caller's calc step after `gcongr with v`:
  `rw [show D *ᵥ v = u.val • v by simp [D, smul_mulVec]]`, then the helper body. Move a `seal Finset.sum in` from the helper onto the caller.
  Finish with `simpa only [χ, indicator_of_mem hZ] using hL` (χ is a `let`, so `rw` can't see through it but `simp only [χ]` can).
- Avoid restating a long intermediate bound: `refine (mul_le_mul' le_rfl (lemma (C := 1) (B := ..) (j := j+1) .. (fun t hN ↦ ?_)
  (by simp ..))).trans (by simp [..])`. The final by-block runs last, so only the `?_` goal is left.
- `have hZ := mem_of_indicator_ne_zero hN` (no type); `hZ (eStar a)` still applies. `exact (congrArg φ (by simp [..])).le` closes
  `φ X ≤ φ Y` without writing X and Y.
- `have hE : ∀ k i, F.floorBasis b k i ∈ Γ.ofSize 1 := by simp [..]` instead of binders + `revert k i`.
- `rw [mulVec_mulVec, mulVec_mulVec, F.gram_floorBasis b]` (forward, top-down) replaced a calc middle step that stated the Gram product.
- `exact ⟨by simpa .. using hV, by rwa [sub_right_comm], by simpa .. using hL⟩` instead of `refine ⟨?_,?_,?_⟩` + bullets.
- `fun h ↦ hk (by simpa [..] using congrArg oppositeIndex h.symm)` instead of `intro h; have ho : f (f k) = f x := by rw [← h]; ...`.
- An `rw [..]` term with `fun k hk ↦ by rw [..]` inside works: the by-block runs after the rewrite has unified `?f`.
- `obtain ⟨l, _, hl, hm⟩ := Γ.exists_blockKernel`: keep the class-typed hypothesis (`IsSFiniteKernel`) as `_`, not `-`. It is a local instance.

## Patterns that FAILED (QuadricVolumes)
- Inlining `let c : A := skewPart x - Q y` as `u⁻¹ * ((skewPart x - Q y) - β)` gave "failed to synthesize instance": the binop elaborator
  can't coerce the mixed skewAdjoint A / A / Aˣ leaves. Keep the typed `let c : A := ..`.
- I kept `(.. : n * ν ∈ partialUnitriangularGroup (a + 1))` on `mul_mem (unipotentBelow_le_partialUnitriangularGroup ..) ..`.
  The index of the lemma is otherwise ambiguous (I did not test dropping it).

## Lemmas of this development (New/Spanning/Frames/QuadricVolumes.lean, namespace New.Floors)
- `sectionPoint a c n := c • n⁻¹.val.val *ᵥ Pi.single (eStar a) 1`, `sectionMeasure T a c`, `measurable_sectionPoint` @[fun_prop],
  `exists_sectionPoint_heisenbergElem_eq c t : ∃ μ, sectionPoint a c (heisenbergElem (T := T) a t) = c • (e*_a - incl t.1 + μ • e_a)`.
- `weylElem_mulVec_eStar ha v`, `congrBelow_sectionPoint_orbitPoint hn hν`, `CongrBelow.orthonormalPart_conjTranspose_mulVec_eq h hl`.
- Gauge: `mem_vecsOfSize_of_floorBasis_mulVec`, `exists_blocks Γ`, `exists_isSolvedIn hρ`, `volume_pow_mul_le`, `setLIntegral_map_floorBasis_le`,
  `setLIntegral_orthonormalPart_le hρ hB (hφ)`, `lintegral_heisenbergMeasure_le u hI hΦ (hB := by ..) (hΨ)`,
  `Gauge.sectionPoint_mem_vecsOfSize_of_isNear hp hy hn hν h_near`, `Gauge.setLIntegral_sectionMeasure_le c hB`.
- Lib facts seen: `skewMeasure_le_of_sub_mem u⁻¹ (C := ..)`, `mem_vecsOfSize_of_congrBelow_heisenbergElem`, `heisenbergElem_inv`,
  `heisenbergElem_mulVec`, `head_entries_mem_ofSize`, `apply_eq_one_apply_of_mem_floorGroup`, `map_mulVec_volume _ D hD`,
  `lintegral_eq_mul_lintegral_map`, `card_subtype_succ_le_floorOf_eq`, `isSolvedIn_volume`, `IsDisintegration.isSolvedIn_quadricMeasure`,
  `IsSolvedIn.setLIntegral_le`, `gram_floorBasis`, `map_floorBasis_volume`, `splitGram_col`, `inclMatrix_val_mulVec`.

## Process notes (New/Spanning/Frames/QuadricPlancherel.lean: 20.7k -> 10.56k, passed on checks 2, 3 and 4)
- Check 1 was a full rewrite and had only 2 failing spots. Check 2 = fix those. Check 3 = batched `replace_all` renames of local
  hyps (`h_fourier`->`hF`, `h_law`->`hL`, `h_ne`->`hz`, ...; about 200 chars saved). Check 4 = dropping `Fintype` and `ProbabilityTheory`
  from `open` (both unused here).
- A non-fixed helper whose only use is `exact helper args φ hφ hint hsupp` (where the helper's type is a def like `FourierSqNormLe ..`
  that unfolds to ∀ φ) was inlined as `refine (?_ : FourierSqNormLe J ξ _ μ S S' _) φ hφ (..) fun w hw ↦ ..`. The `_`s (ρ, constant C)
  are solved from the goal. Then the helper body follows (instantiate its `j` as `j + 6`, e.g. `(j + 6 + 4)`). That saved about 300 chars.
- A `have h_solve {μ} (hμ) : ∃ ... := Γ.exists_isSolvedIn hμ`, written only so it could be used twice, became two direct obtains. The
  second needed `(b := b)` because `.inr rfl` does not fix the implicit b.
- `have h_subst : ∫⁻ Φ = ∫⁻ Φ(..) := by rw [L1, L2]; rw [h_subst]` became `rw [L1, L2]` on the main goal.
- A single-use `have hN v : N v ∈ H := by ..` went inline as a `(by ..)` argument of `hΦ (N v) (by ..) h_ne`.

## Patterns that FAILED (QuadricPlancherel)
- `let f := (S).indicator fun w ↦ f₀ (t⁻¹ *ᵥ w)` with t : T.G gave "Application type mismatch" at `t⁻¹` (no coercion to Matrix).
  Keep `let f : (𝔰.BesselIndex → A) → ℂ := ..`. (`let φ w := ψ (..*ᵥ w) * f w`, with no types, was fine.)
- `simp only [lemma, mul_zero, zero_mul]` -> `simp [lemma]` left goals unsolved (the full simp set rewrote first). Keep `simp only`.

## Patterns that PASSED (QuadricPlancherel)
- `have h_law := measurePreserving_mulVec_orbitPoint (F := F) b ht` (no type: the implicit is named `F`).
- `obtain ⟨n₀, hn₀, hne⟩ := exists_ne_zero_of_ae ae_mem_floorUnipotent h`, `obtain ⟨t, ht, r, hr, rfl⟩ := exists_floorGroup_mul_floorUnipotent ht₀`
  and `obtain .. := h_centre n₀ (hΦ n₀ hn₀ hne).1` all worked with no type ascription. So did `∃ f₀, Measurable f₀ ∧ ..`, where the
  type of f₀ is inferred.
- Without a `set s := .. with hs_eq`, `have hs := conj_mem_floorUnipotent (..) σ hσ`, `obtain ⟨-, u⟩ := Subgroup.mem_inf.1 hs`,
  `have h := hk.equivariance (pow_mem u ε) u (σ*x) (σ*y)` (untyped) and then `rw [h_twist _ hs, ..] at h` all worked.
- A non-fixed lemma's binders `{t} {x y : T.G}`: t's type was inferred from `P.heisenbergElem a t`.
- `show f (s^ε) = ε * f s by interval_cases ε <;> simp [..]` (with hε : ε ≤ 1 in scope).
- Term-mode `Γ.floorMassLe_of_chart (by simp) fun _ _ ↦ ⟨1, (lemma (j := 7) 1).trans (by simpa using h _), measurable_one, by simp⟩`.
- `refine (lintegral_le_of_ae_imp ae_floorMeasure_mem (g := 0) fun σ hσ ↦ ?_).trans (by simp)`, then
  `exact le_of_eq (ite_eq_right ..)`. Use `le_of_eq (..)`, not `(..).le`, so that the expected type reaches `ite_eq_right`.
- `rcases eq_or_ne X 0 with h | h; · simp [h]` for the case where ∫⁻ = 0. A calc whose first LHS is `_` after a `change`.
- grw closes `loss^(99n(j+6+4+2)) ≤ loss^(99n(j+12))`: Nat offsets like `j+6+4+2` and `j+12` unify.

## Lemmas of this development (New/Spanning/Frames/QuadricPlancherel.lean, namespace New.Floors.Gauge)
- `floorMassLe_of_chart hf_inv h_chart (hf)`, `floorMassLe_one_of_le b h_mass`, `floorMassLe_one b`,
  `correlation_support ht h_size hk y (hq := by simp) : ∀ᵐ σ, pc ≠ 0 → t *ᵥ orbitPoint b σ ∈ vecsOfSize (j+6)`,
  `correlation_plancherel ht h_size hk y hq ξ v₀ hρ` (Plancherel bound, loss^(99n(i+6))·loss^(99n(j+12))·(c/|ξ|)^card),
  `simpleRootSum_weylRatio_conj a hs hj`, `partialCorrelation_weylRatio_heisenbergElem hε hj hk t x y`,
  `parseval_heisenbergMeasure_le ξ u ε C hk x y h_twist hΦ h_centre`.
- Lib facts seen: `exists_factor_orbitPoint b (hΦ_meas) (h_inv : (R^(b+1) ⊓ floorGroup b).FixesLeft Φ)`, `hk.partialCorrelation_mul_left`,
  `hk.integrable_partialCorrelation_succ` (x y implicit), `hk.partialCorrelation_eq_integral_floorMeasure`, `hk.equivariance hs' hs g y`,
  `hk.isNear_of_partialCorrelation_ne_zero`, `FourierSqNormLe.map`, `IsSolvedIn.fourierSqNormLe (inner := ..)`, `lintegral_eq_of_dirac_mconv_eq`,
  `heisenbergMeasure_mconv_dirac hr : _ ∧ _`, `dirac_mconv_heisenbergMeasure_comm ht`, `mul_heisenbergElem`, `exists_eq_heisenbergElem_of_mem`,
  `simpleRootSum_conj_heisenbergElem hσ`, `conj_pow`, `floorUnipotent_superdiag_eq_zero`, `simpleRootSum_eq_zero_of_mem_besselH`.

## Process notes (New/Spanning/Frames/Densities.lean: 34.1k -> 14.9k, passed on check 2, improved on check 3)
- Check 1 was a full rewrite written in 3 chunks (Write part 1 ending in a `-- PART2` marker, then Edit the marker to add more).
  Only one spot failed. Write long files in chunks: one huge Write/thinking block hit the output-token limit.
- **Replace_all trap**: `"theorem "` -> `"lemma"` (no trailing space) glued `lemmaGauge...`. Put the space in BOTH strings.
- Deleted a non-fixed unused lemma (`IsBessel.besselOrbitalIntegral_besselU_mul`) and inlined the non-fixed
  `integral_weight_mul_floorForm_succ` into the fixed `integral_psi_..` (pass `(φ := fun c ↦ ψ (η * c)) (by fun_prop)
  (fun _ ↦ (P.norm_psi _).le)`). The `refine bigLemma ..` works against a goal of the form `let f := ..; Integrable f ∧ ..`.
- A `section ... end` followed by a repeated `variable {j p q W x}` was redundant: drop both.

## Patterns that PASSED (Densities)
- **simp rewrites over-applied terms**: `simp [← partialCorrelationProduct_eq Γ hW]` (LHS `F.formIntegrand j p q W x 1`, a partial app)
  rewrote `F.formIntegrand 0 p q W x 1 1` under a binder. A typed `have h_point` and the rw on the partial app were not needed.
- I merged a `have h_form : floorForm .. = .. := by simp only [floorForm, ← hw, ← hr, ← lemma]` into the final
  `simp only [.., floorForm, ← hw, ← hr, ← lemma, hd, hs, ..]; ring`.
- `rw [pivotL1Norm, pivotL1Norm, ← lintegral_lintegral_mul]` leaves the AEMeasurable side goals at the end. Close them with
  `all_goals exact Measurable.aemeasurable (by fun_prop [partialCorrelation])`. A plain `fun_prop` FAILED on AEMeasurable after unfolding.
- `refine lintegral_mono fun g ↦ ?_` directly on `F.formIntegrandL1Norm .. ≤ F.formMajorant ..` (defs that unfold to ∫⁻): no rw needed.
- `rw [← setLIntegral_eq_of_support_subset (s := S) fun σ hσ ↦ hW.isNear_of_ne_zero fun e ↦ hσ (by simp [e])]` (the by-block runs
  after the rewrite), then `refine (lintegral_mono fun σ ↦ ?_).trans ((setLIntegral_const _ c).trans_le ?_)`. Give `c` explicitly.
- `rw [← integral_finsetSum]` with the integrability as a 2nd goal `exact fun i _ ↦ (Complex.conjCLE.integrable_comp_iff.2 ..).mul_prod ..`.
- I replaced a `have h_left/h_right/h_sum..` chain with one big `rw [show a = b by group, show .. by simp [..], hW.map_unipotent_mul _ (proof),
  show .. from .., inner_smul_left, ..]`.
- `refine ⟨hfm.aestronglyMeasurable, lt_of_le_of_lt ?_ h_fin.lt_top⟩` for `Integrable` (the bound becomes the goal). This avoids
  stating `h_form_le`.
- `have := h.integral_eq; rw [..] at this`, then calc `_ = _ := by simp only [this, ..., χ]` (add the let `χ` so the goal's lambda matches).
- A calc in term position (`_ = .. := lintegral_congr_of_ae_imp hζ fun n hn ↦ by simp [..]`) inside a `refine .. fun σ hσ ↦ ?_`. Typed
  helper haves (`h_subst`, `h_invariant`, `h_fiber`) became inline `by simp [..]` / `congrArg f (by simp [..])`.
- Untyped: `have hσ' := floorGroup_anti l.le_succ hσ`, `have h1 := Γ.isPairingKernel_frameCorrelation_one hW b`, `obtain ⟨C, hC⟩ := hW.bounded`.
  `(b : ℕ).le_succ` -> `b.1.le_succ`. `ite_eq_left a.isLt` was passed directly as the `h_conv` arg (`floorMeasure a = (..).map .. ∗ₘ ..`).
- `by_cases hy : W y = 0 <;> simp [hy, h y]` with `h : ∀ y, W y ≠ 0 → W (γ⁻¹ * y) = 0` from `by_contra!`.
- I kept `have h1 h2 : IsPairingKernel ..` and `hχ : Measurable χ` in context, because later `fun_prop` calls may rely on them (not tested).

## Lemmas of this development (New/Spanning/Frames/Densities.lean, namespace New.Floors)
- `frameCorrelation W d x y := ⟪W x, W (d*y)⟫` (@[simp] abbrev), `IsBessel` (map_unipotent_mul), `IsCut` (exists_mul_mem_box),
  `IsCut.isNear_of_ne_zero hk h : F.IsNear j x`, `frameGram_diag_mul (h : x ∈ R^(b+1) ⊓ G^b) y : _ ∧ _`,
  `Gauge.hasMatrixSize_of_ne_zero Γ hW hp hx_top hy hy'`, `Gauge.isCompact_hasMatrixSize`, `Gauge.isPairingKernel_frameCorrelation Γ hW j p q`,
  `..._one Γ hk j`, `partialCorrelationProduct_eq Γ hW : pcp j W x (weylRatio j p q) (weylElem j p) = formIntegrand j p q W x 1`,
  `integrable_and_integral_succ_eq_mul_floorForm`, `floorForm`, `formIntegrand`, `formMajorant`, `headDensity`.
- Lib facts seen: `Size.hasMatrixSize_of_isHead hb .refl h_near ⟨hu, hbox⟩ hp hu_below`, `unipotentBelow_eq_besselU .refl`,
  `mem_partialUnitriangularGroup_of_mem_besselU`, `IsNear.of_floorGroup_mul`, `quotientMeasureFrom_isNear_le hV l g`, `Γ.floorMassLe_one`,
  `Γ.volume_ofSize_le`, `lintegral_floorMeasure_mul_right (f := ..) le_rfl hinv ⟨..⟩`, `descConv_succ a`, `weylElem_succ`, `frameGram_floorWeyl`,
  `HasCompactSupport.integrable` (continuity by autoParam), `measurableEmbedding_prod_mk_right`, `prod_dirac`.

## Process notes (New/Spanning/Frames/StandardLevel.lean: 47.7k -> 24.95k; checks 2 and 3 passed, check 4 = 1 failed edit reverted)
- **A fixed `def:` (e.g. `gauge`) is verbatim, so its body pins helper NAMES.** Every lemma that the body calls must keep its
  name and its usage-compatible signature (`two_le_two_div_modulus`, `inv_modulus_pow_le`, `idealZeta_mul_inv_modulus_pow_le`,
  `exists_kernel_..._le`, `closePairs_eq`, `exists_isCommonBound`). I kept the body byte-for-byte (odd indentation and `--`
  comments too) and dropped only its docstring. That passed. The fixed instance body also pins `boxSet_eq`.
- **Parse trap (check 1 was lost to it):** after `calc _ ≤ X := by`, the tactic lines must be indented MORE than the column of
  the first `_`. Otherwise "unexpected identifier; expected ':='" and "Unknown identifier `rw`". A parse error skips the rest
  of that declaration only. Every other declaration still elaborated, so check 1 was in effect a full test of the rest.
- **Replace_all trap again:** `"theorem "` -> `"lemma"` glued names (`lemmaiZ`). Fixed it with one replace per name. Put the space in both strings.
- I merged 4 single-use helper lemmas (about 1.5k of statements) into the one fixed theorem that used them. The 4-way-∃ helper
  result became struct fields directly (`topFloorMeasure := μ.map Φ`, `..._mem_and_map_eq := ⟨ae-proof, θm⟩`). I added
  `set_option maxHeartbeats 400000 in` as a guard (not tested without). Typed `have`s were still needed for facts proved by
  rw, because the field goals mention `{B with ..}.proj`, not reduced. Term proofs (`(ae_map_iff ..).2 ..`) worked in fields.
- A helper `lemma IntegralPlace.sD` (declared with the namespace prefix) resolves `isAdelic`/`intUnits`/`data_normalised`
  the same way the original `IntegralPlace.*` lemmas did. It is callable unqualified from `IntegralPlace.*` and `namespace IntegralPlace.X`.
- If a lemma's STATEMENT fails, Lean reports only that (downstream uses are silent). One check is enough to decide per declaration
  which edits to keep. Revert exactly the failed one; the others are independent if their declaration showed no error.

## Patterns that PASSED (StandardLevel)
- Inlining a helper used once whose proof is about a free `e`: `show f (φ p) ∈ S; have he : φ p ∈ V := ..; have hl := ..;
  revert he hl; generalize φ p = e; intro he hl`, then the old body verbatim.
- `convert sub_mem (add_mem (sD hJ a b) (sD hJ c d)) (mul_mem hg (sD hJ ..)) using 1`, then `simp only [..]; grind [u.mul_inv]`.
  This replaced a 3-line typed `h_gap` equation and two `let`s.
- Iff helper used once in `ext ⟨v, β⟩; simpa only [mem_preimage, Set.mem_ofPred, mul_one, mem_prod, mem_univ_pi] using helper`:
  I inlined it as `simp only [same list]` followed by the helper's body. The goal came out syntactically equal (rw [iff] worked).
- Helper `∃ V ∈ intGL, ∀ t ∈ .., Y *ᵥ t ∈ W` inlined. It became `obtain ⟨V, hV, hO⟩ := ..; let Y := ..; have hC t (ht : t ∈ intVectors integers _) : Y *ᵥ t ∈ W := ⟨..⟩`.
- Untyped and passed: `have h_adj u t : star u ⬝ᵥ Y *ᵥ t = ..`, `have φl (t : A) w a : φ ((t, w), a) z = t`, `let Φ p : T.G := ..`,
  `let J := hyperbolicGram (FloorPairs b m) (1 : Matrix ι ι A)`, `let K := unitaryLevel integers 1 T.splitGram`,
  `obtain ⟨t, r, hr, hrt, ht⟩ := exists_content h`, `obtain ⟨blk', blk, h_inj⟩ := Γ.exists_blocks`,
  `obtain ⟨V, hV, hq⟩ := (isUnimodular_latticeMiddleGram 𝔰 hN).2`, `obtain ⟨c, hc, hn⟩ := P.isAdelic.exists_norm_neg_one`,
  `obtain ⟨z, hz, z', hz', rfl⟩ := hc` (hc : c ∈ F.productDifferences), `have hU := (isUnimodular_latticeMiddleGram 𝔰 hN).splitGram`.
- The term `.smul h (.sub (iV hJ (fun i ↦ mul_mem (he _) (hu i)) hv) (iV hJ (fun i ↦ add_mem (hv i) (mul_mem hs (hu i))) hu))` with no typed
  `have hru : e z • u ∈ intVectors ..`: unification against the goal fills the implicit vectors.
- A calc step `_ ≤ _ := lemma hα (by nlinarith)` whose RHS comes only from the goal passed. By-blocks run after the calc is unified with the goal.
- `refine ⟨?_, by rw [..]; simp [..]⟩` instead of `constructor`. `rw [h, show A = B by simp [..], h']` instead of a 3-step calc.
- `exact le_trans (by simpa [h2] using h1) ((h.mB σ θ).trans_eq (by simp [..]))` replaced a 3-step calc.
- `IsLatticeData`-field projections as terms: `h.volume_le_and_..._eq.2.2.2.1` instead of `by obtain ..; exact`.

## Patterns that FAILED (StandardLevel)
- `∃ q, ProbabilityTheory.IsSFiniteKernel q ∧ IsDisintegration volume 1 q ∧ ∀ β u, q β (..) ≤ ..` (dropping `q : Kernel α β`):
  "don't know how to synthesize implicit argument α / mα". Keep the binder types on ∃ over kernels and measures.
- `form_flatChart (by simp [..]) ht` inside `rw [..]` (I caught this before checking): the by-block runs before rw unifies, so
  J is still a metavariable. Keep the typed `have hJ : Jᴴ = J`.

## Lemmas of this development (New/Spanning/Frames/StandardLevel.lean, namespace New.Floors)
- `vectorOfLastEntry π t x`, `form_vectorOfLastEntry hN : let J ..; h(e,e) = x*x - (ππ̄)⁻¹ t t̄ ∧ (J *ᵥ e) z = t`, `continuous_vectorOfLastEntry` @[fun_prop].
- `PlaceData.congruenceSubgroup F = unitaryLevel O F.levelUnit T.splitGram`, `IntegralPlace.congruentPairs 𝔰 g` (set of (ω₁,ω₂)).
- `IntegralPlace.IsLatticeData F` fields: `integral_data` (4-way ∧: unimodular, basis int, level int, star level),
  `volume_le_and_boxSet_closePairs_positions_eq` (5-way ∧), `exists_isotropic`. `IsLargeLatticeData F` (class, extends):
  `zeta_le_and_le_card` (3-way), `psi_add_star`, `unimodular`. `IntegralPlace.exists_isLatticeData hN hg hm`.
- In `IntegralPlace.IsLargeLatticeData` ([h : P.IsLargeLatticeData F]): `closePairs_eq`, `boxSet_eq`, `two_le_two_div_modulus hα`,
  `inv_modulus_pow_le α j`, `idealZeta_mul_inv_modulus_pow_le hα hk`, `exists_kernel_isDisintegration_coordinateBox_le`,
  `exists_isCommonBound hα hS hx hz v`, `gauge (α := 1)` (@[simp] def, a `Gauge F`), `ascConv_mconv_unitaryLevel_coset hg`,
  `groupMeasure_boxSet_le`, `le_partialGroupMeasure_boxSet i l hl`, instance `isHaarMeasure_groupMeasure`.
- Lib facts seen: `IsUnimodular.{isIntMatrix, mem_unitaryLevel hg h, splitGram}`, `isUnimodular_latticeMiddleGram 𝔰 hN`, `data_normalised`
  (element, skewUnit, skewUnit⁻¹ ∈ integers, ..), `P.element_add_star`, `topEichler hD hL e`, `orbitPoint_topEichler`, `topEichler_mem_floorGroup`,
  `measurable_topEichler`, `coe_topEichler`, `topEichlerMatrix`, `form_flatChart hJ ht`, `gram_floorBasis`, `isOpen_isCompact_volume_intVectors`,
  `single_mem_intVectors`, `exists_content`, `modulus_le_volume`, `lintegral_contentIndex_pow_le`, `exists_mul_clear_cols`,
  `apply_inr_of_mem_besselU`, `Gauge.mem_vecsOfSize_and_mem_ofSize_of_heisenbergElem`, `skewMeasure_setOf_mul_mem`,
  `ascConv_mconv_unfolding`, `div_mem_unitaryLevel_of_besselU_mul`, `measure_le_of_div_mem`, `unitaryLevel_open_compact` (open ∧ compact).

## Process notes (New/Spanning/Frames/BesselVector.lean: 34.0k -> 13.7k; checks 2 and 3 passed, check 4 had 2 micro-edits reverted)
- **BIG WIN: hygiene-free local notation** for long terms repeated in proofs and non-fixed statements (fixed statements were left
  textually unchanged). Placed after the `variable`s, inside the namespace:
  `set_option hygiene false` then `local notation "𝒲" => Z.besselVector`, `"𝔐" => F.unipotentMass`, `"ν" => ascConv heisenbergMeasure (𝔰.ϱ + 2)`,
  `"𝔪" => Z.isOpen.measurableSet`, `"𝔫" => groupMeasure_ne_top Z.le_unitaryLevel_one` (a proof term also works as a simp arg). Section
  variables resolve at the use site. It was safe to never set hygiene back to true. Saved about 1.5k.
  Trap: notation tokens are letter-like, so `ν.real` and `𝔐.toReal` lex as identifiers. Write `(ν).real` and `(𝔐).toReal`.
- **`open scoped Classical in` + def with no docstring gave "missing target def:X"**. Fix: a global `open scoped Classical` on its own
  line before the def (then `classical` tactics are redundant). Alternatively keep a docstring between them (not tested).
- **A comment inside a fixed instance body CAN be deleted** (passed). Docstrings on fixed defs can go too.
- Deleted unused non-fixed lemmas (`leadingMinor_mem_of_..`, `card_cosets_mul_groupMeasure`) and inlined single-use helpers.
- Bash: only `tr ... | wc -m` and `rcx check` worked (ls/cat/grep denied).

## Patterns that PASSED (BesselVector)
- **By-blocks inside `rw [..]` terms are elaborated AFTER the rewrite unifies** (rw runs inside Term.withSynthesize). So
  `rw [e, lemma (one_mem _) (by simp)]` works even when the by-goal mentions implicit args fixed only by the match.
- `rw [lemma_with_hyp, ..]` leaves the hyp as a goal after the main one. This also works with `?_`: `rw [integral_congr_ae (g := fun u ↦ ..) ?_, ..]`,
  then `· main` and finally `filter_upwards [..] with u hu` for the ae side goal. That avoids restating the integrand.
- `rw [.., integral_integral_swap]` then `exact hI.comp_measurable measurable_mul` at the end (`uncurry ?f` unification).
- Iff by chaining instead of a calc: `fun _ ↦ Iff.symm <| Quotient.eq_mk_iff_out.trans <| rightRel_apply.trans mem_subgroupOf`.
- Structure with an extends-chain as a term: `⟨⟨⟨meas, C, bdd⟩, law⟩, supp⟩` (IsCut ⊇ IsBessel ⊇ IsBoundedMeasurable), and
  `fun hx ↦ let ⟨u, hu, _, _, hux, _⟩ := lemma ..; ⟨u, hu, ..⟩` for the field with an implicit binder.
- Named args to pin implicit args when the arg is a lambda or by-block: `exists_besselU_..._ne_zero (g := F.levelUnit) (y := x * c.out.val⁻¹)
  fun h ↦ hc (by simp [IntermediateGroup.besselVector, h])`, and `extendedBesselChar_eq (y := y * x * y⁻¹) (g := ..) (one_mem _) (by simpa ..)`
  inside `setIntegral_congr_fun hs fun y hy ↦ ..`.
- A dite-def's zero branch without a helper: `show f g y = 0 from dite_eq_right hy`. Nonzero case: `by_contra fun h ↦ hy (dite_eq_right h)`.
- `rw [mul_comm, ← lintegral_mul_const' _ _ hM, lintegral_congr (eS Z), gC]; exact (mconv_apply_eq_lintegral hs).symm`.
- `rw [← mul_inv_cancel_left v u, simpleRootSum_mul ..]` to split σ(u) = σ(v) + σ(v⁻¹u).
- Short alias lemma for a 44-char name used 6× (`lemma bS (h : u ∈ T.besselU) : u ∈ T.besselS := mem_partialUnitriangularGroup_of_mem_besselU h`).

## Patterns that FAILED (BesselVector)
- **Lean 4 type ascription `(h : T)` does NOT change the type rw sees.** `rw [← (h_row .. : (A * B) i i = ..)]` failed. Use `← show T from h`.
- `measurable_mul_const y hs` has type `MeasurableSet ((· * y) ⁻¹' s)`, so `rw [← integral_indicator_const _ that]` did not match a
  `{u | u * y ∈ Z}` set. Use `show MeasurableSet {u : T.G | u * y ∈ Z.val} from ..`.
- `mul_le_mul_left'` is an unknown identifier in this Mathlib. `mul_le_mul' le_rfl h` worked.
- `simp only [extendedBesselChar, ..]` on a classical dite needed `classical` (or a global `open scoped Classical`).
- simp did NOT see through the abbrev `unipotentMass` (a ∏) for `prod_eq_zero_iff`: keep `unipotentMass` in the simp list.
- `by simp [mul_eq_top, measure_ne_top]` for `𝔐 * dirac 1 S ≠ ∞` failed. Keep `ENNReal.mul_ne_top h.2 (measure_ne_top _ _)`.

## Lemmas of this development (New/Spanning/Frames/BesselVector.lean, namespace New.Floors)
- `IntegralPlace.extendedBesselChar g z` (classical dite: ψ(g⁻¹ σ(u)) if ∃ u ∈ besselU, u⁻¹z ∈ K(g), else 0), `extendedBesselChar_eq hu huy`,
  `exists_besselU_of_extendedBesselChar_ne_zero`, `extendedBesselChar_besselS_mul hx hu hux`, `extendedBesselChar_mul_of_mem_unitaryLevel hk`,
  `continuous_extendedBesselChar` @[fun_prop], `unitaryLevel_le_unitaryLevel_one`, `inv_modulus_eq_sqrt_genIndex_sq`, `exists_unit_leadingCoord_iff_mem_integers`.
- `PlaceData.IntermediateGroup F` (abbrev: subgroups in Icc K(g) K(1)), `.le_unitaryLevel_one` (name pinned by the instance body), `.Cosets`
  (Fintype instance), `.massRatio`, `.besselVector y : EuclideanSpace ℂ Z.Cosets`, `.isOpen`, `.exists_forall_mul_inv_mem_congruenceSubgroup_iff_eq`,
  `PlaceData.unipotentMass` (abbrev ∏ floorModulus) with `unipotentMass_ne_zero_and_ne_top` @[simp], `PlaceData.massIntegral`,
  `PlaceData.exists_mem_congruenceSubgroup_of_inner_ne_zero Z h_inner`.
- In `IntegralPlace.IsLargeLatticeData`: `box_eq`, `groupMeasure_ne_top hS`, `massRatio_ne_zero_and_ne_top`, `setLIntegral_congruenceSubgroup_integral_sq`,
  `isCut_besselVector Z : F.IsCut Z.besselVector`, `pairingNormSq_mul_le_massRatio`, `enorm_integral_extendedBesselChar_eq_enorm_mul`.
- Lib facts seen: `F.partialGroupMeasure_zero_eq : groupMeasure = ascConv heisenbergMeasure (ϱ+2) ∗ₘ quotientMeasureFrom 0` (needed a typed
  wrapper), `h.ascConv_mconv_unitaryLevel_coset (c := ..) (θ := ..) h.integral_data.2.2`, `ae_ascConv_mem_unipotentBelow`, `unipotentBelow_le_besselU`,
  `conj_mem_unitaryLevel hc hx`, `besselS_le_normalizer_besselU hx v`, `inv_mul_simpleRootSum_mem`, `self_dual`, `P.norm_psi`, `P.ψ.map_add_eq_mul`,
  `isValuationPair.exists_isPrimitiveMatrix_mul hX wt` (untyped obtain ⟨b, hb, hXb, L, hL, hLXb⟩ worked), `isLocallyConstant_of_eventually_mul`.

## Process notes (New/Spanning/Frames/FiberMeasures.lean: 25.2k -> 10.0k; check 1 had 3 errors, check 2 passed, checks 3+4 = micro-edits)
- Writing the whole file in 2 chunks (Write + Edit on a `-- PART2` marker) avoided the output-token limit.
- **Errors inside a nested `have .. := by` do NOT abort the outer proof.** Later tactics still run and report their own errors
  (check 4 showed an "unknown `this`" after a failed `have`). So one check really does test everything.
- **`open FloorGroups` is needed for `floorOf`.** `SemilocalField` and `Filter`, `NNReal` could all be dropped from `open`.
  `map_map` is ambiguous with these opens: write `Measure.map_map`.
- Precedence trap: `M * eB *ᵥ v` parses as `M * (eB *ᵥ v)` ("failed to synthesize HMul"). Write `(M * eB) *ᵥ v`, or use a `let M := ..`.
- I inlined 2 single-use helpers with long generic statements (`measurePreserving_inclMatrix_flatChart`, `..._vectorOfLastEntry_flatChart`)
  into the fixed theorem's `have hp : MeasurePreserving K .. := by ..`, and merged `normFiberMeasure_eq_map` into `_eq_map_flatChart`.

## Patterns that PASSED (FiberMeasures)
- `exact Classical.epsilon_spec (p := P.IsDisintegration volume (1 : Matrix κ κ A)) ⟨_, proof⟩` for a def `:= Classical.epsilon fun l ↦ ..`
  (no `unfold`, no typed `∃` have). The shorter `(p := (P.IsDisintegration volume 1 ·))` FAILED (application type mismatch).
- `obtain ⟨B, hB⟩ := P.exists_hyperbolic_basis h_rank` with no `∃ B : Matrix .., ..` ascription.
- `rw [(h1).unique (h2), quadricMeasure, Measure.map_map (by fun_prop) (by fun_prop)]; rfl` (the measurability haves are not needed).
- `rw [nF h hB, ae_map_iff (by fun_prop) (isClosed_eq (by fun_prop) continuous_const).measurableSet]`, then
  `filter_upwards [quasiMeasurePreserving_fst.ae (quasiMeasurePreserving_fst.ae P.ae_isUnit)] with p hp` (nested, untyped).
- A calc `_ = X := by rw [..]; _ = _ := lemma` became `rw [← lemma_with_mvar_b hp, ..rest]`. rw accepts the implicit mvar `b` and kabstract fills it.
- `refine ⟨fun i hi ↦ ?_, (form_vectorOfLastEntry hN).1.trans ?_⟩`: `.1` works on a statement of the form `let J := ..; A ∧ B`.
- Set membership `x ∈ lastVectorQuadric T` (a setOf with ∧) takes an anonymous constructor directly.
- `LeftInverse (fun e i ↦ (U.val *ᵥ e) (𝔰.indexX₀ i)) g := fun x ↦ by ext; simp [g_def]`, then `h.isClosedEmbedding (by fun_prop) (by fun_prop)`.
- `((pP φ).sub (by simpa using pP (-φ))).congr fun b ↦ (lemma ..).symm` (the by-block's type is fixed by congr). Also
  `h.continuous_and_lt_top (by fun_prop) (h_supp.comp_left (g := ..) (by simp))` inline, with no typed `HasCompactSupport` have.
- `have hI : Integrable (fun p ↦ f (K p)) _ := hp.integrable_comp_of_integrable ..` (a `_` for the measure in a have type).
- `let K (p : A × _ × skewAdjoint A) := ..` (a hole in the binder type). fun_prop saw through the let `K` in `.congr (by fun_prop)`.
- An integral chain that works whichever direction `Complex.real_smul` is stated in:
  `rw [integral_const_mul, ← hp.map_eq, integral_map hp.aemeasurable hf.aestronglyMeasurable, integral_prod _ hI, integral_smul_measure, Complex.real_smul]`.
- `exact (((Measurable.measurePreserving (by fun_prop) _).comp ((..).comp (..))).comp (mA ζ u)).congr (by fun_prop) (.of_forall fun ⟨t, ⟨s, w⟩, a⟩ ↦ cE t s w a)`:
  the three functions are found by unifying the target `map g1 (map g2 (quadricMeasure S b))` (quadricMeasure is delta-unfolded).
- `rw [show F.floorQuadricMeasure 𝔰.top = F.floorQuadricMeasure 𝔰.top b by simp only [b, show J z z = -N by simp [..]], (hFloor).unique ((hMap).map (gram_inclMatrix _ _) (by simpa ..)), ← hm]`.
- `change (Mᴴ * L * M).submatrix e.symm e.symm = _` with let `M`/`e`, then `rw [gram_mul, gM hN]`: rw sees through the lets.
- `ext (a | (k | ⟨⟩) | a) <;> simp [union of the 4 per-case lists, mul_assoc, mul_left_comm]` passed. So did dropping `classical` from a measurePreserving_sumElim proof.

## Patterns that FAILED (FiberMeasures)
- **A fully untyped composition of MeasurePreserving terms** (`((id.prod (sumElim.comp (id.prod (funUnique.symm.comp hs)))).comp (prodAssoc.comp swap)).prod (.id ζ)).comp ..`)
  hit a deterministic whnf timeout. Keep typed haves for intermediate maps whose index types are only fixed by the final goal (`hj`, `hv`).
- `have (a) : i ≠ inr (inl a) := by ..` parses badly ("unknown identifier a"). Write `have (a : T) : ..`.

## Lemmas of this development (New/Spanning/Frames/FiberMeasures.lean, namespace New.Floors)
- `Place.IsDisintegration.continuous_integral h hf h_supp`, `Place.normFiberMeasure κ` (epsilon of IsDisintegration volume 1),
  `lastEntrySphereIndex π t := P.skewUnitMul (N⁻¹ t t̄ - π π̄) _` (@[fun_prop] continuity), `lastVectorQuadric T`, `middleBasisMatrix 𝔰 π`,
  `isClosedEmbedding_vectorOfLastEntry`, `IntegralPlace.isDisintegration_normFiberMeasure h_rank`,
  `IntegralPlace.ae_vectorOfLastEntry_mem_lastVectorQuadric hN h_rank t`, `HyperbolicBasis.integral_floorQuadricMeasure_top F hN h_rank hf h_supp : Integrable .. ∧ ∫ = ∫`.
- Lib facts seen: `P.exists_hyperbolic_basis h_rank`, `P.isDisintegration_of_hyperbolic_basis h_rank hB`, `IsDisintegration.unique` (pointwise, b implicit),
  `.map h_form h_left`, `.isFiniteMeasureOnCompacts b`, `.continuous_and_lt_top`, `isDisintegration_map_quadricMeasure hE h_card F.modulus_det hS hS_sq`,
  `F.isDisintegration_floorVolume l (h : μ = floorVolume l)`, `map_inclMatrix_eq_floorVolume f`, `gram_inclMatrix f J`, `gram_mul`, `form_flatChart hJ hp`,
  `form_vectorOfLastEntry hN` (let-statement, `.1` = the norm), `P.modulus_star_and_neg _ : (star ∧ neg)`, `modulus_inv`, `P.map_mul_volume`, `P.ae_isUnit`, `skewUnitMul_coe`.

## Process notes (New/Spanning/Frames/OneFrame.lean: 37.2k -> 18.5k; check 1 had 2 failing spots, checks 2, 3 and 4 all passed)
- **Output-token limit hit while I was thinking/reading.** Write the file in about 5 chunks (Write part 1 ending in `-- PART2`, then
  Edit each marker). Keep the reasoning between chunks short.
- Bash: only `tr -d ' \n\t' < f | wc -m` and `rcx check` worked (grep and ls were denied). Read context.lean with Read (it was 114 lines).
- A batch of `replace_all` renames of local hyps (`h_closeMass`->`hc0` and 25 more, using a digit suffix to avoid clashes) passed in one
  go. I skipped `h_mass`/`h_point` because fixed statements use them. Trap: `"h_le "`->`"hL0"` ate the space (`have hL0:` still parsed).
- **Shared implicit binders as section `variable`s**: I added `{k : T.G → T.G → ℂ} {d : T.G}` to the variable line and removed them from 5
  NON-fixed lemmas (about 120 chars saved, passed). Fixed lemmas kept their own `{k} {d}` binders, which shadow the variables and are not added twice.
- Passed: removed `seal Finset.sum in` (it was a guard), `classical` before an indicator `let`, `open ProbabilityTheory/ComplexConjugate/
  Function/RCLike` (unused here), and `PlaceData.pairingNormSq` -> `pairingNormSq`.
- I inlined a single-use non-fixed lemma (`headDensity_sq_mul_eq_modulus`) into the caller's `have hd0 : X * D * J ≤ C := by refine
  le_of_eq_of_le (?_ : _ = RHS) (lemma ..)`, then `simp only [D, J]` (to unfold the lets so rw can see them) and the old body.
- A single-use helper with a ∃-conclusion (`exists_centre_of_isNear`) was inlined into the caller's `have h_centre : ∀ n₀ ∈ S, ..` via
  `obtain ⟨a, rfl⟩ : ∃ a : Fin 𝔰.ϱ, a.val = l := ⟨⟨l, hlϱ⟩, rfl⟩`. That replaces `l` by `↑a` everywhere, so the helper body (written
  for `a : Fin`) works verbatim. I used it instead of `let a := ⟨l, h⟩`, which would leave `↑a` and `l` mismatched for grind/simp.
- A lemma whose proof was `ofLe hK hj fun hjl hl ↦ Γ.otherLemma hK hjl hl` absorbed otherLemma: `:= wL hK hj fun {l} hjl hl ↦ by <body>`
  (the body is indented 4 spaces). That saved otherLemma's whole statement.

## Patterns that PASSED (OneFrame)
- `exact (lintegral_mono fun n ↦ inf_le_left).trans ((lintegral_const_mul _ hm).trans_le (by simp [hz]))` for `∫⁻ (∞*m) ⊓ s ≤ _`
  (lintegral_mono unfolds the def `cutSquare` to unify with `_ ⊓ _`).
- `refine (lintegral_mono fun τ ↦ ?_).trans (?_ : ∫⁻ τ, F.wSS (l+1) (τ*g) ∂θ ≤ _)`, then `simpa only [mul_assoc, add_assoc, add_comm 1 i]
  using ih (l := l + 1) (by lia) (τ * g)` for the induction step over `descConv` (after `rw [descConv, lintegral_mconv_symm (by fun_prop)]`).
- Rewrite the RHS first so that only ONE side has the pattern, then rw: `rw [← lintegral_floorMeasure_congr rfl hS0, lintegral_lintegral_swap
  (by fun_prop), ← lintegral_const_mul _ (by fun_prop), lintegral_mconv_symm (by fun_prop)]; exact lintegral_mono fun y ↦ ..` replaced a 4-step calc.
- Final calc: `calc _ ≤ <reshaped product> := by grw [h1, h2, h3]; exact le_of_eq (by ring)` merged a `≤` step and a `= by ring` step.
- Untyped and passed: `have h := hK.equivariance (one_mem _) hn g y`, `have := Γ.measurable_cutSquare hK` (a ∀ l, used by fun_prop),
  `have k1 := Γ.isPairingKernel_frameCorrelation_one hW_cut 0`, `obtain ⟨σ, hσ, h⟩ := exists_ne_zero_of_ae ae_floorMeasure_mem h`,
  `let D := (∏ ..) ^ 2`, `let u x := (..) ^ (2⁻¹ : ℝ)`, `have hκ := conj_mem_unipotentBelow ht (mul_mem ..)`, then `⟨_, hκ, by simpa [mul_assoc] using hy⟩`.
- `rintro n₀ ⟨hn₀, ⟨ν₀, hν₀, hy₀⟩, ξ, hξ, h_box⟩` destructured a `let S := {n ∈ U | n*y ∈ closeBelow a g ∧ IsNear (a+1) g}` membership
  (closeBelow and IsNear unfold to ∃).
- A non-fixed lemma's pivot proof `sq_lintegral_le (by fun_prop) (by fun_prop) fun σ ↦ by by_cases hσ : σ ∈ floorGroup l <;> simp [f, hσ]`
  in a calc step whose RHS states the functions (with `(1 : T.G → ENNReal) (σ * g)`).

## Patterns that FAILED (OneFrame)
- `.mono fun x hx ↦ by simpa only [mul_assoc] using ..` inside `integral_eq_zero_of_ae (..)`: the goal is `.. = 0 x` (Pi zero, not reduced), so
  "Type mismatch after simplification". Keep a typed `have i (x : T.G) (hx : ..) : k .. = 0` and pass `.mono i`.
- `lintegral_floorMeasure_mul_right le_top (fun s ⟨hs, _⟩ σ ↦ by simp ..) ⟨hs, ⟨⟩⟩`: the function is not inferred, so fun_prop can't prove
  `Measurable ?m` and simp makes no progress. Keep the typed `have h5 : (R ⊓ ⊤).FixesLeft fun σ ↦ ..`.

## Lemmas of this development (New/Spanning/Frames/OneFrame.lean, namespace New.Floors)
- PlaceData: `exists_ne_zero_of_pivotL1Norm_ne_zero h`, `lintegral_partialCorrelation_sq_le hl`, `IsPairingKernel.measurable_weightedSquareSum` @[fun_prop],
  `.fixesLeft_weightedSquare_and_eq_zero`, `.fixesLeft_weightedSquareSum_and_eq_zero hk x`, `.pivotL1Norm_sq_le_of_floorMassLe_one hk h_mass`,
  `.weightedSquareIntegral_eq_add_succ hk hl`, `.weightedSquareIntegral_le_weightedSquareIntegral_zero hk hl`,
  `.lintegral_weightedSquare_le_weightedSquareSum hK hi g`.
- Gauge: `closeMass l g y` (∫⁻ indicator over ascConv heisenbergMeasure l), `cutSquare k l g y := (∞ * closeMass) ⊓ ‖pc‖ₑ²`,
  `climbConst l` (floorConst l if l < ϱ else 1), `measurable_cutSquare hK l` @[fun_prop], `lintegral_invDepthWeight_descConv_le hx hi g`,
  `headDensity_mul_lintegral_le_mul_pairingNormSq Γ Γ' hW_cut hj hq hS h_point` (the main one-frame bound).
- Lib facts seen: `hK.equivariance hs' hs g y`, `hk.partialCorrelation_mul_left`, `hK.conj_eq_self`, `hK.enorm_partialCorrelation_le`,
  `Γ.parseval_heisenbergMeasure_le a (ξ :=) (u :=) (ε :=) (C :=) hk g y h_twist hΦ h_centre`, `Γ.exists_lift_of_mem_closeBelow a h_box h_start h_move h_close`,
  `Γ.lintegral_depthWeight_le hl g y h_near`, `Γ.floorMassLe_depth_pow a hx g`, `lintegral_eq_of_dirac_mconv_eq h`, `ascConv_heisenbergMeasure_dirac_comm _ hσ`,
  `ascConv_heisenbergMeasure_invariant hν`, `heisenbergMeasure_eq_dirac_one`, `F.measureH_mem_and_invariant_and_le_one` (3-way), `Γ.modulus_le 2 _ h`,
  `lintegral_weylRatio_mul (Φ :=) hj hΦ`, `sq_lintegral_le hg hh h_sq`, `conj_mem_floorUnipotent h s hs`, `conj_mem_unipotentBelow`.

## Process notes (New/Spanning/Frames/FiniteDepth.lean: 25.7k -> 11.1k; check 1 lost to the sandbox, checks 2-3 failed, check 4 passed)
- **A check can fail for infrastructure reasons** ("Too many open files in system" while opening a Mathlib .ir.sig file). It still costs a
  check. I waited 60 s and reran. Budget for losing one check.
- **Parse traps cost me 2 checks. Read every multi-line `by`/`using` before checking:**
  (a) `exact foo <| calc X = Y := by` followed by a newline and the tactic at col 8: the tactic was parsed as a new calc step
  ("unexpected token '_'; expected ':='" / "Unknown identifier `simp`"). Keep `have h : X < X :=` with `calc` on its own line
  (steps at col 6, first-step proof on the same line), or put the first step's `by tac` on one line.
  (b) `Γ.modulus_le _ _ (by simpa [..] using` followed by a newline and args at col 6: the args must be indented past `simpa`'s column. Fix:
  `Γ.modulus_le _ _ <| by` then a newline and `simpa .. using f a b` on ONE line.
- Deleted an unused non-fixed lemma (`exists_ideal_depth_eq`). That made `stableProducts_subset` and
  `exists_stableProducts_eq_unit_mul_integers` single-use, so I inlined both into the fixed `exists_unit_mem_stableProducts`. I also
  inlined `prod_mem_of_formMajorant_ne_zero`, `two_div_modulus_pow_le..` and `exists_star_eq_common_multiple` into their single callers.
  One helper used twice (`exists_unit_multiple_of_prod_mem`) stayed, as `eU`.

## Patterns that PASSED (FiniteDepth)
- Untyped chains: `obtain ⟨y, -, hy⟩ := exists_ne_zero_of_ae ae_partialGroupMeasure_mem hx` (hx : formMajorant ≠ 0, a def that unfolds
  to ∫⁻), then `obtain ⟨σ, hσ, h1⟩ := exists_ne_zero_of_pivotL1Norm_ne_zero (left_ne_zero_of_mul hy)`. h1 is `frameCorrelation W 1 a b ≠ 0`,
  which goes directly into `exists_mem_congruenceSubgroup_of_inner_ne_zero Z h1` (the abbrev unfolds; the extra `1 *` was absorbed by a
  later `simp [mul_assoc]`) or into `(by simpa using h1)` for an explicit inner-product goal.
- `obtain ⟨u, hu, -, -, ⟨hI, -⟩, -⟩ := ..` destructures a nested `∈ unitaryLevel ..` (a subgroup membership that unfolds to ∧) in place.
- `have hg := h.integral_data.2.2.1`. `rw [h.volume_le_and_boxSet_closePairs_positions_eq.2.2.2.2]; exact Set.mem_mul.2 ⟨_, ⟨..⟩, _, hl, by simp [mul_assoc]⟩`.
- `exists_unit_leadingCoord_iff_mem_integers (X := X) ⟨B, by simp [..]⟩ wt i (by simp only [..]; grind)`: the HasLeftInv proof goes
  in as an anonymous constructor. `(X := X)` is needed because nothing else fixes X.
- `let X := fromBlocks (M x⁻¹) 0 (..) (..)` with no type, when `M` has a typed `let M (g : T.G) : Matrix _ _ A := g`.
- `constructor <;> refine ((isCut_besselVector Z).isNear_of_ne_zero fun e ↦ hz ?_).of_floorGroup_mul hρ le_rfl <;> simp [e]` proved
  `IsNear j z ∧ IsNear j z'` from `⟪W (ρ*z), W (ρ*z')⟫ ≠ 0`.
- `choose d hd hm hv using fun i : Fin 𝔰.ϱ ↦ lemma Z i x h_pair`. `let C := ∏ i : Fin 𝔰.ϱ with j ≤ i.val, ..` (no `: Aˣ`).
- `refine ⟨_, by simpa using hd 0 (by lia), hd, fun i h ↦ ?_, hw⟩`: `_` is fixed by the next component. Then
  `have := mul_mem a b; rwa [← Units.val_mul, prod_range_succ r i, div_mul_eq_div_div_swap, div_mul_cancel] at this`
  (pass the explicit `r i` so the rewrite misses the other ∏ terms in the goal).
- Unqualified `range` (with both Set and Finset open) worked inside `∏ a ∈ range l` binders. Give `{j : ℕ}` explicitly, though.
- `fun b hb ↦ by ..` as a `⊆` proof. `(by simpa [hΓ] using hb : α.val ^ k * b ∈ integers)` is an inline typed arg.

## Patterns that FAILED (FiniteDepth)
- `rw [← e, ← partialUnitriangularGroup_mulVec_eStar hξ hlt ho]`: the lemma's RHS is only DEFEQ to the stableProducts element, so ←
  found no match. Mirror the original: build `have h : (u.val.val *ᵥ w) (eStar a) ∈ integers := by simpa ..`, then `rwa [lemma] at h`.

## Lemmas of this development (New/Spanning/Frames/FiniteDepth.lean, namespace New.Floors.IntegralPlace.IsLargeLatticeData)
- `inv_two_pow_le_groupMeasure hB`, `exists_unit_mem_stableProducts Z a y h_inner : ∃ c, c ∈ O ∧ c ∈ stableProducts a x y ∧ vol ≤ |c|`,
  `exists_mem_boxSet_hasMatrixSize_of_inner_ne_zero Z h_inner (Γ implicit)`, `exists_gauge_of_formMajorant_ne_zero Z hj K p q h_ne`,
  `mem_positions_of_formMajorant_ne_zero Z hx`, `exists_volume_stableProducts_le Z hj hΓ hp hq hg hσ hσb h_den h_pair hp_near hq_near`.
- Lib facts seen: `Gauge.hasMatrixSize_sub_one_of_stableProducts Γ hj hp hq hg (fun _ ↦ h_sub) hbox hp_near hq_near hd`,
  `head_products_mem_ofSize (Gauge.hasMatrixSize_boxSet) hj hrz hξ l hl`, `weylElem_mul_left_comm hτ`, `ae_partialGroupMeasure_mem`,
  `isAdelic.toIsStarStable.star_mem`, `star_levelUnit`, `modulus_star`, `genIndex_pos`, `one_le_genIndex`, `volume_setOf_mul_mem`, `modulus_inv`,
  `exists_ideal_cardQuot_eq c hc`, `partialUnitriangularGroup_mulVec_eStar hξ (a.val.lt_succ_self) h_orth`, `SemilocalField.volume_O`, `le_partialGroupMeasure_boxSet ϱ 0 (zero_add _)`.

## Process notes (New/Spanning/Frames/Gains.lean: 49.0k -> 21.8k; check 1 had 1 error, check 2 had 1 bad notation, checks 3 and 4 passed)
- **Look for helper pairs that cancel.** `lintegral_section_le` turned pc into ∫ψ·pc via `partialCorrelation_mul_eq_integral_sectionPoint`,
  and its only caller turned it back with the same lemma. Calling the inner lemma (`hH`) directly with Φ = indicator let me delete both
  (about 4k chars). Before compressing, trace what each single-use helper's caller does with the result.
- **A big batch of hygiene-free notations worked** (about 2.7k saved). Write `set_option hygiene false` once, then put the
  `local notation "𝔡" => F.depthWeight` lines BEFORE any notation that uses them (`"𝔇" => descConv 𝔪` worked). Safe tokens: 𝔪 𝔡 𝔦 𝔮 𝔣 𝔠 𝔩 𝔨 𝔎 𝔑 𝔥 𝔴 𝔳 𝔇 𝔊
  (they can even mention locals such as `heisenbergMeasure i` or `weylElem (i + 1) p`). **`𝔟` => F.floorModulus FAILED** with "Function expected" at every use
  (probably a clash with an existing `𝔟`). Avoid 𝔟. Workflow: `replace_all` the text, then add the notation lines, then restore the fixed `def` body and
  the fixed statements (I left fixed statements textually unchanged). A notation failure only breaks the declarations that use it, so one check finds it.
- **Batch local renames with unique 2-char names** (`z0..z9, y0.., x0.., w0.., v0.., u0..`) via `replace_all`: about 630 chars, passed in one go. Traps:
  `h_ne` is a substring of `h_near` (rename the longer one first) and of the LEMMA names `depth_ne_top`/`depth_ne_zero`, so I skipped `h_ne`.
  Never rename fixed binders (`h_deep`, `h_vol`, `hk`, `hj`, `hp`, `hx`, `hφ`, `hξ`, `hV`, `hi`, `hK`).
- Dropping `Function` from `open` passed. I kept `RCLike` (`inv_eq_conj`), `ComplexConjugate` (`conj`) and `Fintype` (`card`).

## Patterns that PASSED (Gains)
- I inlined a lemma with 8 hypotheses (`sq_lintegral_mul_comp_weylElem_inv_le_of_section`) into its single caller. Its hypotheses became `have hφ₁ : <binder type> :=
  ker.fixesLeft_weightedSquare_and_eq_zero` (defeq), `hφ₂.1/.2`, and direct terms. Its sub-helper `h_second` disappeared: in the final step,
  `grw [h_first]` THEN `rw [lintegral_partialGroupMeasure_weylElem_inv_mul p hu hinv, partialGroupMeasure_zero_eq, ascConv_heisenbergMeasure_succ,
  mconv_assoc, lintegral_mconv_symm hu]`, then `grw [lintegral_mono h_heis, lintegral_const_mul _ (by fun_prop), Γ.lintegral_mul_invDepthWeight_le .., h_energy]`,
  then `exact le_of_eq (by simp only [weightedSquareProduct, weightedSquareIntegral, k₁, k₂, prod_range_succ]; ring)`. Do the grw of the rewrite that
  needs the old form (here `∂partialGroupMeasure`) before the rw that changes it.
- Inside a lemma's body, `simp [u, ..]` on a `let u := S.indicator fun g ↦ <explicit expr>` behaved like the original `simp [hu, ..]` (hu : u = ..).
  Write the explicit expression in the let body, not a helper let `r`, so that `h_value` (stated with r) still matches after simp unfolds.
- `rw [e, ← h_cancel]` (h_cancel : a * (B / a) = B) then `grw [h_section g]; exact le_of_eq (by simp only [r]; ring)` replaced a 4-step calc that stated C.
- `refine (Γ.hH .. (C := 1) fun n hn h_ne ↦ ?_).trans_eq (one_mul _)`, then `have h := Set.mem_of_indicator_ne_zero h_ne; rw [Set.indicator_of_mem h, one_mul];
  exact ⟨h, by simp [φ₂, k₂, mul_assoc]⟩`.
- `grw [Γ.pD ker hx fun ρ hρ h ↦ h_deep (ρ * y) ⟨by simpa .. using h, h_near hρ h1, by simpa .. using ..⟩, ..]`: the lambda body fixes the implicit g/l/ε.
  An untyped `have h_supp' := Γ.correlation_support ..` and then `hτ hfτ` (defeq to the let `f'`) were fine.
- `Measurable.indicator (by fun_prop) (measurableSet_le measurable_const (by fun_prop))` as a term proof for a fixed `measurable_*` lemma.
- With h1 : 1 ≤ 𝔣 (typed have), `grw [.., ← h1]; exact le_of_eq (by ring)` drops a constant from the RHS.

## Patterns that FAILED (Gains)
- `rw [← lintegral_indicator ((measurable_mul_const g).const_mul w measurableSet_isNear)]`: the set comes out in preimage form, so the pattern is not found
  (as noted for BesselVector). Wrap it in `(show MeasurableSet {n : T.G | ..} from ..)`.
- (Caught before checking) `rw [...]` on `∫⁻ σ in S, ..` where `S` is a let and the lemma's LHS is `f ⁻¹' s`: keep the term-mode calc step (defeq).
  Generally, rw/kabstract only looks at subterms with the SAME HEAD as the pattern, then uses isDefEq. A let-fvar argument is fine, a let-fvar head is not.
- (Caught) `mul_eq_zero_of_left _ _` with an `_` that only the rw target could fix, and `(by simp [e])` inside `fun e ↦` on a hypothesis with mvars.

## Lemmas of this development (New/Spanning/Frames/Gains.lean, namespace New.Floors)
- Fixed: `PlaceData.deepModulus F x D k a` (indicator {D ≤ depth a y x} of ‖pc (a+1) k y (y x)‖ₑ), `IsPairingKernel.measurable_deepModulus` @[fun_prop],
  `formMajorant_zero_eq : formMajorant 0 1 1 W x = pivotL1Norm 0 (frameCorrelation W 1) 1 x ^ 2`,
  `Gauge.formMajorant_sq_le{,_of_floorMassLe,_of_hasDeepVector}`, `Gauge.formMajorant_zero_sq_le_of_hasDeepVector`, `Gauge.formIntegrandL1Norm_sq_le_of_{char,heads}`.
- Facts seen: the integrand of `formMajorant j p q W x` is `pivotL1Norm j (fC W 1) y (y*x) * pivotL1Norm j (fC W (weylRatio j p q)) (w⁻¹*y) (w⁻¹*y*x)`.
  `weightedSquareIntegral j k x` is defeq to `∫⁻ g, weightedSquareSum k x j g ∂descConv F.floorMeasure 0 j` (simp unfolds it). `weightedSquareProduct` unfolds by
  `simp only [weightedSquareProduct, weightedSquareIntegral]`. `Γ.floorsConst` is defeq to `Γ.loss ^ (10^6 n^3)` (`one_le_pow₀ Γ.one_le_loss : 1 ≤ 𝔣`).
  Lib: `lintegral_partialGroupMeasure_weylElem_inv_mul p hf hinv`, `Γ.lintegral_mul_invDepthWeight_le hj hp hx hji hB hBm`, `weylElem_star`, `hp.star_head`,
  `Γ.parseval_heisenbergMeasure_le i ξ' s ε C hk g y h_twist h_supp h_centre`, `Γ.correlation_support ht h_size hk y`, `Γ.correlation_plancherel ..`,
  `exists_hasMatrixSize_of_isNear hj hp hnear hnear'`, `depth_mul_left (h : τ ∈ partialUnitriangularGroup _)`, `hk.exists_mul_mem_box hy`.

## Process notes (New/Spanning/Frames/Shells.lean: 12.5k -> 4.58k; check 1 had 1 error, checks 2 and 3 passed, check 4 WASTED)
- **Check 4 was wasted by a failed Edit**: I issued the Edit and `rcx check` in the same turn. The Edit failed ("String to replace not
  found") and the check ran on the unchanged file. NEVER put `rcx check` in the same turn as an Edit. Wait until the Edit has succeeded.
  An earlier Edit of mine had changed the whitespace (`positionsOfSize),lintegral..` with no space), so re-Read a region before editing it twice.
- I inlined all 4 non-fixed helpers (`subset_positions`, `inv_height_mul_height`, `setLIntegral_formMajorant_le`, `setLIntegral_le_inv_height`
  with height := 2^i) into the fixed `lintegral_le_of_shells`. That was most of the saving. Bash heredoc/cat was denied: append to library.md with Edit.
- **rcases trap**: `obtain ⟨-, -, h, -⟩ := (hS i).exists_cover` (∃ 𝒢, A ∧ B 𝒢 ∧ C) gave "Unknown identifier h". A `-` on a witness that later
  components depend on clears them too. Use `_` for the witness: `⟨_, -, h, -⟩`, and `⟨_, -, h⟩` for `Set.mem_iUnion₂.1 ..`.

## Patterns that PASSED (Shells)
- **No need to restate per-term bounds of a tsum**: after `grw [lintegral_iUnion_le, ← ENNReal.tsum_mul_left]` use
  `refine (ENNReal.tsum_le_tsum fun i ↦ (?_ : _ ≤ (2 ^ i)⁻¹ * X)).trans ?_`. The LHS `_` is filled from the goal (and comes out beta-reduced).
  Goal 1 = the per-term bound, goal 2 = `∑' i, (2^i)⁻¹ * X ≤ ..`. (Untested: the same trick in `setLIntegral_le` instead of `have hp (Γ' : 𝒢) : .. ≤ B`.)
- `grw [← setLIntegral_eq_of_support_subset h_cover, lintegral_iUnion_le, ..]` (an Eq rewrite inside grw). Also `grw [min_eq_right h', hf, lemma ..]`.
- Exponent bookkeeping with no h_scale haves: `grw [.., ← pow_le_pow_right₀ Γ.one_le_loss (show a + b + 2 ≤ 2 * 10 ^ 6 * 𝔰.n ^ 3 by lia), ..]`
  replaces the RHS power, then `exact le_of_eq (by simp only [B]; ring)`. ring merges `L * L^(a+1) = L^(a+2)` and `(2^i)^(1+b) = 2^i*(2^i)^b`.
- `pow_add g` / `pow_add Γ.loss` (base given explicitly) so that grw hits the intended power. `grw [← h1]` with `h1 : g ≤ min 1 e` replaces `min 1 e` on the RHS.
- `rw [← ENNReal.mul_le_iff_le_inv (by simp) (by simp)]` turns `a ≤ (2^i)⁻¹ * b` into `2^i * a ≤ b` (the lemma exists; the by-blocks run after unification).
- `have hc : ((2 : ℝ≥0∞) ^ i)⁻¹ * 2 ^ i = 1 := ENNReal.inv_mul_cancel (by simp) (by simp)`. `obtain ⟨τ, hτ⟩ : ∃ τ : ℝ≥0∞, τ ^ k = x := ⟨_, rpow_inv_natCast_pow (by positivity) _⟩`.
- `show ∑' _ : 𝒢, B = #𝒢 * B by simp` inside a grw list (B a let). The typed term `(fun x hx ↦ by simpa [hx] using h2 hx : S ⊆ ⋃ Γ' : 𝒢, S ∩ Γ'.1.positionsOfSize)`
  as the argument of `lintegral_mono_set`. Term-mode `let ⟨_, _, h, _⟩ := ..; let ⟨_, _, h⟩ := Set.mem_iUnion₂.1 (h hx); h.1` (`x ∈ Γ'.positionsOfSize` unfolds to `x ∈ positions ∧ ..`).
- An `∃ g ≤ min 1 e, pay g ∧ ∀ x ∈ S i, gain g` obtained by cases (close: g = min 1 e; remote: g = min (min 1 e) τ), followed by one shared final grw chain.
- `lia` proved `1 + 10^5 n^2 ≤ 112500 n^2`, `29e7 n^4 + 2e6 n^3 ≤ 3e8 n^4` and `3e8 n^4 + 1 ≤ 4e8 n^4` (it expands n = ϱ+1).
- Dropping `open Place` was fine (`P.kernelBound` is dot notation). Dropping `: ℕ` in `∑' i, ((2 : ℝ≥0∞) ^ i)⁻¹` was fine. I kept `noncomputable section` (the fixed def needs it).

## Lemmas of this development (New/Spanning/Frames/Shells.lean, namespace New.Floors)
- `PlaceData.shellNormalization F W := (∏ l ∈ range ϱ, floorModulus l) * P.kernelBound ^ (card FreeIndex * ϱ) * pairingNormSq W`.
- `Gauge.IsShell Γ j p q W S height` fields: `one_le_height`, `height_ne_top`, `exists_cover : ∃ 𝒢 : Finset (Gauge F), #𝒢 ≤ 2 h^(9n) ∧
  S ⊆ ⋃ Γ' ∈ 𝒢, Γ'.positionsOfSize ∧ ∀ Γ' ∈ 𝒢, Γ'.loss ≤ Γ.loss * h^2`, `hasDeepVector x hx σ (σ<1) (L^(1200n²) ≤ σ^(400n²) h) : HasDeepVector j p q W x (σ^2)⁻¹`.
- `Gauge.IsShell.setLIntegral_le hS hW hj hq h_gain : hd * ∫⁻ in S ≤ e * L^(2e6 n³) * h^(1e5 n²) * shellNormalization W`,
  `Gauge.lintegral_le_of_shells hS h_cover hW hj hp hq h_mass hV hf h_gain hr : hd * ∫⁻ f ≤ V * min 1 e ^ r * L^(4e8 n⁴) * shellNormalization W`.
- Lib facts seen: `Γ.headDensity_mul_lintegral_le_mul_pairingNormSq Γ' hW hj hq (hS : S' ⊆ Γ'.positionsOfSize) (h_point : ∀ x ∈ S', f x^2 ≤ e^2 * wSP x)`
  (after `grw [.., h3 Γ' Γ'.2]` its RHS is ring-equal to `e * L^(1500000n³+25000n²+1) * h^(50000n²) * shellNormalization W` after
  `simp only [shellNormalization]`), `Γ.two_le_loss`, `Γ.one_le_loss`, `lt_of_pow_lt_pow_left' k`, `ENNReal.pow_le_pow_left_iff two_ne_zero`, `ENNReal.inv_lt_one`,
  `pow_le_pow_right_of_le_one' ha h`, `ENNReal.tsum_geometric`, `ENNReal.inv_pow`.

## Process notes (New/Spanning/Frames/FiniteShells.lean: 33.9k; NOTHING PASSED, original restored)
- OUTCOME: checks 1-3 were lost to infra (a timeout kill, then "Too many open files in system" twice). Check 4 compiled the whole 14.7k
  rewrite with exactly ONE error, in `lintegral_formMajorant_ne_top`. I fixed it, but could not recheck, so I restored orig.lean (diff-verified).
  The fixed rewrite is saved as `candidate_FiniteShells.lean` in the chunk dir (probably passes; only that one proof was changed back
  to the original text). Lesson: send the FIRST check as early as possible; infra failures eat checks.
- **`diff a b && echo SAME` works in Bash** (cp and cat were denied). Use it to verify a restore that was done with Write/Edit.
- **FAILED: simp on `(h.gauge α hα hα').loss ≠ ⊤`.** `gauge` is a @[simp] def, so simp unfolds the structure and
  `Gauge.loss_ne_top` no longer matches. Keep `set Γ : Gauge F := h.gauge α ..` (simp does not unfold a let) and state the bound
  with `Γ.loss`, or pass `(Γ := Γ)` so the term's type mentions Γ instead of `h.gauge ..`.
- Everything else in the rewrite compiled on the first try (check 4). See the patterns below, all VERIFIED.
- **Output-token limit hit 3 times in a row while I was only THINKING** (before any Write). Write chunk 1 right after reading,
  with short reasoning per chunk (4 chunks: Write ending in `-- PART2`, then Edit each marker).
- **`rcx check` can take more than 10 min.** A foreground `rcx check | tail` timed out and was killed (that cost a check). Always
  run it with `run_in_background: true, timeout: 7200000` and no `| tail`, then wait for the notification. Check 2 was lost to
  "Too many open files in system" (infra). Budget for losing 2 checks.
- `by_contra fun h ↦ ..` as a TERM is a parse risk (`by_contra` is a tactic token). Use `Classical.byContradiction fun h ↦ ..`.
- I inlined 8 single-use non-fixed helpers (hasDeepVector_of_mem_idealShell, exists_gauge_idealShell_subset, exists_unit_common_divisor,
  exists_unit_formIntegrandL1Norm_sq_le, modulus_le_inv_denomIndex, min_sqrt_genIndex_pow_le, modulus_le_inv_of_le_cardQuot, and the
  3-lemma chain hasDeepVector_of_notMem -> setLIntegral_compl_..._pow -> setLIntegral_compl_..._le into massIntegral_le_main_add_error).
  Kept: `dI` (denominator ideal, used twice), `gE` (generator of a shell ideal, used twice), `cL` (clog bound), `sL` (= lintegral_shells_le, used 3x).
- Dropped `omit h in` on fixed defs (the `[h]` variable was removed entirely; fixed lemmas bind their own `[h : IsLargeLatticeData F]`).
- Notations used (hygiene false): `𝒲` => Z.besselVector, `𝔩` => Γ.loss, `𝔛` => F.levelUnit⁻¹.val • (x.val.val - 1) (applied as `𝔛 i k`;
  write `(𝔛).uncurry`), `𝔢`/`𝔦` => ENNReal.ofReal √(genIndex η.val / ξ.val), `𝔡` => (denomIndex integers ξ.val : ℝ≥0∞)⁻¹. Notation instead of
  `set e := ..` lets grw see through (grw [h_index] on genIndex inside e failed to apply through a `set` variable in my reasoning).

## Patterns that PASSED (FiniteShells, check 4: they compiled)
- Untyped `obtain ⟨α, hα, hα', hp, hq, hg, hc, hL⟩ := exists_gauge_of_formMajorant_ne_zero ..` (let-statement) then `set Γ := h.gauge α hα hα'`.
- A whole helper with a ∃-conclusion inlined as a typed `obtain ⟨..⟩ : ∃ η w : Aˣ, .. := by obtain rfl | ⟨i, hi, rfl, hξ⟩ := hω; · ..; · ..`.
- `grw [PlaceData.enorm_floorForm_le ω, sL Z (t+12) hj (by lia) rfl hp hq hg h_major h_gain, h_pow]`, then `calc _ = .. := by ring; _ ≤ _ := by grw [..]`.
  A helper application with by-blocks inside a grw list was fine.
- `rw [show F.headDensity 0 1 1 = 1 by simp [headDensity], one_mul, show Γ.loss = 2 by simp [Γ], lintegral_indicator h_meas.compl] at h_shell`
  (Γ := h.gauge 1 ..); I passed `(Nat.zero_le _)` instead of `bot_le` so that j is literally 0.
- `grw [h_shell, min_le_right, mul_right_comm _ Z.massRatio, X, mul_assoc (Q⁻¹ ^ t), h_cancel]; exact le_of_eq (by ring)`.
- `grw [card_image_le, card_filter_le, h_card, div_eq_mul_inv, ← ENNReal.inv_pow, inv_inv, pow_le_pow_right₀ h1 hm.le]` on a cast card goal.
- `Classical.byContradiction fun h ↦ ..` as a term. `exact Set.ext fun ε ↦ by simp only [mem_setOf_eq]; rw [← ht ε, Option.forall, Prod.forall]; simp only [..]`.
- `hx.2` on `x ∈ F.idealShell J` (a sep-set def). `(hxJ.2.trans hJ_eq).subset ⟨hε, h⟩` with `(c := c)` named on the outer lemma.
- `exists_volume_stableProducts_le .. hσ_lt (c := c) (by grw [..]) (fun ε hε h ↦ ..) hy h2 h3` (a named arg in the middle of positional args).
- `let η : Aˣ := .mkOfMulEqOne (ξ + c * β) (ξ⁻¹.val * a) (by rw [show .. by linear_combination .., hd_inv])`, then
  `obtain ⟨c, hc, hη⟩ : ∃ c ∈ P.integers, (η : A) = ξ + c * β := ⟨_, proof, rfl⟩` to turn the let body into an atomic c.
- `by rwa [Units.val_mul, hη_inv, show .. = b by linear_combination ..]` for a goal `↑(η⁻¹ * β) ∈ integers` (val_mul is needed first).
- Lemmas of this file: `PlaceData.idealShell F J`, `PlaceData.dyadicShell F t` (fixed defs), `isShell_dyadicShell Z hj hΓ hp hq hg t`,
  `enorm_floorForm_le`, `lintegral_formMajorant_ne_top Z r hj hr`, `massIntegral_le_main_add_error Z hQ_two hQ ht`, `modulus_le_half c hc hc_inv`,
  `modulus_le_volume_nonunits`. Lib facts: `exists_content (i := none) isUnit_one`, `exists_ideal_cardQuot_eq c hc`, `isValuationPair ξ β`,
  `self_dual`, `Γ.modulus_le k c h`, `Γ.formIntegrandL1Norm_sq_le_of_{char,heads}`, `inv_modulus_eq_sqrt_genIndex_sq`, `ENNReal.finset_card_const_le_le_of_tsum_le`.

## Process notes (New/Spanning/Frames/FixedLines.lean: 40.6k -> 17.6k on check 2 (passed), ~16.4k on check 3)
- Check 1 was a full rewrite in 5 chunks (Write + Edit on `-- PARTn` markers). Only ONE error came back. Check 2 = that fix alone (passed).
  Check 3 = notations + renames. `cp` was denied, so I could not back up the passing version: undo by Edit.
- Layout that worked: `open scoped Classical` globally (drop every `classical`), one base `variable {E} {𝔰} [Field E] [CMType E]`, then
  hygiene-free notations, then the fixed defs/lemmas. Non-fixed helpers sit in `section ... end` blocks whose `variable` line has the
  instances (`[WeilData E] {S} [S.IsAdmissible] {T T₀} [T.StarStable] [P : ..] {F : 𝔉 T}`). The fixed final theorem comes AFTER the last `end`,
  so section instance variables are not auto-added to its statement. Extra included instance args on helpers were harmless.
- **Notations with an argument work**: `local notation "𝔏" X:max => S.latticeMiddle (LocProd X)`, `"𝔉" X:max => PlaceData (..) (𝔏 X) (..)`
  (used in `variable {F : 𝔉 T}` and `{F' : ∀ i, 𝔉 (placeFiber T blk i)}`), `"𝒬" Y:max => (Subgroup.pi .univ Y).comap (S.toFibers T blk)`.
  A `fun` argument needs parens: `𝒬 (fun i ↦ ..)`. `"𝒦" => unitaryLevel P.integers 1 (𝔏 T).splitGram` worked in the fixed final proof too.
- **Replace_all trap AGAIN (3rd file)**: `"placeFiber T blk "` -> `"𝔥"` glued `𝔥i` (one identifier). ALWAYS keep the trailing space in new_string.
  Then restore the fixed def bodies (they contain the same text) by Edit, and put the notation lines in AFTER the replace_all.
- Lexer trap: `𝔠.comap` is one identifier. Write `(𝔠).comap p` / `(𝔪).map f`.

## Patterns (FixedLines)
- FAILED (heartbeat timeout in isDefEq): `⟨fun hp _ _ ↦ hp _, ..⟩` for `(∀ j : T, v (x j) ≤ 1) ↔ ∀ i (w : fiber i), v (x ⟨w, _⟩) ≤ 1`.
  The `_ : T` unifies through valuation instances on different component types. Give it explicitly: `hp ⟨w, mem_of_mem_filter _ w.2⟩`.
  The same `hp _` was fine for the `x j = y j` version.
- PASSED: inlined single-use helpers into `have`s: `range_toPlaces..` (with `(S.mem_latticeStabilizer_iff.1 k.2 : S.IsIntegralOff T k ∧ _).2` to pin
  the implicit T), `reduction_eq_one` (as the proof of `h_cong : F.congruenceSubgroup.comap p ≤ H := fun k hk ↦ by ..`, passing hk directly),
  `mem_of_inv_ideleM..` (`Classical.byContradiction fun h0 ↦ ?_` inside a refine), `exists_exponent_le_k` (`obtain ⟨t, ..⟩ : ∃ t, .. := ⟨k - .., by omega⟩`
  with `have := S.pow_chain` untyped: omega splits the ∧), `exists_option_eq_some_iff` + `Classical.skolem` -> `have : ∀ w, ∃ o, .. := fun w ↦ by ..; choose blk hblk using this`.
- PASSED: `choose P' F' h' using fun i ↦ S.exists_isFillingData (placeFiber T blk i)` and `choose Z h1 h2 using fun i ↦ (h' i).oP Sg i d hT fun w hw j ↦
  by obtain rfl := hw; simp [hblk]` (untyped; P' becomes a local instance). `refine ⟨⟨Q, ?_⟩, fun k hk i _ ↦ hZ i k hk, ?_⟩` then
  `· show _ ∈ Set.Icc F.congruenceSubgroup 𝒦` before `rw [hK, h_cong]` (IntermediateGroup = subtype of Icc).
- PASSED: a 3-step calc with a gcongr step whose hypothesis is a rewritten relIndex: `calc _ ≤ (Z.val.relIndex 𝒦 : ℝ≥0∞) * 𝔪 Z := by gcongr; rw [hI]; grw [..];
  exact_mod_cast ..` then `_ = _ := by rw [← relIndex_mul_measure_inf .., inf_of_le_left Z.prop.2]`. One big `grw [lemma .. (fun c hc hc' ↦ ..) ht, pow_add B⁻¹ (t+1),
  show B⁻¹ ^ n ≤ 2⁻¹ ^ n by gcongr, h.inv_two_pow_le_groupMeasure ⟨..⟩, show X ≤ B ^ t by grw [..]]` replaced 3 typed haves (h_upper/h_K/h_gain).
- PASSED: `obtain ⟨h2, hv⟩ := S.volume_integers_diff_intUnits_le hT` THEN `set B := ENNReal.ofReal (S.b ^ 9) with hB` (set rewrites the hyps; no typed obtain).
- PASSED: `Fintype.prod_eq_single w fun i hi ↦ by simp [c, hi]` inside rw (no bullets). `extendedBesselChar_eq hu (by simpa using ..)` inside rw.
- PASSED: `Matrix.ext fun a b ↦ (eE blk).2 fun i ↦ congr_fun₂ (h i) a b` as the unitary-proof argument of `U.of IsHermitianUnit.isUnit M (..)`.
- Check 3 (notations 𝔥/𝔳/𝔴/𝔨/𝔠 + 35 renames to z0..z9/y0..y9/x0..x9/w0..w3) had ONE error: `let x : Matrix _ _ (𝔸f E) := (k : S.GFin).val`
  gave "Type mismatch" (keep `Matrix 𝔰.BesselIndex 𝔰.BesselIndex (𝔸f E)` there; the coercion needs the full type). `let M : Matrix _ _ (LocProd T) := of fun a b (w : T) ↦ ..` was fine.
  Check 4 = that revert alone: PASSED. Final 16.4k non-ws chars.

## Lemmas of this development (New/Spanning/Frames/FixedLines.lean, namespace New.Filling)
- Fixed: `chosenPlacesAndConj S` (open scoped Classical def), `mem_chosenPlacesAndConj`, `volume_integers_diff_intUnits_le hT : 2 ≤ ofReal (b^9) ∧ vol(O \ O×) ≤ (ofReal (b^9))⁻¹`,
  `placeFiber T blk i` (abbrev filter), `evalFiber T blk i : LocProd T →+* LocProd (placeFiber ..)`, `toFibers S T blk : U J →* ∀ i, U J_i` (MonoidHom.pi of U.map),
  `IsFillingData.exists_intermediateGroup_places h Sg d hT`.
- Lib facts seen: `S.thousand_le_b`, `S.one_le_b`, `S.pow_chain`, `S.le_levelPrime i : b^10 ≤ ↑p_i`, `S.chosenPlaces_q i s hs`, `q_star`, `S.card_chosenPlaces`,
  `S.numInfPlaces_le_div`, `volume_setOf_mul_mem`, `modulus_eq_inv_genIndex`, `genIndex_eq_inv_prod_norm`, `norm_locField_eq_q_zpow`, `v_uniformizer_inv_mul_le_one_iff`,
  `mem_O_locProd`, `S.M_dvd_iff`, `reduceAt_eq_zero`, `ideleM_val`, `mem_integralOff`, `h.levelUnit_eq`, `h.psi_eq`, `mem_unitaryLevel_def`, `intGL.map_eq_one`,
  `index_comap_of_surjective`, `IsAdmissible.reduction_surjective`, `index_stabilizer_GL_vector`, `card_resField_eq_levelPrime`, `relIndex_mul_measure_inf`,
  `unitaryLevel_open_compact`, `S.exists_isFillingData`, `exists_isIntegralOff_toPlaces_eq`, `S.mem_latticeStabilizer_iff`, `mem_fixer`, `S.star_notMem_chosenPlaces`,
  `S.map_splitGram_latticeMiddle`, `map_conjTranspose_mul_mul`, `U.continuous_map`, `exists_eq_smul_haar`, `extendedBesselChar_eq`, `exists_besselU_of_extendedBesselChar_ne_zero`.

## Process notes (New/Spanning/Frames/RealPlaceGauge.lean: 59.2k -> 32.6k (check 2) -> 29.9k (check 3) -> 29.2k (check 4), all OK after check 1)
- Check 4 PASSED: 7 more notations (`𝔄` => dualColumnGaussian, `𝔓` => complexPlace.heisenbergMeasure, `𝔅` => 𝔰.besselHaar, `𝔛` => 𝔰.G₁,
  `𝔍` => 𝔰.J₁, `𝔗` => toLp 2, `𝔘` => (𝔰.middleGram (1 : ℂ)).besselU). Even a 5-char `𝔰.G₁` is worth a notation when it occurs ~40 times.
- Check 1 = one big rewrite (docstrings out, single-use helpers inlined, short names). It had 8 errors, all fixed in check 2:
  `let η := ascConv ..` gives "typeclass instance problem is stuck", so write `let η : Measure 𝔰.G₁ := ..`. After `set η := ..`, simp will not
  use a lemma stated with the unfolded term; pass `show ∫⁻ x, f x ∂η = 1 from lD le_rfl` instead. Do not inline typed `have`s whose type
  drives elaboration (`h_mem : g ∈ partialUnitriangularGroup (a+1)`, `h_unfold : MeasurePreserving ..`, `h_law : IdentDistrib ..`). A lemma
  taking `∀ i : subtype` needs `fun i ↦ h i`, not `h`. linarith could not chain a cast; use `((le_trans (mod_cast hc) h : (x:ℝ) ≤ ρ).trans hρ)`.
- Check 3 PASSED in one go: 13 hygiene-free notations plus ~40 hypothesis renames (`h_left`->`g3`, ...). Steps:
  `set_option hygiene false` once after the fixed defs, then `local notation "𝔑" => 𝔰.BesselIndex` etc. Notations can use
  section variables (`hF`, `𝔰`, `a`) and other notations (`local notation "𝔉" => (𝔇).FreeIndex`, where `𝔇` => `hF.complexData`).
  Variable auto-inclusion works through notations.
- Notation traps: the tokens are letter-like, so `𝔊.inv` and `𝔅.map` lex as ONE identifier; write `(𝔊).inv` and `(𝔅).map`. `𝔎L` is also one
  identifier: keep a space after every token. With Edit replace_all, a trailing space in new_string gets trimmed, so fix the glued spots
  afterwards (`𝔎(` -> `𝔎 (`). replace_all also hits the notation lines themselves, the fixed defs and fixed statements: restore them all by
  hand, then reread the file. Keep the real name inside `simp [..]`, `rw [..]` and `push_cast [..]` unfold lists (I did not test notations there).
- Applying a notation for a function works (`𝔎 (x)`, `𝔮 l`, `𝔄 𝔰.ϱ y⁻¹`).
- Moving a helper out of `RealPlaceSizes.` (`hF.lM ..` -> `lM hF ..`) saves the prefix. But a helper whose body uses simps lemmas such as
  `complexData_levelUnit` needs the namespace (then keep the prefix).
- Bash here allowed only `tr .. | wc -m` and `rcx check`. Run rcx in the background with a long timeout; the output shows only the first
  line of each error, with line:col.

## Lemmas of this development (New/Spanning/Frames/RealPlaceGauge.lean, namespace New.Floors)
- `structure RealPlaceSizes 𝔰 ρ s b` fields: rho_eq, eight_mul_r_le_rho (8*r ≤ ρ), k_eq (k = s+3n+6), mul_cube_lt_s, pow_seven_le_k,
  ten_pow_le_varrho, two_le_b. `hF.complexData : PlaceData {i // i ≠ 𝔰.k₀} (𝔰.middleGram 1) 0` with @[simps] lemmas complexData_closePairs,
  complexData_levelUnit, complexData_measureH, ... `hF.haarRatio`, `hF.haarRatio_ne_zero_and_groupMeasure_eq_smul` (4-way ∧),
  instance groupMeasure.IsHaarMeasure, `hF.four_le : 4 ≤ ρ`, `hF.exists_isCommonBound hρ hS x y v`, `hF.gauge (hρ := by rfl) : Gauge hF.complexData`
  (ofSize j = {‖x‖ ≤ L^j}, loss = ofReal L ^ 2), `lengthAt g y = ‖toLp 2 (g⁻¹ *ᵥ y)‖`, `inducedLength g l y` (iInf over CongrBelow),
  `realDepth a g g'`, `realDepth_nonneg`, `hF.stableProducts_eq`, `hF.depth_eq : depth = ofReal (realDepth a x (x*y) / π)`,
  `dualColumnGaussian l g` (abbrev). Helper names pinned by fixed bodies: `norm_apply_le_one_of_sq_add_sq_lt_one`, `map_embedH_mconv_dirac`,
  `RealPlaceSizes.smul_mem_closePairs`.
- Lib facts used: heisenbergElem_mulVec, inclMatrix_val_mulVec, unipotentBelow_mulVec_apply, ae_ascConv_mem_unipotentBelow,
  lintegral_gaussian_eq_one, ascConv_heisenbergMeasure_invariant, unipotentBelow_eq_besselU, measurePreserving_freeEntries_besselHaar,
  LeGramFibre.insert, leFibreMeasure_frameVector/_dualVector, LeGramFibre.mconv_embedH_le, identDistrib_orbitMeasure_of_unfold,
  measurePreserving_normSq_sphereDensity, entry_norm_bound_of_unitary, norm_inner_J₁_le, U.form_mulVec_mulVec, star_dotProduct_self_eq_norm_sq.

## Process notes (New/Spanning/Frames/RealShells.lean: 34.3k -> 17.6k (check 1: 3 errors) -> 16.65k (check 2 OK) -> 16.14k (check 3 OK) -> 16.06k (check 4 OK))
- Checks 2-4 passed with no errors. Check 2 = the fix + notations `𝔶` => ‖(y : ℂ)‖ (`𝔶⁻¹` lexes fine), `𝔖` => 𝔰.scaledVolumeRatio, `𝔤` => hF.gauge hL
  (write `(𝔤).IsHead`), `𝔣` => (𝔇).formIntegrandL1Norm j p q F (applied as `𝔣 x ω`), plus ~30 renames. Check 3 = ~35 more renames and the
  small inlines below. Check 4 = renames of names that are substrings of lemma names, done as targeted Edits with context
  (`have div_le :`, `d5, div_le, inv_le]`, `fun R h_le ↦`, `← h_le,`), since `h_le` occurs inside `besselLength_le` and `one_le_t` inside `one_le_two`.
- **replace_all trap (new):** a replace_all of `𝔰.scaledVolumeRatio` -> `𝔖` also rewrote the notation line into `"𝔖" => 𝔖`. Add the notation
  line AFTER the replace_all, or fix it at once. A notation's RHS can only use notations declared BEFORE it, so `𝔚` (defined before `𝔤`) had to keep `hF.gauge hL`.
- PASSED small inlines: `obtain ⟨hx, hy⟩ := h (j + 1) le_rfl` instead of a typed `have ⟨hx, hy⟩ : .. := ..`; `simpa [f5] using (enorm_floorForm_le ω : ‖X‖ₑ ≤ _)`
  (an ascription with `_` instead of a typed have); `(le_mul_of_one_le_left' (mod_cast card_pos : (1 : ℝ≥0∞) ≤ card I))`;
  `exact ⟨_, Nat.isLeast_find ⟨l, fun a c ↦ ..⟩⟩` against `x ∈ dyadicShell 𝔰 ?i` (an IsLeast setOf def); `grw [g4 _ (by fun_prop) h2, ..]` where the typed h2 fixes `_`.
- I wrote the rewrite in 5 chunks right after reading (Write + Edit on `-- PARTn`), with short reasoning per chunk. That avoided the token limit.
  Check 1 had only 3 errors, all from ONE cause (below).
- **`variable (hF : ..)` + a helper whose STATEMENT does not mention hF**: hF is not included, so `hF.four_le` in the body is
  "Unknown identifier" and `hF.oM` gives "Invalid field notation". This happens when the statement only uses a notation that
  does not contain hF (`𝔙` => (π * ρ ^ 24) ^ 𝔰.k * ρ ^ ..). Fix: pass the fact (`oM (h : 4 ≤ ρ)`, called as `oM hF.four_le`).
- Layout that worked: `namespace IsCutBessel`, then the fixed def `formConst` (own `(hF)` binder), then `variable (hF : IsCutBessel ..)`,
  then `set_option hygiene false` + local notations. Helpers are declared with no hF binder and are called as `hF.mO hL`, `hF.vE`.
  Fixed lemmas keep their own `(hF : ..)` binder; it shadows the variable.
- Single-use helpers that I inlined: exists_mem_dyadicShell (into an h_cover `fun x _ ↦ Set.mem_iUnion.2 (by ..)`),
  notMem_positionBall_of_mem_dyadicShell and two_mul_div_pow_le_of_pow_le (into isShell_dyadicShell), exists_sq_le_realDepth
  (as an `obtain ⟨a, ha, h⟩ : ∃ .. := by by_contra! ..` in hasDeepVector), shell_bound_le_dampedPower and pi_sq_div_sq_pow_le
  (into norm_floorForm_le, after `grw [enorm_floorForm_le, hF.cL ..]; refine ofReal_le_ofReal ?_`), floorForm_eq_zero_of_lt +
  formMajorant_eq_zero_of_lt (merged into one helper `fZ`). I deleted the unused `norm_leadingMinor_le_of_besselOrbitalIntegral_ne_zero`.
- Parse rule seen in an original that passed: in `calc A ≤ B := by` followed by a newline, the tactic lines must be indented past the column of A.
  Later steps (`_ ≤ _ := by`) only need tactics indented past their own `_`. A `rw [show X = Y by rw [..]]` on one long line avoids the issue.

## Lemmas of this development (New/Spanning/Frames/RealShells.lean, namespace New.Floors[.IsCutBessel])
- Fixed: `IsCutBessel F rep ρ s b F₀ f` (extends IsCutPair b f rep (select F₀ F), RealPlaceSizes 𝔰 ρ s b; field `irreducible`),
  `positionBall 𝔰 T` (entries of x-1 ≤ T^(99n)), `dyadicShell 𝔰 i` (IsLeast exponent), `formConst`, `measurableSet_positionBall`,
  `isCut_complexData`, `mul_pow_four_le_s : 10^10 n^4 ≤ s`, `exists_gauge_isHead hF j p q K : ∃ L hL, IsHead p ∧ IsHead q ∧ ∀ R, .. → L^K ≤ ρ^K * hw*hw`,
  `isShell_dyadicShell hF hj hp hq i`, `formConst_mul_setLIntegral_compl_positionBall_le hF hj hp hq ht`,
  `lintegral_formMajorant_ne_top hF hj`, `norm_floorForm_le hF hj y hω h_local`.
- Facts: `(hF.gauge hL).ofSize i` is defeq to `{z | ‖z‖ ≤ L^i}` (Iff.rfl). `hF.complexData.volumeExponent = s` by `simp [volumeExponent, blockRank, hF.k_eq]`.
  Lib: `hF.lintegral_sq_cut_le`, `hF.toIsCutPair.lintegral_sq_inner_cut_le hF.irreducible v`, `hF.isBesselFunction .cut`, `hF.inCut_of_ne_zero`,
  `RealPlace.exists_norm_le_of_besselLength_le`, `c.formIntegrandL1Norm_le_formMajorant hω`, `enorm_floorForm_le ω`, `formMajorant_sq_le Γ hW hj hp ..`,
  `Γ.formMajorant_sq_le_of_hasDeepVector hW hj hp ⟨⟩ h_mass hV h_deep`, `Γ.floorMassLe_one ⟨j, _⟩ g`, `headWeight_nonneg`, `dampedPower`, `y.norm_pos`.

## Process notes (New/Spanning/Frames/RealBandLimits.lean: 35.4k -> 19.3k (check 1 OK) -> check 2 1 error -> 17.1k (check 3 OK) -> 16.9k (check 4 OK))
- Only 3 fixed decls (2 defs + final `exists_hasLocalBounds_of_isCutBessel`), so I inlined most single-use lemmas into the final
  theorem's bullets (continuity, mass bound with its sub-lemma `setLIntegral_quotientPairing_sq_le` as a `have sL`, wave/heads decay
  via `hF.norm_floorForm_le hi xu.unit (ω := ω) ..`, `integral_psi_mul_floorForm_succ` after `simp only [Φ, jF hlt]`) and put
  `set_option maxHeartbeats 1000000 in` before the fixed lemma (passed). Kept helpers whose statements are short or heavy proofs
  (`dL` descent, `lE` last-entry with `seal Finset.sum in`, `eQ`, `fQ`, `sQ`, `lA`, `nB`, `sE`, `sV`, `oA`, `rP`, `rA`).
- Helpers in `namespace New.Floors` taking `(hF : IsCutBessel ..)` must be called `rP hF`, NOT `hF.rP` (dot notation looks in `IsCutBessel.`).
- `variable (F) in` + def without docstring: I avoided it (risk of "missing target", like `open .. in`). Used `variable (F)` / def /
  `variable {F}` instead: passed.
- Reading before check 1 caught: a `by simpa .. using` with the term on the next line (parse trap), `(by ..).trans` (dot on a by-block:
  type unknown), a merged `grw [← pow_le_pow_left_iff ..]` on a sum (would square the whole goal), `h_ball _ (one_le_pow₀ ..)` /
  `Fintype.card_pos` args whose implicit was fixed only by a typed have (use `show 1 ≤ 𝔰.r from Fintype.card_pos`).
- Notation lexing trap again: `𝔮.map c` and `𝔦.foo` are single identifiers; replace_all of `hF.isCut_complexData` -> `𝔦` produced
  `𝔦.formIntegrandL1Norm_le_formMajorant`. After every replace_all to a notation, fix `X.` -> `(X).`.
- Check 2 FAILED on one spot: replace_all `hF.formConst` -> `𝔣` also hit the LEMMA `hF.formConst_mul_setLIntegral_compl_positionBall_le`.
  Before a replace_all of `hF.foo`, check for lemma names starting with `foo_` (same trap as `hF.haarRatio_ne_zero..`, which I
  avoided by replacing only `hF.haarRatio ^`/` *`/` •`/`.toReal`). Check 3 (that fix + `𝔪`/`𝔠` notations for repeated `.ofReal (..)`,
  untyped `let C := positionBall ..`, `let μ := (𝔇).groupMeasure`, `let c := ‖(𝔣 : ℂ)‖ₑ`) PASSED: 17.1k.
- Notations that worked here (hygiene false, after the fixed defs): `𝔇` hF.complexData, `𝔊` (𝔰.middleGram (1 : ℂ)).G, `𝔮` besselQuotMeasure,
  `𝔦` hF.isCut_complexData, `𝔨` normalizedCellIntegral F (applied `𝔨 p`), `𝔩` quotientPairing, `𝔣` hF.formConst, `𝔢` ENNReal.ofReal (..),
  `𝔥` hF.haarRatio, `𝔳` 𝔰.ϱ, `𝔴` weylElem 𝔳 (`𝔴 q`), `𝔪`/`𝔠` ENNReal.ofReal (..) mentioning the theorem binder `deg`. I avoided the
  untested tokens 𝔭 𝔫 𝔯 (switched to the known-safe 𝔩 𝔨 𝔳).
- Check 4 PASSED (final 16.9k): inlined the single-use `sV` (a real inequality, 230-char statement) as
  `(lemma ..).trans (ofReal_le_ofReal <| by <old body incl. let E, haves, calc ending `by field)`>)` inside the last calc step.
  The by-block's tactics sat at a column deeper than the calc step's `_`. Even `obtain ⟨d, rfl⟩ : ∃ d, s = .. := ..` (subst of the
  section variable `s`) worked inside the big final theorem.
- Workflow that worked well: check 1 = full rewrite (passed at once); 2 = notations + renames; 3 = fix + micro; 4 = one bigger inline.
  Always keep the exact old text of every edit in the last batch so that a failed final check can be reverted by Edit.
- Lemmas of this file (New.Floors): fixed `normalizedCellIntegral F p`, `quotientPairing A B x := ∫ ⟪A y, B (y*x)⟫ ∂besselQuotMeasure`,
  `exists_hasLocalBounds_of_isCutBessel`. Lib facts used: `integrable_and_integral_succ_eq_mul_floorForm Γ hW top hφ hφ_le hfin hH hdens hfloor hunit`,
  `hF.gauge.integral_psi_mul_floorForm_succ 𝔦 ⟨i, hlt⟩ c ξ hfin`, `hF.norm_floorForm_le`, `Γ.formIntegrandL1Norm_sq_le_of_{char,heads}`,
  `cartan_decomposition hσ hp hn`, `inner_besselOrbitalIntegral _ hW F.continuous_toFun hp hq`, `identDistrib_orbitMeasure_mul_right`,
  `hB.enorm_besselS_mul`, `hF.lintegral_sq_{cut_le,full_eq,sub_le}`, `posSemidef_gram`, `l2_opNorm_le_of_apply`, `realFrameGram_cellChart`.

## Process notes (New/Spanning/Frames/TopCorrelation.lean: 37.2k -> 15.5k check 1 (3 errors) -> 14.96k check 2 OK -> 14.68k check 3 OK -> 14.52k check 4 OK)
- Checks 3/4 (all passed): `unfold foo` instead of `rw [foo, foo]` for a def used twice in the goal; `have h1 := hΨ.integral_prod_right` instead of
  repeated `.integral_prod_right` chains; `filter_upwards [show .. from ..]` instead of a have; notations for repeated measures in NON-fixed code
  (`𝔪` F.partialGroupMeasure 𝔰.ϱ 2, `𝔨` F.floorMeasure 𝔰.ϱ, written `(𝔨).prod`, `∂𝔨`, `=ᵐ[𝔪]`); `h_le`->`hb` style renames via replace_all
  (read the file afterwards to check that no other identifier contained the substring).
- 14 fixed decls; inlined all other single-use helpers. Kept 2 helpers that are used twice: `iS` (inner of two scaledOrbitalIntegrals
  = headDensity p q * ∫ unfoldedPairing ∂𝔐) and `iU` (Integrable of unfoldedPairing (z.1*l) z.2 on quotientMeasureFrom i ×ˢ 𝔐).
- Check 1 errors: (1) `Matrix` is opened, so `mul_inv_rev` is AMBIGUOUS (clash with `Matrix.mul_inv_rev`). Use `_root_.mul_inv_rev`
  (I also prefixed inv_inv / inv_mul_cancel_left / mul_inv_cancel_left). (2) `rw [h0 y hy]` inside a
  `(eq_or_ne ..).elim (fun hy ↦ ..) fun hy ↦ by ..` lambda: the goal was not beta-reduced, so the pattern was not found. `simp only [h0 y hy]; simp` worked.
- Worked first try: `show ⟪_, _⟫_ℂ = ∫ .. by simpa only [..] using ..` as a rw step; `lintegral_floorMeasure_congr rfl fun σ hσ ↦ ..` nested 4 times;
  untyped `obtain ⟨_, ⟨α, rfl⟩, hp, hq⟩ := (dense_of_ae P.ae_isUnit).inter_nhds_nonempty ((near p).and (near q))`;
  `Eventually.curry_nhds (p := ..)` + `(finite_le_nat k).eventually_all.2`; `ext ⟨i, j⟩; exact integral_congr_ae (.of_forall fun y ↦ by by_cases hy : W y = 0 <;> simp [hy, h_eq])`
  for besselOrbitalIntegral (it unfolds by defeq); `simp (disch := fun_prop) only [← integral_const_mul, ← integral_finsetSum]`;
  `h.exists_gauge_isHead p q` with `[h : P.IsLargeLatticeData F]` (dot notation finds the inst-implicit arg); bare-binder
  `have foo x y (hy : ..) : .. := ..`; `change P.extendedBesselChar F.levelUnit (k * x * _) = ..` to unfold besselVector after `ext c`.
- Notations used here (hygiene false): `𝔏` intVectors P.integers n, `𝒲` Z.besselVector, `𝔴` weylElem 𝔰.ϱ, `𝔐` F.groupMeasure.prod F.groupMeasure,
  `𝔥` Γ.hasMatrixSize_of_ne_zero (isCut_besselVector Z) (used as `𝔥 hp.self_of_nhds hl hy hy'`), check 3: `𝔠` weylElem_mul_left_comm, `𝔣` floorGroup_anti 𝔰.ϱ.le_succ.
- Lemmas of this file: fixed `scaledOrbitalIntegral Z p l := (headDensity ϱ p 1).toReal • besselOrbitalIntegral 𝔊 W (w_p * l⁻¹)`, `unfoldedPairing Z p q l y`,
  `besselVector_mul_left Z hk x` (hk : k ∈ besselH ⊓ congruenceSubgroup), `exists_gauge_isHead p q [h]`, `eventually_scaledOrbitalIntegral_mul_eq_self Z p`,
  `exists_isCompact_scaledOrbitalIntegral_support Z p`, `integrable_inner_scaledOrbitalIntegral Z p q hl`, `floorForm_top_eq_integral Z p q ξ` (let-statement:
  Integrable f ∧ floorForm = ∫ f), `besselOrbitalIntegral_congr μ h_eq`, `exists_step_function_extension`, `sum_sum_mul_integral_nonneg`, `lintegral_ofReal_re_sum_sum_mul`.
- Lib facts: `weylElem_mul_left_comm hs : (∀ r x, w_r*(s*x) = s*(w_r*x)) ∧ (∀ r x, w_r⁻¹*(s*x) = s*(w_r⁻¹*x))`, `weylRatio ϱ p q = w_q⁻¹ * w_p`,
  `Γ.isCompact_hasMatrixSize`, `Γ.inner_besselOrbitalIntegral (μ :=) hcut hcont hp hq hl`, `(Γ.isPairingKernel_frameCorrelation_one hcut 0).exists_lintegral_le i`,
  `measurePreserving_prod_mul_swap`, `partialGroupMeasure_mconv_dirac rfl hs`, `descConv_add ϱ 2 0`, `F.ae_measureH_mem_besselH`, `ae_partialGroupMeasure_mem`,
  `frameGram_diag_mul`, `partialUnitriangularGroup_inf_floorGroup_last`, `modulus_le_one _ h`, `P.modulus_inv`, `isOpen_O`, `O.isOpen_units isOpen_O`,
  `P.isOpen_isCompact_volume_intVectors` (needs a typed obtain), `mulVec_mem_intVectors_iff`, `P.extendedBesselChar_mul_of_mem_unitaryLevel`,
  `conj_mem_unitaryLevel`, `Z.le_unitaryLevel_one c.out.2`, `hp.self_of_nhds.star_head hl`, `ProbabilityTheory.IdentDistrib` + `.integrable_iff`/`.integral_eq`.

## Process notes (New/Spanning/Frames/TopFloor.lean: 36.8k -> 17.24k passed check 3; 16.28k passed check 4 = notations + hyp renames)
- Check 4 (notations `𝔡` orbitPoint 𝔰.top, `𝔊` T.floorGroup 𝔰.ϱ, `𝔠` scaledOrbitalIntegral Z, with hygiene false, plus 2-char hyp renames) saved ~1k chars
  at no risk. After replace_all, restore the fixed def bodies/statements and any `foo Z` lemma-name hits (`integrable_inner_scaledOrbitalIntegral Z`).
- **Short helper names can CLASH with Lib helpers in an enclosing namespace**: my `mB` (declared in New.Floors) was called inside `namespace
  IntegralPlace.IsLargeLatticeData`, which already has a Lib `mB`, giving "Application type mismatch" at the first arg. Use unusual prefixes (`tpB`, `tpQ`).
- TopCorrelation lemmas (`integrable_inner_scaledOrbitalIntegral`, `exists_isCompact_scaledOrbitalIntegral_support`, `floorForm_top_eq_integral`,
  `eventually_scaledOrbitalIntegral_mul_eq_self`) live in `IntegralPlace.IsLargeLatticeData`. Helpers that call them unqualified must be inside it.
- **A failing big `refine` hides its `?_` bullets** (they are never elaborated), so a later check finds new errors there. Make refine args safe: pin
  implicit sets, e.g. `hC.inter_right (t := T.floorGroup 𝔰.ϱ) (..)`, else "don't know how to synthesize implicit C/t/p/H/l".
- FAILED: `calc _ = ..` when later steps use a `let I` but the goal shows it unfolded (simp_rw could not match). Write the calc LHS with `I`.
- FAILED: `· simp` for the IsEmpty case of `μ S * ∑ θ : i, .. ≤ ..`. Use `rw [univ_eq_empty, sum_empty, mul_zero]; exact zero_le`.
- FAILED: `(Subgroup.mem_inf.1 hk).2.1` where `.2 : k ∈ F.congruenceSubgroup` (a def): "Invalid projection". Use `by obtain ⟨-, h, -⟩ := hk; exact h`.
- FAILED (cause unknown): an untyped obtain of `integral_floorQuadricMeasure_top` + `refine ⟨h1.congr ?_, (integral_congr_ae ?_).symm.trans ..⟩; all_goals ..`
  in place of the typed `slice` let + typed obtain. Keep the original.
- Replace_all traps again: `"mB "`→`"tpB"` glued `tpBhl`; renaming `f_eq` hit `le_of_eq`→`le_oa4`. Grep for lemma names containing the pattern first.
- PASSED: global `open scoped Classical` + the fixed def with no docstring; `unfold fiberPairing; split_ifs with h0; · ..; all_goals rfl` for two dites
  with the same condition; `refine (hΦ _).symm.trans (congrArg Φ ?_)` then `unfold vectorOfLastEntry; rw [← mulVec_add]; congr 1; simp [funext_iff, mul_sub]`;
  `refine ((((isDisintegration_normFiberMeasure h.two_le_card).continuous_integral a b).comp (by fun_prop : Continuous fun z : .. ↦ ..)).const_mul c).continuousAt.congr ?_`;
  `rw [sE .., lintegral_ofReal_re_sum_sum_mul (fun a b ↦ iF ..) fun x ↦ sF Z hR ω _, Complex.re_ofReal_mul, ofReal_mul toReal_nonneg, ofReal_toReal (by simp)]`;
  `rw [h_form, mconv, integral_map measurable_mul.aemeasurable f_int.aestronglyMeasurable, integral_prod_symm (fun z ↦ f (z.1 * z.2)) (f_int.comp_measurable
  measurable_mul), ← h_pres.map_eq, integral_map h_pres.aemeasurable (by fun_prop)]`; the calc step `MeasurePreserving.integral_comp ⟨measurable_mul_const _,
  by rw [← mconv_dirac, F.measureH_mconv_dirac ..]⟩ (measurableEmbedding_mulRight _) fun k ↦ f (k * l)`; `unfold scaledOrbitalIntegral; congr 1; exact
  besselOrbitalIntegral_congr _ fun y _ ↦ by simp [mul_assoc, besselVector_mul_left Z hk]`; an inlined section `let σ x := ..` + `simpa [σ] using
  ((he.comp hm).const_mul l⁻¹).mul_const l`; `change ∫ y, _ ∂_ = ∫ y, _ ∂_` before `rw [← integral_mul_left_eq_self _ k]`.
- Lemmas of this file: `fiberPairing Z p q e` (dite over ∃ l ∈ G^ϱ, orbitPoint top l = e), `headSumNormSq Z R ω l`, `lastEntryDensity π Z p q`,
  `exists_step_function_eqOn_fiberPairing Z p q`, `integral_lastEntryDensity`, `continuous_lastEntryDensity`,
  `sum_lastEntryDensity_nonneg(_and_eq_inv_mul_lintegral) Z hN hR ω ht`, `sum_headSumNormSq_le_fiberPairing`, `two_le_card`, `orbitPoint_mem_lastVectorQuadric hl`.
- Lib facts: `partialUnitriangularGroup_inf_floorGroup_last`, `inv_mul_mem_of_orbitPoint_eq`, `F.measureH_mconv_dirac`, `F.ae_measureH_mem_besselH`,
  `mem_partialUnitriangularGroup_succ_iff`, `orbitPoint_eq_iff`, `topEichler_single/continuousAt_topEichler/topEichler_mem_floorGroup/orbitPoint_topEichler`,
  `h.exists_isotropic`, `frameGram_diag_mul`, `frameGram_eq_form_orbitPoint`, `partialGroupMeasure_top`, `measurePreserving_orbitPoint`,
  `isLocallyConstant_of_eventually_add`, `form_vectorOfLastEntry hN`.

## New/Spanning/Frames/Depth.lean (44,186 → 19,531, PASSED; subtree 347461)
- Method: one full rewrite (inline all non-fixed helpers, short `dp*` names, replace_all hypothesis renames, notations) then spend checks only
  on the errors. Check 1 had 2 real errors (+ cascades), check 2 had 2, check 3 passed (19,679), check 4 = a pure batch of 18 replace_all
  hypothesis renames (h_open→o1 ..., -148 chars) passed. Good use of a spare last check: renames only (zero risk, revertible by reverse replace_all).
  Watch prefixes: `h_ne` is a prefix of `h_near` → never replace_all it.
- Notations at namespace top (before `section`/`variable`) with `set_option hygiene false` worked in BOTH variable blocks:
  `𝔄`=`ascConv heisenbergMeasure`, `𝔦`=`F.invDepthWeight`, `𝔴`=`weylElem (a + 1) p`, `𝔑`=`𝔰.BesselIndex → A`, `𝔇`=a long indicator.
  After replace_all, restore every FIXED statement by hand (they must stay textually identical).
- Merged lemmas of a third `variable` block into the first section by adding `{p : ℕ → Aˣ} {Γ : Gauge F}` to its variable line: PASSED.
- Parse trap again (check 1): `by simpa only [..] using` + arg on the next line at a low column → parse error that cascades into
  "Invalid ⟨...⟩" + unsolved goals in enclosing lemmas. Fix: `have y4 := ..` on one line, then `using y4`.
- FAILED: dropping a typed `have h_size : sectionPoint a c.val n ∈ ..` (the lemma `sectionPoint_mem_vecsOfSize_of_isNear` states it with
  `(star (p a)).val`, not the `let c`), so `simp only [Ψ, indicator_of_mem ..]` silently did nothing → later Type mismatch. Keep types that mention lets.
- FAILED: `hφ.dpL fun w hw b hb ↦ ?_` / `fun b hb ↦ by rw [show .. by .., ..]` for IsOrthogonalBelow (rewrite pattern not found: the goal is
  not unfolded/elaborated yet). Keep the original `intro b hb` + typed `have`s.
- PASSED: `convert mem_vecsOfSize_mono (j := i + 9) (..) using 1; simp [..]` for a GaugesDifferLe field; `h_top.on_whole_space_of_hasShortDual (c := 5)`;
  `by_contra! h; obtain .. := exists_ne_zero_of_ae .. (zero_le.trans_lt h).ne'; refine absurd h (not_lt.2 ?_)` instead of
  `by_cases h_zero : ∫⁻ .. = 0` with the integral written out; `lintegral_mono fun n ↦ by generalize n * (τ * y) = z; ..`;
  `rw [depth, depth, Subset.antisymm (by simpa using h (x := ξ * x) (inv_mem hξ)) (h hξ)]` with a local `have h {ξ x} ..: S x ⊆ S (ξ * x)`;
  inlining an induction helper as `have z5 (a : ℕ) (ha : a ≤ j) {y} (hy : ..) : .. := by induction a with ..` inside the main proof.
- Lemmas of this file: `F.depth a x y` (= (volume stableProducts)⁻¹), `F.depthWeight j x y` (∏ a<j, depth⁻¹ ^ volumeExponent),
  `F.invDepthWeight j x g` (indicator isNear), `Γ.closeBelow l g`, `Γ.floorConst l`, `Γ.floorsConst`, `depth_mul_left hξ`, `le_depth_iff`,
  `depthWeight_succ/_div_succ/_mul_left`, `lintegral_mul_invDepthWeight_le`, `lintegral_depthWeight_le`, `floorMassLe_depth_pow`,
  `exists_lift_of_mem_closeBelow`, `hasMatrixSize_sub_one_of_stableProducts`, `exists_hasMatrixSize_of_isNear`.

## Process notes (New/Spanning/Frames/FiniteShells.lean, 2nd attempt: 33.9k -> 13.26k PASSED on check 3 -> 13.11k PASSED on check 4)
- Check 4 (all passed): dropped `InnerProductSpace QuotientGroup` from `open`, added notation `𝔠` => isCut_besselVector Z (6 uses), and
  `mul_assoc (_ * 𝔡 ^ 6)` (an explicit `_` hole inside a grw term is fine). Check 3 contained ONLY the fix, so check 4 could be risked safely.
  Untested ideas left: dropping `noncomputable section` (both fixed defs are Set-valued), inlining the typed `have h4 : ⟨J, hJ⟩ ∈ hf.toFinset`.
- The `candidate_*.lean` file from the 1st attempt was GONE (fresh chunk dir). Don't rely on saving files across runs; only library.md persists.
- Rewrote from scratch in 4 chunks right after reading (Write + Edit on `-- PARTn`), reasoning kept short. Check 1: 3 errors (2 causes),
  check 2: 1 error, check 3: OK. No infra failures this time; each check took about 5-15 min (run in background, wait for the notification).
- **rcases `rfl` REORDERS the context (new trap, cost 1 check)**: `obtain ⟨J, ⟨hJ, rfl⟩, hx⟩ := Set.mem_iUnion₂.1 hx` (the rfl substs the
  theorem variable `t`) re-introduces the OLD `hx : x ∈ dyadicShell t` AFTER the new one, so `hx` then names the old hypothesis
  ("Application type mismatch" at every use). Never reuse the consumed hypothesis's name when the pattern contains `rfl`.
- **simpa goal shape (cost 1 check)**: `exact g4.mem_unitaryLevel g5 fun i k ↦ by simpa [Γ] using ..` failed ("Type mismatch: After
  simplification") even with a typed hypothesis. The goal came from the lemma's own IsIntMatrix form. Keep the original's typed
  `have g6 : IsIntMatrix integers (F.levelUnit⁻¹.val • (x.val.val - 1)) := fun i k ↦ by have g7 : .. ∈ Γ.ofSize (99 * 𝔰.n) := ..; simpa [Γ] using g7`.
  General rule: when the original states BOTH sides of a simpa with typed haves, keep both typed.
- Kept helpers: `dI` (denominator ideal, 2 uses), `gE` (generator, 2 uses), `cL` (clog bound; needs a variable N for `obtain rfl`),
  `sL` (= lintegral_shells_le, 3 uses). Everything else was inlined (8 helpers). Notations: `𝒲` Z.besselVector, `𝔢` ofReal √(genIndex η.val),
  `𝔡` (denomIndex integers ξ.val : ℝ≥0∞)⁻¹, `𝔠` isCut_besselVector Z (write `(𝔠).foo`).

## Patterns that PASSED (FiniteShells, 2nd attempt)
- `refine le_trans (Γ.lintegral_le_of_shells (r := r) .. (fun x hx ↦ ?_) ..) ?_`: le_trans pushes the goal's LHS into the first arg
  (unlike `(X).trans ?_`, which elaborates X with no expected type). Pass `(r := r)` because only a by-block mentions r. Goal order:
  [inner ?_, trans ?_].
- `sL .. (Γ := Γ) rfl ..` makes the result mention the `set` variable Γ (so `simp [.., Γ.loss_ne_top]` works). Also `(e := 𝔢)` / `(e := 1)`
  named whenever e only shows up in a lambda's by-block.
- One big grw on the main goal: `grw [PlaceData.enorm_floorForm_le ω, sL .. fun h5 x hx ↦ by grw [..], mul_assoc (_ * 𝔡 ^ 6),
  ← hL (E) (by ..), show a = b by ring, h2, h3, Γ.modulus_le k β⁻¹ (show .. by simp), min_le_right, h4]`, then `exact le_of_eq (by ring)`.
  Use `mul_assoc (X)` first so that `← hL` finds `(2/m)^K * ofReal ..` as a subterm (products are left-associated).
- kabstract is PRE-order (outermost match first, LHS before RHS). So `grw [min_le_right, pow_add, mul_right_comm, mul_assoc (Q⁻¹ ^ t),
  ← mul_pow, show Q⁻¹ * 2 ≤ 1 by grw [hQ_two, ENNReal.inv_mul_le_one], one_pow, mul_one]` turned `min 1 Q⁻¹ ^ (t+N) * mR * 2 ^ N` into
  `Q⁻¹ ^ t * mR`. I used it as `grw [h3.trans (show _ ≤ Q⁻¹ ^ t * mR by grw [..]), ..]` (the `_` is filled from h3).
- `rw [← show volume (S) = 𝔡 from lemma ..]; exact modulus_le_volume fun a ha ↦ ⟨show ξ.val * (w.val * a) ∈ integers by .., P.integers.mul_mem hw ha⟩`.
- Inlined `exists_unit_common_divisor` with `let η : Aˣ := .mkOfMulEqOne ..` plus `have h5 : η⁻¹.val = ξ⁻¹.val * a := rfl`, and the
  linear_combination coefficients merged (`e * h2 + a * (β - ξ : A) * h1`). `refine ⟨.., fun x hx ↦ lemma .. fun z hz ↦ ?_, ?_⟩`: a `?_`
  under binders inside refine works (the goal gets x hx z hz).
- `modulus_le_half` with its helper inlined: untyped `obtain ⟨I, h1, h2, h3⟩ := exists_ideal_cardQuot_eq c hc`; `rw [ENNReal.le_inv_iff_le_inv, ← h3]`;
  `exact_mod_cast (Nat.two_le_iff _).2 ⟨h1, mt Submodule.cardQuot_eq_one_iff.1 (by rintro rfl; exact hc_inv (by simpa using
  (h2.le ⟨1, Submodule.mem_top, rfl⟩ : (1 : A) ∈ {x : A | c⁻¹.val * x ∈ integers})))⟩`.
- `Classical.byContradiction fun h7 ↦ h3 <| by ..` as the body of `hasDeepVector_inv_iff.2 fun y ⟨hy, h5, h6⟩ ↦ ..`; inside, a `have h8 .. :=
  let ⟨c, hc, g1, g2⟩ := ..; ⟨c, g1, by simpa [Γ] using Classical.byContradiction fun g3 ↦ h7 ⟨a, Nat.zero_le _, ..⟩⟩` (h7 : ¬∃ ..).
- `have h3 := sL Z .. (Γ := Γ) rfl h1 h1 (fun h ↦ absurd rfl h) (f := f) (Set.indicator_le_self _ _ _) h2` with a `let f := Kᶜ.indicator ..`.
