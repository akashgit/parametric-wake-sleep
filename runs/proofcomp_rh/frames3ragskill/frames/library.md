# Library
## Checker facts (learned on New/Spanning/Frames/Lengths.lean, 26708 -> 11675, 4/4 checks passed)
- Removing ALL docstrings (also on fixed defs, structures, and structure fields) is accepted. Removing
  the module doc `/-! -/` and comments is fine. `noncomputable section` can be dropped if the only
  noncomputable def keeps its `noncomputable def` modifier.
- Unclosed `namespace` and `section` at EOF are fine, so drop the trailing `end`s. Anonymous
  `section ... end` works where a `variable {l : ℕ}` must shadow an outer `l : Type`.
- Whitespace is free: break long lines (keep them under 100 chars), so score only counts tokens.
- Renamed or inlined non-fixed helpers freely (short names like `eil`, `H`, `npm`, `sfm`). Kept the
  hypothesis names in fixed statements (named-arg risk downstream).
- Errors are reported per declaration, so one check shows all failures. Batch independent edits.

## Lemmas in New/Spanning/Frames/Lengths.lean (namespace New.Floors)
- `Size.mem_ofSize_mono (h : α ∈ S.ofSize i) (hij : i ≤ j := by lia) : α ∈ S.ofSize j`; also
  `mem_vecsOfSize_mono`, `HasMatrixSize.mono` (autoParam lia, so omit when j comes from expected type).
- `Size.dotProduct_mem_ofSize (hw : ∀ a, v a ≠ 0 → w a ∈ S.ofSize i) (hv : v ∈ S.vecsOfSize j) :
  w ⬝ᵥ v ∈ S.ofSize (i + j + 1)`; `HasMatrixSize.mulVec/mul` (+1 each), `sub_mem_ofSize` (+1),
  `form_mem_ofSize` (i+j+3), `neg_mem_ofSize`, `star_mem_ofSize`, `smul_mem_vecsOfSize` (i+j).
- `CongrBelow l ω ω' := ∀ k, l ≤ level k → ω' k = ω k`; `IsOrthogonalBelow l ω := ∀ b : Fin ϱ,
  b.val < l → ω (eStar b) = 0`; `level (inl b)` reduces by defeq to `↑b`, and
  `level (eStar b)` to `2*ϱ - b`.

## Proof patterns that worked
- `Set.mem_of_eq_of_mem (hab : a = b) (hb : b ∈ s) : a ∈ s`: use
  `refine Set.mem_of_eq_of_mem ?_ (size-lemma-term)` and then `simp only [...]; ring`, instead of
  `rw [show LONG = LONG' by ...]`. You never restate the expression. Saved about 200 chars.
- Matrix `(X * Y) a b` unifies with `?w ⬝ᵥ ?v` by defeq, so `rw [mul_apply']` before
  `exact dotProduct_mem_ofSize ...` is unnecessary (term mode works). `refine Finset.sum_congr rfl
  fun k _ ↦ ?_` works directly on a `u ⬝ᵥ x = u ⬝ᵥ y` goal (no `unfold dotProduct`).
- Typed `have h (b) : LONG := by rw [..]; exact ..` used once inside a sum can be inlined as
  `fun b ↦ term` when expected-type propagation fixes the mvars. Put a `rw` on a sub-goal
  (e.g. `fun a c ↦ by rw [succAbove_last]; exact ...`) so the outer term stays first-order.
- Avoid lambdas as args whose expected type is `?m (f x) = ...` with ?m unassigned (non-pattern),
  e.g. inside `rw [lemma h (fun b h ↦ ...)]` with no expected type. Keep a typed `have` there.
- Factor out a repeated "sum over coordinates, equal on level ≥ l, zero below" argument into one
  helper `H (hu : ∀ b, b < l → u (inl b) = 0) (h : CongrBelow l ω ω') : u ⬝ᵥ ω' = u ⬝ᵥ ω`, then
  use `dotProduct_comm` / `dotProduct_mulVec` to reach that shape.
- Repeated `simp [defA, defB, defC, ...]` lists: `simp only [defA, defB]` once at the top (for
  defs with no extra args) and drop them from later simps. Keep defs whose equation needs more
  args (like matrix-valued `weylOn`) in the later simps.
- `have := S.mul_mem_ofSize h (S.zero_one_mem_ofSize (j - i)).2; rwa [mul_one,
  Nat.add_sub_of_le hij] at this` for monotonicity.
- `by_cases e : i = k <;> simp [..., e]` replaces `obtain rfl | e := eq_or_ne i k` plus two simps.
- Dropping a long `obtain ⟨..⟩ : TYPE := lemma k` ascription worked (the lemma's statement matched).
## Proof patterns that worked
- `Set.mem_of_eq_of_mem (hab : a = b) (hb : b ∈ s) : a ∈ s`: use
  `refine Set.mem_of_eq_of_mem ?_ (size-lemma-term)` and then `simp only [...]; ring`, instead of
  `rw [show LONG = LONG' by ...]`. You never restate the expression. Saved about 200 chars.
- Matrix `(X * Y) a b` unifies with `?w ⬝ᵥ ?v` by defeq, so `rw [mul_apply']` before
  `exact dotProduct_mem_ofSize ...` is unnecessary (term mode works). `refine Finset.sum_congr rfl
  fun k _ ↦ ?_` works directly on a `u ⬝ᵥ x = u ⬝ᵥ y` goal (no `unfold dotProduct`).
- Typed `have h (b) : LONG := by rw [..]; exact ..` used once inside a sum can be inlined as
  `fun b ↦ term` when expected-type propagation fixes the mvars. Put a `rw` on a sub-goal
  (e.g. `fun a c ↦ by rw [succAbove_last]; exact ...`) so the outer term stays first-order.
- Avoid lambdas as args whose expected type is `?m (f x) = ...` with ?m unassigned (non-pattern),
  e.g. inside `rw [lemma h (fun b h ↦ ...)]` with no expected type. Keep a typed `have` there.
- Factor out a repeated "sum over coordinates, equal on level ≥ l, zero below" argument into one
  helper `H (hu : ∀ b, b < l → u (inl b) = 0) (h : CongrBelow l ω ω') : u ⬝ᵥ ω' = u ⬝ᵥ ω`, then
  use `dotProduct_comm` / `dotProduct_mulVec` to reach that shape.
- Repeated `simp [defA, defB, defC, ...]` lists: `simp only [defA, defB]` once at the top (for
  defs with no extra args) and drop them from later simps. Keep defs whose equation needs more
  args (like matrix-valued `weylOn`) in the later simps.
- `have := S.mul_mem_ofSize h (S.zero_one_mem_ofSize (j - i)).2; rwa [mul_one,
  Nat.add_sub_of_le hij] at this` for monotonicity.
- `by_cases e : i = k <;> simp [..., e]` replaces `obtain rfl | e := eq_or_ne i k` plus two simps.
- Dropping a long `obtain ⟨..⟩ : TYPE := lemma k` ascription worked (the lemma's statement matched).

## Checker facts (learned on New/Spanning/Frames/Levels.lean, 4 checks, final OK)
- Fixed theorem statements are compared as SOURCE TEXT (whitespace-insensitive). Removing a
  `{F : PlaceData ι T m}` binder so that the `variable` supplies it (same elaborated type) was
  REJECTED ("statement changed"). Keep every binder of a fixed signature as written.
- Instances (also the anonymous `instance:` entry) count as definitions: the body must be verbatim.
  `fun_cases f <;> infer_instance` in place of `fun_cases f` + `all_goals infer_instance` was
  REJECTED. Do not touch fixed defs/instances beyond deleting docstrings.
- If the build passes, the rejection only lists the statement/def diffs, so one check still
  confirms that all proof edits compile.

## Proof patterns (Levels.lean, namespace New.Floors.PlaceData)
- `obtain ⟨a, b⟩ := hs` for `hs : s ∈ H ⊓ K` gives Set-coerced memberships; later
  `mul_mem`/`inv_mem` inside an anonymous constructor then failed instance synthesis. Use
  `Subgroup.mem_inf.mp hs`, and keep a typed `have hm : _ ∈ S` for the component.
- These worked: dropping the obtain ascriptions on `exists_floorGroup_mul_unipotentBelow`,
  `exists_floorGroup_mul_floorUnipotent`, `exists_factor_orbitPoint` and Mathlib
  `exists_pos_lintegral_lt_of_sigmaFinite μ top_ne_zero`; `calc _ = X := ..` (first LHS `_`) and
  `_ = _ := ..` (last step); `let μ := ...` with no type; a lambda as a simp lemma
  (`simp [fun x ↦ (hp x).ne']`); `all_goals simp [lemmas, *]` for the leftover `fun_cases` branches.
- `simpa [defs, Injective] using And.intro (fun c (h : a < c) ↦ h.ne) fun c (h : a < c) ↦ h.ne'`
  replaces a `suffices (∀ c, ..) ∧ ∀ c, .. by simpa using this; exact ⟨..⟩` block. (A bare `⟨..⟩`
  after `using` has no expected type and fails.)
- A helper used under a `set r := p j / q j` gets a hypothesis `(hr : r = p j / q j)` and starts
  with `subst hr`. Callers pass `W hj hr` in `simp`, with no restated `have`. (simp would normalise
  `↑(p j / q j)` first, so a statement in the unfolded form doesn't match.)
- A `(by rw [...])` argument for an `F.groupMeasure = ρ ∗ₘ ν` hypothesis works once `(F := F)` is
  given; the tactic runs after the other arguments fix ρ and ν. In `rw [← H _ (by ...)]` with an
  unknown `_`, pass the argument explicitly instead.
- Fixed lemmas of Levels (for later files): `floorMeasure_top` (@[simp]),
  `lintegral_floorMeasure_congr` (@[congr], `hμ : F.floorMeasure l = μ`), `ae_floorMeasure_mem`,
  `ae_partialGroupMeasure_mem`, `partialGroupMeasure_ne_zero`, `partialGroupMeasure_mconv_dirac
  (h : l + i = 𝔰.ϱ + 2) (hs : s ∈ floorGroup l)`, `measurePreserving_orbitPoint b`.
## Proof patterns (Levels.lean, namespace New.Floors.PlaceData)
- `obtain ⟨a, b⟩ := hs` for `hs : s ∈ H ⊓ K` gives Set-coerced memberships; later
  `mul_mem`/`inv_mem` inside an anonymous constructor then failed instance synthesis. Use
  `Subgroup.mem_inf.mp hs`, and keep a typed `have hm : _ ∈ S` for the component.
- These worked: dropping the obtain ascriptions on `exists_floorGroup_mul_unipotentBelow`,
  `exists_floorGroup_mul_floorUnipotent`, `exists_factor_orbitPoint` and Mathlib
  `exists_pos_lintegral_lt_of_sigmaFinite μ top_ne_zero`; `calc _ = X := ..` (first LHS `_`) and
  `_ = _ := ..` (last step); `let μ := ...` with no type; a lambda as a simp lemma
  (`simp [fun x ↦ (hp x).ne']`); `all_goals simp [lemmas, *]` for the leftover `fun_cases` branches.
- `simpa [defs, Injective] using And.intro (fun c (h : a < c) ↦ h.ne) fun c (h : a < c) ↦ h.ne'`
  replaces a `suffices (∀ c, ..) ∧ ∀ c, .. by simpa using this; exact ⟨..⟩` block. (A bare `⟨..⟩`
  after `using` has no expected type and fails.)
- A helper used under a `set r := p j / q j` gets a hypothesis `(hr : r = p j / q j)` and starts
  with `subst hr`. Callers pass `W hj hr` in `simp`, with no restated `have`. (simp would normalise
  `↑(p j / q j)` first, so a statement in the unfolded form doesn't match.)
- A `(by rw [...])` argument for an `F.groupMeasure = ρ ∗ₘ ν` hypothesis works once `(F := F)` is
  given; the tactic runs after the other arguments fix ρ and ν. In `rw [← H _ (by ...)]` with an
  unknown `_`, pass the argument explicitly instead.
- Fixed lemmas of Levels (for later files): `floorMeasure_top` (@[simp]),
  `lintegral_floorMeasure_congr` (@[congr], `hμ : F.floorMeasure l = μ`), `ae_floorMeasure_mem`,
  `ae_partialGroupMeasure_mem`, `partialGroupMeasure_ne_zero`, `partialGroupMeasure_mconv_dirac
  (h : l + i = 𝔰.ϱ + 2) (hs : s ∈ floorGroup l)`, `measurePreserving_orbitPoint b`.

## Checker facts (TwoGauges.lean, ~23k -> ~11.5k, 3/4 checks used)
- The checker compares fixed statements as SOURCE TEXT, not by elaborated term. Writing
  `s.val.val` for `(s : Matrix ..)` or `(∏..).val` for `(↑(∏..) : A)` was REJECTED ("statement
  changed"). Copy fixed statements verbatim, line breaks included. Only proofs, docstrings and the
  binder lines of non-fixed lemmas are free.
- Merging the `variable` lines is fine if the variable order stays the same. Keep the
  `omit [IsHermitianUnit T.splitGram] in` lines on fixed lemmas.
- Inline non-fixed helpers that are used once, as `have`s or straight into the caller. The Cramer
  helper went into `dual_mem_vecsOfSize`. `hasMatrixSize_weylElem_inv` and the `s⁻¹` bound went into
  `hasMatrixSize_of_isHead`. For the latter, pass `(c := 10 * 𝔰.n + 1)` to
  `on_whole_space_of_hasShortDual` and give the hypotheses as lambdas.
## Fixed lemmas of TwoGauges (namespace New.Floors.Size)
- `GaugesDifferLe.of_succ`, `.on_whole_space_of_hasShortDual` (no IsHermitianUnit),
  `.hasMatrixSize_sub_one (hr_star) (h : GaugesDifferLe r g (g*x) 0 i) : HasMatrixSize (i+4)
  (r⁻¹ • (x - 1))`, `leadingMinor_mem_ofSize`, `head_products_mem_ofSize`, `dual_mem_vecsOfSize`,
  `head_entries_mem_ofSize` (p a, (p a)⁻¹, s i (eStar a) all have size 10n), `hasMatrixSize_of_isHead`.
## Patterns that worked (TwoGauges)
- `obtain ⟨f, hf, hfl⟩ := hg` works on `InducedLengthLe`/`HasShortDual`/`AgreesModulo` with no
  type ascription (rcases unfolds the defs). Anonymous `⟨_, proof, ..⟩` works on those goals too.
  The `_` witness gets filled in by a later component.
- One `refine ⟨w, fun k hk ↦ ?_, Set.mem_of_eq_of_mem ?_ (mono (sub_mem (mono ha) (sub_mem ..)))⟩`
  followed by `simp only [..]; module` replaced a stated `h_terms` equation plus two typed haves.
  The `mono` autoParams (`by lia`) resolve after all sizes are known.
- `rw [mul_add_one, ← add_assoc, add_right_comm]` replaced `rw [show t + k*(j+1) = t + k + k*j by ring]`.
- `rw [← inv_mul_cancel_left s g]` on the goal, then `exact (h.mul (hK hsK)).mono (by nlinarith)`:
  the matrix of `s⁻¹ * (s * g)` and the product of the matrices match by defeq.
- `rw [hd, Units.inv_mul_cancel_left]; simp` avoids simp splitting `↑(∏ ..)⁻¹` via `Units.coe_prod`.
- `fun b (hb : ↑b < 0) ↦ by lia` closes a non-arithmetic goal from a contradictory hypothesis.
- FAILED: `Pi.single (eStar a) 1 - M *ᵥ Pi.single (eStar a) 1` as a bare `show` type. The first
  `Pi.single` gets no expected type, and `simpa` then reports "Type mismatch after simplification".
  Writing `(1 : Matrix ..) *ᵥ Pi.single ..` fixed it.
## Patterns that worked (TwoGauges)
- `obtain ⟨f, hf, hfl⟩ := hg` works on `InducedLengthLe`/`HasShortDual`/`AgreesModulo` with no
  type ascription (rcases unfolds the defs). Anonymous `⟨_, proof, ..⟩` works on those goals too.
  The `_` witness gets filled in by a later component.
- One `refine ⟨w, fun k hk ↦ ?_, Set.mem_of_eq_of_mem ?_ (mono (sub_mem (mono ha) (sub_mem ..)))⟩`
  followed by `simp only [..]; module` replaced a stated `h_terms` equation plus two typed haves.
  The `mono` autoParams (`by lia`) resolve after all sizes are known.
- `rw [mul_add_one, ← add_assoc, add_right_comm]` replaced `rw [show t + k*(j+1) = t + k + k*j by ring]`.
- `rw [← inv_mul_cancel_left s g]` on the goal, then `exact (h.mul (hK hsK)).mono (by nlinarith)`:
  the matrix of `s⁻¹ * (s * g)` and the product of the matrices match by defeq.
- `rw [hd, Units.inv_mul_cancel_left]; simp` avoids simp splitting `↑(∏ ..)⁻¹` via `Units.coe_prod`.
- `fun b (hb : ↑b < 0) ↦ by lia` closes a non-arithmetic goal from a contradictory hypothesis.
- FAILED: `Pi.single (eStar a) 1 - M *ᵥ Pi.single (eStar a) 1` as a bare `show` type. The first
  `Pi.single` gets no expected type, and `simpa` then reports "Type mismatch after simplification".
  Writing `(1 : Matrix ..) *ᵥ Pi.single ..` fixed it.

## Checker facts + patterns (Correlations.lean; 4 checks, 505591 -> 491475)
- The checker ACCEPTED: all docstrings removed (on fixed defs, structures and their fields too);
  the `noncomputable section`/namespace left unclosed at EOF; a fixed lemma's variable block
  merged into another block with a different type name (`R` -> `A`), keeping the binder order
  (new variables appended at the end of the block, unused ones are dropped automatically).
  Binder names in fixed signatures were left alone (the checker might compare text).
- Fixed lemmas of Correlations (namespace New.Floors.PlaceData): `IsNear.anti`,
  `IsNear.of_floorGroup_mul (h : F.IsNear i (x*g)) (hx : x ∈ floorGroup j) (hji := by lia)`,
  `isNear_mul_iff` (@[simp]), `measurableSet_isNear`, `IsPairingKernel.{mono,
  partialCorrelation_eq_integral_floorMeasure, integrable_partialCorrelation_succ,
  enorm_partialCorrelation_le, partialCorrelation_mul_left, stronglyMeasurable_partialCorrelation}`;
  `Gauge.{one_le_loss, isBalanced_of_isNear, orbitPoint_mem_vecsOfSize, measurableSet_*}`.
- `IsNear` (def `∃ ξ ∈ R j, ξ * g ∈ boxSet`): term-mode `let ⟨ξ, hξ, h⟩ := h_near; ⟨..⟩` and
  `fun ⟨η, hη, h⟩ ↦ ⟨..⟩` both work (pattern matching goes through the def). Also for
  `g ∈ ↑H * K` (pointwise): `fun ⟨ξ, hξ, x, hx, e⟩ ↦`.
- FAILED: a type ascription `(fun h ↦ .. : k ≠ inl a)` used as a simp lemma. The ascription is
  not kept, so simp sees `k = inl a → False` and does nothing useful. Use
  `show k ≠ inl a from fun h ↦ ..`.
- FAILED: `(integral_integral_swap (h.comp_measurable measurable_mul)).trans X`. The head of a
  dot call gets no expected type, so the higher-order `?f` stays unsolved. `Eq.trans (lemma ..)
  (by simp only [..])` works because the expected type is propagated to the first argument.
- FAILED in rw: rewrite terms are matched with reducible transparency, so a `MeasurableSet (f ⁻¹' S)`
  argument won't match `{g | P (g * c)}`. Keep a typed `have hm : MeasurableSet {..} := ..`.
- `h ▸ e` works when the goal contains h's LHS or RHS: `this ▸ (closed.mul_right_of_isCompact
  ..).measurableSet`, `(show a = b by group) ▸ hg.mul ..`, and `hk.lemma ▸ enorm_integral_le_lintegral_enorm _`
  (the lemma's implicit args are filled in by kabstract).
- `(eq_lemma h).ge X` / `.le X` instead of `by rw [eq_lemma h]; exact X` for subgroup membership.
- Structure-valued `{ hk with f := .. }` -> `⟨hk.1, hk.2, new, hk.4, hk.5⟩`; `hk.4 l` for fields.
- `simp [..] at h_congr` (instead of stating the long rewritten equation as a `have` and doing
  `rw [hc] at h_congr`) worked. Later `h_congr k _` simp lemmas still evaluate coordinates.
- Exact by defeq without the `Subgroup.coe_mul, Units.val_mul` rewrites worked for
  `hg.mul (..).inv : HasMatrixSize (i+6) ↑↑(g * x⁻¹)`.
## Checker facts + patterns (Correlations.lean; 4 checks, 505591 -> 491475)
- The checker ACCEPTED: all docstrings removed (on fixed defs, structures and their fields too);
  the `noncomputable section`/namespace left unclosed at EOF; a fixed lemma's variable block
  merged into another block with a different type name (`R` -> `A`), keeping the binder order
  (new variables appended at the end of the block, unused ones are dropped automatically).
  Binder names in fixed signatures were left alone (the checker might compare text).
- Fixed lemmas of Correlations (namespace New.Floors.PlaceData): `IsNear.anti`,
  `IsNear.of_floorGroup_mul (h : F.IsNear i (x*g)) (hx : x ∈ floorGroup j) (hji := by lia)`,
  `isNear_mul_iff` (@[simp]), `measurableSet_isNear`, `IsPairingKernel.{mono,
  partialCorrelation_eq_integral_floorMeasure, integrable_partialCorrelation_succ,
  enorm_partialCorrelation_le, partialCorrelation_mul_left, stronglyMeasurable_partialCorrelation}`;
  `Gauge.{one_le_loss, isBalanced_of_isNear, orbitPoint_mem_vecsOfSize, measurableSet_*}`.
- `IsNear` (def `∃ ξ ∈ R j, ξ * g ∈ boxSet`): term-mode `let ⟨ξ, hξ, h⟩ := h_near; ⟨..⟩` and
  `fun ⟨η, hη, h⟩ ↦ ⟨..⟩` both work (pattern matching goes through the def). Also for
  `g ∈ ↑H * K` (pointwise): `fun ⟨ξ, hξ, x, hx, e⟩ ↦`.
- FAILED: a type ascription `(fun h ↦ .. : k ≠ inl a)` used as a simp lemma. The ascription is
  not kept, so simp sees `k = inl a → False` and does nothing useful. Use
  `show k ≠ inl a from fun h ↦ ..`.
- FAILED: `(integral_integral_swap (h.comp_measurable measurable_mul)).trans X`. The head of a
  dot call gets no expected type, so the higher-order `?f` stays unsolved. `Eq.trans (lemma ..)
  (by simp only [..])` works because the expected type is propagated to the first argument.
- FAILED in rw: rewrite terms are matched with reducible transparency, so a `MeasurableSet (f ⁻¹' S)`
  argument won't match `{g | P (g * c)}`. Keep a typed `have hm : MeasurableSet {..} := ..`.
- `h ▸ e` works when the goal contains h's LHS or RHS: `this ▸ (closed.mul_right_of_isCompact
  ..).measurableSet`, `(show a = b by group) ▸ hg.mul ..`, and `hk.lemma ▸ enorm_integral_le_lintegral_enorm _`
  (the lemma's implicit args are filled in by kabstract).
- `(eq_lemma h).ge X` / `.le X` instead of `by rw [eq_lemma h]; exact X` for subgroup membership.
- Structure-valued `{ hk with f := .. }` -> `⟨hk.1, hk.2, new, hk.4, hk.5⟩`; `hk.4 l` for fields.
- `simp [..] at h_congr` (instead of stating the long rewritten equation as a `have` and doing
  `rw [hc] at h_congr`) worked. Later `h_congr k _` simp lemmas still evaluate coordinates.
- Exact by defeq without the `Subgroup.coe_mul, Units.val_mul` rewrites worked for
  `hg.mul (..).inv : HasMatrixSize (i+6) ↑↑(g * x⁻¹)`.

## QuadricVolumes.lean (4 checks, 26346 -> 12818 non-ws chars; all passed except 1 parse slip)
- Fixed lemmas (ns New.Floors[.Gauge]): `mem_vecsOfSize_of_floorBasis_mulVec (h : F.floorBasis b *ᵥ x ∈
  Γ.vecsOfSize j) : x ∈ Γ.vecsOfSize (j+4)`, `exists_blocks`, `exists_isSolvedIn`, `volume_pow_mul_le`,
  `setLIntegral_map_floorBasis_le`, `setLIntegral_orthonormalPart_le (hρ : ρ = floorVolume b ∨ ρ =
  F.floorQuadricMeasure b) (hB : ∫⁻ w in Γ.vecsOfSize (j+4), φ w ≤ B)` (bound Λ^(99n(j+6))*B),
  `lintegral_heisenbergMeasure_le u hI hΦ (hB autoParam) hΨ`, defs `sectionPoint a c n := c • n⁻¹ *ᵥ
  single (eStar a) 1`, `sectionMeasure`; `weylElem_mulVec_eStar`, `congrBelow_sectionPoint_orbitPoint`,
  `CongrBelow.orthonormalPart_conjTranspose_mulVec_eq`, `Gauge.sectionPoint_mem_vecsOfSize_of_isNear`,
  `Gauge.setLIntegral_sectionMeasure_le`, `exists_sectionPoint_heisenbergElem_eq`, `measurable_sectionPoint`.
- SCORE IS NON-WHITESPACE CHARS: line breaks/indentation are free; only tokens count.
- PARSE TRAP: in `(by simpa [..] using\n  term)` the term on the next line must be indented MORE
  than the `simpa` column, otherwise parse error. Put such `using` terms on one line.
- Worked: inlining a single-use helper lemma into the one `gcongr with v` branch that used it (saves
  restating a huge hypothesis); `seal Finset.sum in` placed before a FIXED lemma is accepted.
- Worked: `rw [lemma (fun k hk ↦ ?_)]` makes `?_` a side goal after the main goal (tactic blocks in
  rw/grw terms run AFTER the rewrite unifies, so `by` args may depend on kabstract-assigned mvars).
- Worked: `refine (mul_le_mul' le_rfl (fixedLemma (C := 1) u hI (fun t h ↦ ?_) le_rfl)).trans (by simp
  [..])` instead of stating a 250-char `have`; passing `le_rfl` for an autoParam bound `X ≤ B` sets
  B := X; the final simp normalizes it. Goal was `c • ∫⁻` (smul), and `mul_le_mul'` unified fine.
- Worked: implicit Nat index inferred by offset unification (`?j + 4 =?= j + 5`), so `(j := j+1)` can go.
- Worked: `hn.1`/`hn.2` for `n ∈ floorUnipotent a` (a ⊓ of subgroups) instead of `obtain .. : A ∧ B`.
- Worked: dropping the type ascription on `obtain ⟨h4, -, h5⟩ := head_entries_mem_ofSize ...`.
- Worked: `have hc x : <stmt mentioning B *ᵥ x>` (binder type inferred); `have hs β (hβ : β ∈ S) :`.
- Worked: `Place.modulus` -> `modulus` (open Place) even inside `namespace Gauge`.
- Worked: `calc _ ≤ X := .. ; _ = _ := by simp [..]` (last RHS taken from goal).
- Worked: `Set.mem_of_eq_of_mem ?_ (sub_mem_ofSize ..)` then `push_cast; ring` (after `rw [Prod.mk_sub_mk]`).
- volume pow trick: `grw [volume_ofSize_le]; rw [← pow_mul, ← pow_add, mul_comm (j+1), ← add_mul];
  refine pow_le_pow_right₀ Γ.one_le_loss (Nat.mul_le_mul ?_ (by lia))`, so the long card expression
  is never restated.
- Unused non-fixed lemmas (`orbitPoint_floorWeyl_inv_mul`, `lintegral_floorQuadricMeasure_eq`) deleted.
## QuadricPlancherel.lean (4 checks, all used; subtree 505591 -> 482421)
- Fixed (ns New.Floors.Gauge): `floorMassLe_of_chart (hf_inv) (h_chart : ∀ g ∈ boxSet, ∃ Ψ, ∫⁻ in
  vecsOfSize 7 ≤ C ∧ Measurable Ψ ∧ ∀ σ ∈ floorGroup b, f (σ*g) ≤ Ψ (orbitPoint b σ))`,
  `floorMassLe_one(_of_le)`, `correlation_support`, `correlation_plancherel ht h_size hk y hq ξ v₀ hρ`,
  `simpleRootSum_weylRatio_conj`, `partialCorrelation_weylRatio_heisenbergElem`,
  `parseval_heisenbergMeasure_le`. Helper `Lh` = partialCorrelation along heisenbergElem as integral.
- STRATEGY THAT WORKED: check 1 aggressive; check 2 wrap every unverified step in `first | new | orig`
  (put the old helper lemma back for the fallback) so it surely passes; check 3 drop the hedges;
  check 4 a few safe extras. `first` backtracks only on EXCEPTIONS: end alternative 1 with `done`;
  "unsolved goals" inside a nested `by` is logged, not thrown, so `first` will not catch it.
- A failing top-level tactic stops the proof there (later steps go unchecked). Errors inside
  `have h : T := by ..` and `·` bullets are recovered, so later steps still get checked.
- FAILED: dropping `classical` before `simp [indicator, ..]` (simp can no longer rewrite ite conditions).
- FAILED: `have h := measurePreserving_mulVec_orbitPoint b ht` (typeclass instance stuck). FIX:
  `(F := F)` works (Levels lemmas use implicit `F`).
- FAILED: `(e : T).le` inside grw (the ascription is dropped). `(show T from e).le` works.
- Worked: inlining a single-use FourierSqNormLe lemma: `rw [h₀] at hint ⊢; refine
  FourierSqNormLe.map ?_ ... φ hmeas hint hsupp` (extra args apply after the def unfolds).
- Worked: a `by rw [..]` lambda argument whose last rewrite makes the implicit rfl ASSIGN a still-unknown
  mvar (h_phase: `fun v y ↦ by rw [star_mulVec_dotProduct, mulVec_mulVec, mulVec_mulVec,
  F.gram_floorBasis b]` fixes G'), so the long `have` statement can go.
- Worked: `hl.trans_eq ?_` + simp instead of a `have h_fourier : X = ∫..` used only through `rw .. at`;
  `convert lemma (by simpa ..) using 1` instead of a `have h_orbit` + rw; `grw [volume_pow_mul_le,
  volume_pow_mul_le]` (no `(j := ..)`); `exists_factor_orbitPoint b (Φ := fun σ ↦ ..)` with no
  obtain ascription (simp uses the beta-redex hypothesis fine); `obtain .. := Γ.exists_isSolvedIn
  (b := b) (.inr rfl)`; `rw [lintegral_eq_of_dirac_mconv_eq ((heisenbergMeasure_mconv_dirac hr).2.trans
  (..).1.symm)]`; replacing `have h_subst : ∫⁻.. = ∫⁻..` by rewriting the goal directly;
  `interval_cases ε <;> simp [..]` for ε ≤ 1; `(Subgroup.mem_inf.1 hs).2` for pow_mem/mul_mem;
  `let φ w := ..` (binder type inferred); `have h6 v : ..`.
- Keep the type on `let f : (𝔰.BesselIndex → A) → ℂ := (Γ.vecsOfSize ..).indicator ..` (vecsOfSize
  works for any index type, so leaving it out risks a stuck coercion).
## Depth.lean (4 checks: fail, fail, OK, OK; subtree 473.5k -> 472703)
- Fixed (ns New.Floors.PlaceData): `volume_stableProducts_ne_zero_ne_top` (@[simp], ∧), `depth_ne_zero/top`,
  `depth_mul_left (hξ : ξ ∈ partialUnitriangularGroup (a+1))`, `le_depth_iff`, `measurable_depth`,
  `depthWeight_succ/_div_succ/_ne_zero_and_ne_top/_mul_left`, `invDepthWeight_mul_left`;
  (ns New.Floors) `measurable_depthWeight`, `PlaceData.measurable_invDepthWeight`; (ns Gauge, Γ a
  explicit) `floorMassLe_depth_pow`, `floorsConst`, `floorConst`, `closeBelow`,
  `lintegral_mul_invDepthWeight_le`, `exists_lift_of_mem_closeBelow`, `lintegral_depthWeight_le`;
  (3rd section, Γ implicit) `exists_hasMatrixSize_of_isNear`, `hasMatrixSize_sub_one_of_stableProducts`.
- Facts: `F.depth a x y = (volume (F.stableProducts a x y))⁻¹`, so `by simp [depth]` proves depth_ne_zero/top.
  Membership in stableProducts is rcases-able as `⟨w, ⟨h_orth, w', h_congr, h_close⟩, rfl⟩`; IsStable is
  `orth ∧ ∃ ω', CongrBelow ∧ closePairs-membership`; for ω' = ω use `_, fun _ _ ↦ rfl` (no isStable helper).
  `hw.1`/`hw.2` work on commonVectors membership, `hy.1`/`hy.2` on positionsOfSize membership (the
  `.2` is `Γ.HasMatrixSize 1 (levelUnit⁻¹.val • (y.val.val - 1))`, so `hx.2.sub hy.2` works).
- FAILED: dropping the type of `have h_size : sectionPoint a c.val n ∈ ..` (c a `let`), then
  `simp only [Ψ, indicator_of_mem (lemma ..)]` silently did not rewrite the indicator (no syntactic
  match with the let var), giving "Type mismatch" on the next `exact`. Keep ascriptions that mention lets.
- FAILED: `rw [h]` after `obtain ⟨σ, .., rfl⟩` when the goal still binds σ under ∃: do
  `refine ⟨σ, hσ, ?_⟩` first. Also hit the `simpa .. using` next-line indentation parse trap again.
- AVOIDED (likely fails): `rw [funext fun z ↦ lemma]`, because the pattern is a lambda and never
  matches a partial application. Use `rw [show f a = f b from funext fun z ↦ ..]` instead.
- Worked: `refine (eq_or_ne _ 0).elim (fun h ↦ h.trans_le zero_le) fun h ↦ ?_` replaces a
  `by_cases h : <long integral> = 0`. Also: merging single-use helper lemmas into the caller after
  `grw [..]; gcongr` (saves restating the statement); merging two `calc` steps (conv_lhs rw then simp);
  `rw [depth, depth, Subset.antisymm (by simpa using h (x := ξ * x) (inv_mem hξ)) (h hξ)]`;
  `refine ⟨_, (lemma ..).trans ?_, by fun_prop, ..⟩` where the `_` witness Ψ is found by pattern
  unification from the integral; `prod_congr rfl fun a ha ↦ by rw [depth_mul_left (by grind)]`;
  `rw [show <group identity> by group] at hs`; `IsOpen.measure_ne_zero _ (oS.preimage ..) ⟨..⟩`;
  `hc.image (f := fun w : (𝔰.BesselIndex → A) × _ ↦ (x.val.val *ᵥ w.1) (eStar a)) (by fun_prop)`;
  dropping `omit [...] in` before non-fixed helpers (unused instance args are harmless).
- Plan that worked: decls are checked independently, so one-declaration golfs batched in the last
  check can be reverted one by one if they fail.
## Densities.lean (Spanning/Frames; 3 checks: fail, fail, OK -> subtree 466027)
- Sandbox: only `rcx check` runs in Bash (no cat/grep/wc). Use the Read tool for files.
- Fixed (ns New.Floors): defs `PlaceData.{headDensity, pairingNormSq, partialCorrelationProduct,
  formIntegrand, floorForm, formIntegrandL1Norm, formMajorant, HasDeepVector}`, abbrev
  `frameCorrelation d x y = ⟪W x, W (d*y)⟫` (@[simp]), structures `Place.IsBessel` (fields from
  IsBoundedMeasurable: `stronglyMeasurable`, `bounded : ∃ C, ∀ x, ‖W x‖ ≤ C`; `map_unipotent_mul`),
  `PlaceData.IsCut` (`exists_mul_mem_box`), `IsActive`; lemmas `IsCut.isNear_of_ne_zero (hk) (h : W x ≠ 0)
  : F.IsNear j x`, `IsCut.formIntegrandL1Norm_le_formMajorant`, `partialCorrelationProduct_eq Γ hW :
  pcp j W x (weylRatio j p q) (weylElem j p) = formIntegrand j p q W x 1` (function equality),
  `Gauge.isPairingKernel_frameCorrelation Γ hW j p q`, `..._one Γ hk j`, `frameGram_diag_mul (h : x ∈
  partialUnitriangularGroup (b+1) ⊓ floorGroup b) y : ∧`, `integrable_and_integral_succ_eq_mul_floorForm`,
  `Gauge.integral_psi_mul_floorForm_succ`, `floorForm_zero_eq_integral`, `inner_besselOrbitalIntegral`,
  `Gauge.hasMatrixSize_of_ne_zero`, `isCompact_hasMatrixSize`, `enorm_floorForm_le`.
- Big wins: docstrings and comments; deleting a non-fixed unused lemma; merging a non-fixed general
  lemma into its only fixed caller (pass `(φ := fun c ↦ ψ (η * c))` explicitly to the general lemma);
  inlining single-use `have h : T := ..` as `show T by ..`/`from ..` inside `simp only [..]`/`rw [..]`;
  dropping a restated `have h_fubini : <long> := by rwa [..] at this` and using `this` after `rw .. at this`
  directly in the `simp only`; replacing a statement-heavy helper used inside a calc with
  `refine .trans ?_ (lemma (f := ..) ..)` followed by `rw`/`refine` steps.
- FAILED: `have (y) : P y := ..` (anonymous have with binder): "Unknown identifier y". Name it.
- FAILED: `fun_prop [partialCorrelation]` on `AEMeasurable (fun σ ↦ ‖F.partialCorrelation ..‖ₑ) μ`.
  It proves the `Measurable` version. Fix: `rw [← lintegral_mul_const _ (by fun_prop [partialCorrelation])]`
  then `exact lintegral_mono fun σ ↦ (lintegral_const_mul' _ _ enorm_ne_top).le` (only one factor needs
  measurability), instead of `lintegral_lintegral_mul` (it needs AEMeasurable of both factors).
- Worked: `h.1`/`h.2` on `x ∈ H ⊓ K` passed to lemmas with implicit args; `(frameGram_diag_mul hn y).imp
  (congrArg φ) (congrArg φ)` for a let `χ x := φ (..)`, then `(hlr (inv_mem hs) _).2` as a simp lemma;
  term-mode `lintegral_mono fun g ↦ (enorm_integral_le_lintegral_enorm _).trans <| (lintegral_mono fun σ ↦
  enorm_integral_le_lintegral_enorm _).trans (helper ..)` through def-folded lintegrals;
  `⟨hΘ.aestronglyMeasurable, lt_of_le_of_lt (by ..) h_fin.lt_top⟩ : Integrable ..`; `simp only [..,
  floorForm, ← partialCorrelationProduct_eq Γ hW, ..]` (simp rewrites partial applications with extra
  args); `simp only [frameCorrelation, show σ * (u * g) = σ * u * σ⁻¹ * (σ * g) by group,
  hW.map_unipotent_mul _ hmem, ..]` instead of typed `h_left/h_right` haves; `Eq.symm <|
  setLIntegral_eq_of_support_subset fun σ hσ ↦ ..`; `simp [show W (σ*g) = 0 from not_not.1 fun e ↦ ..]`;
  `by_cases hy : W y = 0 <;> simp [hy, h]` with `h : ∀ y, W y ≠ 0 → W (γ⁻¹*y) = 0` from `by_contra!`.
- Avoided: `simp [f, e]` where e is `W ((w*x)⁻¹*y) = 0` (simp first applies `mul_inv_rev` to the subterm).
  Use `simp only [f, e]; simp`. Rewriting with a lemma whose integrability proof uses `conjCLE` won't
  match `conj`: keep a typed `have hi' : Integrable (fun z ↦ conj ..) ..`.
## StandardLevel.lean (Frames; 3 checks used: fail, OK, OK; subtree -> 458372)
- Fixed (ns New.Floors): `vectorOfLastEntry` (def), `form_vectorOfLastEntry`, `continuous_vectorOfLastEntry`,
  abbrevs `PlaceData.congruenceSubgroup`, `IntegralPlace.congruentPairs`, structure `IntegralPlace.IsLatticeData`
  (fields integral_data, volume_le_and_boxSet_closePairs_positions_eq (5-way ∧), exists_isotropic), class
  `IsLargeLatticeData` (zeta_le_and_le_card, psi_add_star, unimodular), `IntegralPlace.exists_isLatticeData`;
  ns IntegralPlace.IsLargeLatticeData: `closePairs_eq`, `two_le_two_div_modulus`, `exists_isCommonBound`,
  def `gauge` (α := 1 ...), `ascConv_mconv_unitaryLevel_coset`, `groupMeasure_boxSet_le`,
  `le_partialGroupMeasure_boxSet`, instance `isHaarMeasure_groupMeasure`.
- CHECKER: `instance` counts as a DEFINITION, compared verbatim (probably elaborated term): I changed its
  proof (dropped obtain type ascriptions) -> "definition instance:... changed". Keep instance bodies
  exactly; comments and docstrings (also in structure fields, and comments inside fixed defs) CAN go.
- A fixed def's body (here `gauge`) references helper lemmas by name: keep those helpers with their names
  (`inv_modulus_pow_le`, `exists_kernel_isDisintegration_coordinateBox_le`, `idealZeta_mul_inv_modulus_pow_le`).
- Moving a helper out of `namespace IntegralPlace` broke `isAdelic.…` (it is `IntegralPlace.isAdelic`):
  write `P.isAdelic.…` instead.
- Worked: inlining 5 single-use helper lemmas (with 300-600 char statements) into one big proof:
  results passed as structure-instance fields (`field := by ...`, `⟨.., ..⟩`), no statement restated.
  Tricks needed: `let B : HyperbolicBasis ι T m := ⟨E, hE, by lia, by rw [show T = V.val from hV.symm, ..]⟩`
  (T a `let`; rw can't see the let body, so rewrite the fvar T itself); `show topEichler hd hl (φ p) ∈ K`
  then `generalize φ p = e at he hz ⊢` before `rw [show e i = e j by simp]` (rw patterns headed by a
  let-fvar never match); `show _ = B.floorQuadricMeasure 𝔰.top` before rewriting in a field goal;
  `filter_upwards [..] with ⟨⟨t, w⟩, a⟩ (ht : IsUnit t)` (typed rintro pattern);
  `obtain ⟨_, .., k, hk : k ∈ F.congruenceSubgroup, rfl⟩ := Set.mem_mul.1 hz` (typed pattern, so
  `inv_mem hk` sees a Subgroup membership, not a Set one).
- Worked: `let φ (p) : X := f p` and `let Φ (p) : T.G := g (φ p)` (binder type inferred);
  `let J := hyperbolicGram (FloorPairs b m) (1 : Matrix ι ι A)`; untyped `have h0 a j := hc a (σ (inr j)) (by simp)`
  used later through defeq (`ext fun a ↦ h0 (inl a)`); `convert sub_mem (add_mem ..) (mul_mem ..) using 1`
  then `simp only [..]; grind [..]` instead of stating a 200-char `h_gap` equation; helper with
  `include h in theorem hJ : IsIntMatrix integers T.splitGram := h.integral_data.1.isIntMatrix`.
- Mass renaming of local hypotheses with Edit replace_all (h_common -> c5 etc.) saved ~400 chars safely;
  first check the names do not occur inside fixed defs/instances (gauge has h_inv, h_dis, h_mass, ...).
## BesselVector.lean (Spanning/Frames; 4 checks: fail, fail, OK 451576, OK 451501)
- CHECKER IS TEXT-BASED. (1) `theorem foo : T where ...` was REJECTED ("statement changed"): the statement is
  read up to the first `:=`. Use `:= { field := .., .. }` instead. (2) `open scoped Classical in` directly followed
  by `def X` (docstring deleted) gave "missing target def:X". Fix that passed: a global `open scoped Classical`
  line, then a blank line, then `def`. For `seal Finset.sum in` I also left a blank line before the theorem; that passed.
- Fixed (ns New.Floors): def `IntegralPlace.extendedBesselChar g z` (dite with Classical), lemmas `_eq (hu : u ∈ besselU)
  (huy : u⁻¹*y ∈ unitaryLevel integers g J) : = ψ (g⁻¹.val * simpleRootSum u)`, `exists_besselU_of_..._ne_zero`,
  `_besselS_mul`, `_mul_of_mem_unitaryLevel`, `continuous_` (fun_prop), `unitaryLevel_le_unitaryLevel_one`; abbrevs
  `PlaceData.IntermediateGroup F` (= ↥Icc K(g) K), `unipotentMass` (∏ floorModulus); defs `massIntegral`,
  `IntermediateGroup.{Cosets, massRatio, besselVector}`; `unipotentMass_ne_zero_and_ne_top` (@[simp]);
  ns IsLargeLatticeData: `box_eq` (= `boxSet_eq` from StandardLevel), `groupMeasure_ne_top (hS : S ≤ K(1))`,
  `isCut_besselVector`, `pairingNormSq_mul_le_massRatio`, `enorm_integral_extendedBesselChar_eq_enorm_mul`,
  `setLIntegral_congruenceSubgroup_integral_sq`, `massRatio_ne_zero_and_ne_top`, `exists_unit_leadingCoord_iff_mem_integers`.
- The instance body uses `Z.le_unitaryLevel_one`, so that non-fixed lemma has to keep its name.
- Gotchas: in `rw [← integral_indicator_const _ hs]` the set must match syntactically. `(e : MeasurableSet {u | ..})`
  does NOT change the inferred type (it stays the preimage form), so use a typed `have`. `have h := lemma hv` with an
  implicit arg left unresolved fails: give the type. `groupMeasure_ne_top Z.le..` in simp args needs `(F := F)`.
  The term `Quotient.eq_mk_iff_out.trans (rightRel_apply.trans mem_subgroupOf)` failed: keep the explicit calc.
- Worked: `rw [foo (by simp)]` (the tactic block runs after the rewrite assigns mvars); `rw [..., dirac_apply_of_mem, mul_one]`
  then `· main` `· exact ⟨..⟩` for the side goal; `rw [PiLp.inner_apply] at h; obtain ⟨c,-,hc⟩ :=
  exists_ne_zero_of_sum_ne_zero h` plus `by simp [IntermediateGroup.besselVector, h0]`; a helper
  `theorem bvg : F.groupMeasure = ascConv heisenbergMeasure (𝔰.ϱ+2) ∗ₘ F.quotientMeasureFrom 0 := F.partialGroupMeasure_zero_eq`;
  `rw [bvg, mconv_apply_eq_lintegral hs, ← lintegral_const_mul' _ _ h]; exact lintegral_congr fun y ↦ (mul_comm _ _).trans (..)`;
  `rw [(integral_mconv hI).trans (integral_integral_swap (hI.comp_measurable measurable_mul))]` (`.trans` supplies
  the expected type for the swap); `exact dite_eq_right fun ⟨v, hv, h⟩ ↦ ..`; `fun_cases f <;> simp [P.norm_psi]`;
  `refine ⟨.mkOfMulEqOne _ _ hu, ..⟩` with `change b⁻¹.val i i * t ∈ _` (defeq to the inverse of the unit).
## FiberMeasures.lean (Spanning/Frames; 4 checks: fail, fail, OK 444670, fail on `open` trim -> restored)
- Fixed (ns New.Floors): defs `Place.normFiberMeasure` (Classical.epsilon of IsDisintegration volume 1),
  `lastEntrySphereIndex π t` (= P.skewUnitMul (↑(π*star π)⁻¹*t*star t - π*star π) _), `lastVectorQuadric T`,
  `middleBasisMatrix 𝔰 π`; lemmas `Place.IsDisintegration.continuous_integral`, `continuous_lastEntrySphereIndex`,
  `isClosedEmbedding_vectorOfLastEntry`, `IntegralPlace.isDisintegration_normFiberMeasure`,
  `IntegralPlace.ae_vectorOfLastEntry_mem_lastVectorQuadric`, `HyperbolicBasis.integral_floorQuadricMeasure_top`.
- My helper names here: `IntegralPlace.fm1` (∃ B, Bᴴ*B = planeSumGram 1 ∧ ∀ b, normFiberMeasure κ b = (volume.prod
  P.skewMeasure).map (B *ᵥ flatChart 1 b ·)), `IntegralPlace.fm2` (ae x* x = δ⁻¹ b), `fm3`..`fm7`. DON'T reuse fm1..fm7
  in later files (name clash). A helper whose explicit args don't fix `A` must live in ns `IntegralPlace`; call it `P.fm1 h`.
- `open Topology` IS NEEDED for `IsClosedEmbedding`: never drop it from `open` lines (cost me the last check).
- `(h : LeftInverse f g).isClosedEmbedding` FAILS (LeftInverse unfolds to a pi, so the dot looks in `Function.`), and the
  explicit `LeftInverse.isClosedEmbedding h ..` has a different arg order. Use a typed `have h : LeftInverse .. := fun x ↦
  by ext i; simp [vectorOfLastEntry]` then `h.isClosedEmbedding (by fun_prop) (by fun_prop)`.
- `comp_apply` is AMBIGUOUS under these opens: write `Function.comp_apply`. `comp_id` is fine.
- Type ascription `(lemma : ι₀ᴴ * _ * ι₀ = T)` failed (HMul instance stuck on `_`): write the matrix out.
- `Classical.epsilon_spec (p := (P.IsDisintegration volume 1 ·)) ⟨_, h⟩` FAILED. Keep a typed `have : ∃ l, ..`, then
  `unfold def` and `exact Classical.epsilon_spec this`. The witness `_` there is fine.
- Worked: inlined a 600-char single-use MeasurePreserving lemma into the main proof as `have h_pres : .. := by`; replaced
  a typed pointwise `have chart_eq (t s w a) : LONG` with `.of_forall fun ⟨t, ⟨s, w⟩, a⟩ ↦ by dsimp only
  [Function.comp_apply, K]; rw [..]; simp [..]` (dsimp reduces the match-lambda and unfolds the let K).
- Worked: `ext (i | ⟨⟩) (j | ⟨⟩) <;> (try by_cases hi : i = k) <;> (try by_cases hj : j = k) <;> simp [.., *]`
  merges 4 bullet simps. Also `ext (a | (k | ⟨⟩) | a) <;> simp [union of lists]`.
- Worked: helper `{c} (hu : P.modulus u = c) : MP f ((c • volume).prod ..) ..` with `subst hu`; the caller passes
  `(by rw [Units.val_neg, (P.modulus_star_and_neg _).2, modulus_inv, Units.coe_star, (P.modulus_star_and_neg _).1])`.
- Worked: `exact .trans (by rw [← hB, ← mulVec_mulVec, ← star_mulVec_dotProduct]) (form_flatChart conjTranspose_one hp)`
  replacing a calc; untyped `filter_upwards [quasiMeasurePreserving_fst.ae (quasiMeasurePreserving_fst.ae P.ae_isUnit)]`;
  `rw [e, ae_map_iff (by fun_prop) (isClosed_eq (by fun_prop) continuous_const).measurableSet]`;
  `refine ⟨fun i hi ↦ ?_, (form_vectorOfLastEntry hN).1.trans ?_⟩` (`.1` of a let-typed statement is fine);
  final integral: `rw [integral_const_mul, ← Complex.real_smul, ← integral_smul_measure, ← h_pres.map_eq,
  integral_map ..]; exact (integral_prod _ h_int).symm`; untyped `obtain ⟨B, hB⟩ := P.exists_hyperbolic_basis h_rank`.
- Worked (continuous_integral): `Complex.continuous_ofReal.comp (((pos φ).sub (by simpa using pos (-φ))).congr fun b ↦
  (integral_eq_lintegral_pos_part_sub_lintegral_neg_part ..).symm)` (higher-order unification finds the neg part).
## Frames/OneFrame.lean (4 checks: fail, fail, OK, OK; 37180 -> 18945 non-ws chars)
- FIXED-STATEMENT CHECK IS SYNTACTIC ABOUT BINDERS: moving a fixed theorem's own binders (`{x : T.G}`,
  `(Γ : Gauge F)`, `{k} {d}`, `{p q} {I} [Fintype I] {W} (Γ Γ')`) into section `variable`s was REJECTED
  ("statement changed"), even with the same order. Keep fixed headers verbatim. Removing docstrings from
  fixed defs and theorems is fine. For NON-fixed lemmas, section variables (`{k d l g y}`) are fine.
- Biggest wins: delete all comments/docstrings/module doc (~40% of this file); give non-fixed helpers
  short names (`Gauge.zCs`, `zWsi`, `PlaceData.IsPairingKernel.zEnorm`); use 1–2 letter hypothesis
  names; inline the general lemma (`pivotL1Norm_sq_le`, u v) into its only (fixed) specialization
  (u := 1); drop a single-use wrapper theorem and call the general lemma at the use sites.
- FAILED: `simp only [eq_1 .., hl]` without `ite_true`/`ite_false`: `if True` was NOT reduced. Keep them.
- FAILED: passing `?_` (or an untyped lambda) for a hypothesis of `Gauge.parseval_heisenbergMeasure_le`.
  Its implicits `b i j` are fixed only by the TYPES of the `h_twist`/`h_centre` arguments, so keep typed
  haves, or a helper lemma whose statement is exactly that hypothesis (`(Γ.zCentre a)`; a ↑a vs l
  mismatch is fine by defeq).
- FAILED: inlining `lintegral_indicator (measurable_mul_const g measurableSet_isNear)`: the preimage
  form doesn't match `{σ | ..}`. Keep the typed `have hs : MeasurableSet {σ : T.G | ..} := ..`.
- Worked: dropped obtain ascriptions on `exists_ne_zero_of_ae ae_floorMeasure_mem h` (h : pivotL1Norm ≠ 0,
  unfolds through the def), on `exists_floorGroup_mul_unipotentBelow`, on `ih 1 (hk.mono ..)`, and on
  `hK.equivariance (one_mem _) hn g y`; `simp [not_imp_comm.1 hk.isNear_of_partialCorrelation_ne_zero hg]`
  (leftover mvar y is abstracted); `rw [ENNReal.le_div_iff_mul_le (.inl (by simp)) (.inl (by simp))]`;
  `conv_rhs => rw [closeMass, lintegral_eq_of_dirac_mconv_eq h]` replacing a `show .. from`;
  `refine ⟨_, inferInstance, hF, ..⟩` (witness from hF); `have hm (l : ℕ) := Γ.measurable_cutSquare hK l`;
  passing `(Γ'.zWs k1)` for a `∀ {l}, j ≤ l → l ≤ ϱ → ..` argument (auto implicit lambda);
  `rw [.., ← lintegral_congr fun g ↦ lintegral_weylRatio_mul (Φ := ..) hj (by fun_prop)]` with no typed
  `have`; `grw [h_cs, hE₁, hE₂]` on the goal before the `calc` (saves restating a long middle term);
  `suffices` with a folded `Γ.cutSquare ..` LHS (then `simp [cutSquare]` at the end);
  `(by rw [Nat.cast_succ, add_one_mul, add_assoc] : _ = _).trans_le (ih (by lia))`.
- Kept: `seal Finset.sum in` before the Parseval lemma; type ascription on `h_mass g'` in the top-floor case.
## StandardLevel.lean (Frames; 3 checks used: fail, OK, OK; subtree -> 458372)
- Fixed (ns New.Floors): `vectorOfLastEntry` (def), `form_vectorOfLastEntry`, `continuous_vectorOfLastEntry`,
  abbrevs `PlaceData.congruenceSubgroup`, `IntegralPlace.congruentPairs`, structure `IntegralPlace.IsLatticeData`
  (fields integral_data, volume_le_and_boxSet_closePairs_positions_eq (5-way ∧), exists_isotropic), class
  `IsLargeLatticeData` (zeta_le_and_le_card, psi_add_star, unimodular), `IntegralPlace.exists_isLatticeData`;
  ns IntegralPlace.IsLargeLatticeData: `closePairs_eq`, `two_le_two_div_modulus`, `exists_isCommonBound`,
  def `gauge` (α := 1 ...), `ascConv_mconv_unitaryLevel_coset`, `groupMeasure_boxSet_le`,
  `le_partialGroupMeasure_boxSet`, instance `isHaarMeasure_groupMeasure`.
- CHECKER: `instance` counts as a DEFINITION, compared verbatim (probably elaborated term): I changed its
  proof (dropped obtain type ascriptions) -> "definition instance:... changed". Keep instance bodies
  exactly; comments and docstrings (also in structure fields, and comments inside fixed defs) CAN go.
- A fixed def's body (here `gauge`) references helper lemmas by name: keep those helpers with their names
  (`inv_modulus_pow_le`, `exists_kernel_isDisintegration_coordinateBox_le`, `idealZeta_mul_inv_modulus_pow_le`).
- Moving a helper out of `namespace IntegralPlace` broke `isAdelic.…` (it is `IntegralPlace.isAdelic`):
  write `P.isAdelic.…` instead.
- Worked: inlining 5 single-use helper lemmas (with 300-600 char statements) into one big proof:
  results passed as structure-instance fields (`field := by ...`, `⟨.., ..⟩`), no statement restated.
  Tricks needed: `let B : HyperbolicBasis ι T m := ⟨E, hE, by lia, by rw [show T = V.val from hV.symm, ..]⟩`
  (T a `let`; rw can't see the let body, so rewrite the fvar T itself); `show topEichler hd hl (φ p) ∈ K`
  then `generalize φ p = e at he hz ⊢` before `rw [show e i = e j by simp]` (rw patterns headed by a
  let-fvar never match); `show _ = B.floorQuadricMeasure 𝔰.top` before rewriting in a field goal;
  `filter_upwards [..] with ⟨⟨t, w⟩, a⟩ (ht : IsUnit t)` (typed rintro pattern);
  `obtain ⟨_, .., k, hk : k ∈ F.congruenceSubgroup, rfl⟩ := Set.mem_mul.1 hz` (typed pattern, so
  `inv_mem hk` sees a Subgroup membership, not a Set one).
- Worked: `let φ (p) : X := f p` and `let Φ (p) : T.G := g (φ p)` (binder type inferred);
  `let J := hyperbolicGram (FloorPairs b m) (1 : Matrix ι ι A)`; untyped `have h0 a j := hc a (σ (inr j)) (by simp)`
  used later through defeq (`ext fun a ↦ h0 (inl a)`); `convert sub_mem (add_mem ..) (mul_mem ..) using 1`
  then `simp only [..]; grind [..]` instead of stating a 200-char `h_gap` equation; helper with
  `include h in theorem hJ : IsIntMatrix integers T.splitGram := h.integral_data.1.isIntMatrix`.
- Mass renaming of local hypotheses with Edit replace_all (h_common -> c5 etc.) saved ~400 chars safely;
  first check the names do not occur inside fixed defs/instances (gauge has h_inv, h_dis, h_mass, ...).

## FiniteDepth.lean (Frames; 4 checks: fail, fail, OK, OK; 27.9k -> 13.2k bytes; subtree -> 432563)
- Fixed (ns New.Floors.IntegralPlace.IsLargeLatticeData, var `[h : IsLargeLatticeData F]`):
  `inv_two_pow_le_groupMeasure`, `exists_unit_mem_stableProducts (a) {z} (y) (h_inner : ⟪Z.besselVector x,
  Z.besselVector z⟫_ℂ ≠ 0) : ∃ c : Aˣ, c.val ∈ integers ∧ c.val ∈ F.stableProducts a x y ∧ volume (..) ≤
  P.modulus c`, `exists_mem_boxSet_hasMatrixSize_of_inner_ne_zero {Γ}` (∃ u ∈ besselU, ∃ v ∈ besselU, u*x ∈ boxSet
  ∧ v*y ∈ boxSet ∧ Γ.HasMatrixSize 2 (g⁻¹ • (vy - ux))), `exists_gauge_of_formMajorant_ne_zero`,
  `mem_positions_of_formMajorant_ne_zero`, `exists_volume_stableProducts_le`. Deleted the unused
  `exists_ideal_depth_eq` and inlined every single-use helper (saves their statements).
- Worked: one helper `fmH (hx : formMajorant .. ≠ 0) : x ∈ F.positions ∧ (j ≤ ϱ → ∀ l ≤ j, prods ∈ integers)`
  shared by two fixed theorems (fixed one := `(fmH Z hx).1`); `namespace New.Floors.IntegralPlace.IsLargeLatticeData`
  merged with the opens and both variable lines; dropped `noncomputable section` (no defs); unqualified `range` in
  `∏ a ∈ range l` despite `open Set Finset`; `h.integral_data.2.2.1` (levelUnit ∈ integers);
  `h.volume_le_and_boxSet_closePairs_positions_eq.2.2.2.2` (positions eq, then `Set.mem_mul.2 ⟨..⟩`);
  `hux.1.isIntMatrix` on a unitaryLevel membership; `(closePairs_eq.le hw).1`; a tactic `calc` with no `change` when
  the goal's LHS is only defeq (`Γ.loss ^ E` vs `(2 / P.modulus α) ^ E`); `simpa [α, div_eq_mul_inv, mul_assoc,
  mul_left_comm] using mul_mem .. hu` (AC normal forms agree when the LAST factor is the same on both sides);
  `fun _ b hb ↦ by ..` as a `⊆`-valued argument; `exact lt_irrefl X <| calc ..`; `choose d d1 d2 d3 using fun i ↦
  lemma ..`; `(⟨B, by simp ..⟩ : HasLeftInv X)` inline; `let X := fromBlocks ..` with no type; the last calc step
  `_ ≤ _ := measure_mono sdiff_sdiff_le`; `hS (e.ge (by simp))` for Set ⊆ vs SetLike membership.
- FAILED: `S ⊆ integers` (A unknown, no coercion): write `⊆ P.integers`. rcases `-` on an ∃ WITNESS also dropped the
  hypothesis that depends on it (`hw` unknown): use `_`. `Γ.modulus_le _ _ (by simpa [..] using` + term on the
  NEXT line → parse error "unexpected token '_'"; write `<| by` and put `simpa .. using term` on one line.
- A lemma that uses section `F` only through `F.stableProducts` leaves F undetermined at `obtain := lem a x y`:
  needs `(F := F)` or a type ascription (I inlined instead).
## Gains.lean (Spanning/Frames; 4 checks: fail, OK, fail, OK; subtree 425k -> 423085)
- Fixed (ns New.Floors): def `PlaceData.deepModulus F x D k a := {y | D ≤ F.depth a y x}.indicator
  fun y ↦ ‖F.partialCorrelation (a+1) k y (y*x)‖ₑ`; `IsPairingKernel.measurable_deepModulus` (@[fun_prop]);
  `PlaceData.formMajorant_zero_eq : F.formMajorant 0 1 1 W x = F.pivotL1Norm 0 (frameCorrelation W 1) 1 x ^ 2`;
  `Gauge.formMajorant_sq_le(_of_floorMassLe/_of_hasDeepVector)`, `formMajorant_zero_sq_le_of_hasDeepVector`,
  `formIntegrandL1Norm_sq_le_of_char/_of_heads`. Everything else in the file was free (dead "main results").
- Big win: two helpers undid each other (`partialCorrelation_mul_eq_integral_sectionPoint` rewrote a
  correlation into a phase integral and `lintegral_section_le` rewrote it back), so both were deleted and
  the Parseval lemma was applied directly. Look for helper chains like this that cancel out.
- Merges that worked: a generic lemma (B, B' abstract) into its only caller by
  `grw [defn, ← lemma]; unfold weightedSquareIntegral; generalize F.weightedSquareSum k x j = B at *`,
  then the old body as is (state `Measurable (..)` by fun_prop BEFORE generalizing). An abstract lemma
  (φ₁ φ₂ B K) into its caller: `refine le_trans (b := <middle>) ?_ (by <closing step>)`, then
  `generalize .. = B at h hB mB ⊢` and paste the body at top level (no reindenting). Use
  `generalize K * c = C at h ⊢` to keep a merged body short. Also `have m : Measurable φ := by fun_prop`
  for let-functions before using fun_prop on composites.
- FAILED: `⟨Set.mem_of_indicator_ne_zero h, ..⟩` where the expected type is `F.IsNear ..` (a def): the
  `?a ∈ ?s` unification took ?s := F.IsNear j by first-order approximation. Fix: `(Set.mem_of_indicator_ne_zero h :)`.
- FAILED: `let d := weylRatio (i+1) p q` (implicit T, 𝔰 not inferable); keep `let d : T.G := ..`.
  `let k := frameCorrelation W d` is fine (W fixes the types).
- Worked: `rw [le_rpow_inv_iff two_pos, ENNReal.rpow_two]` (instead of `(le_rpow_inv_iff two_pos).2 (mod_cast ..)`);
  `grw [sq_lintegral_le (by fun_prop) (by fun_prop) fun σ ↦ h (σ*g), lintegral_const_mul _ (by fun_prop), ..]`
  instead of calc; `(G3 hK h).trans <| (sum_le_sum fun a ha ↦ h a (mem_filter.1 ha).2).trans <| by grw [..]`;
  `grw [h_sum, h_count, mul_pow, h_sq, ← h_const]; exact le_of_eq (by simp only [B]; ring)`
  (ring sees through let vars); `exact le_self_add` up to defeq (weightedSquare vs its unfolding);
  `have ker := Γ.isPairingKernel_frameCorrelation hk j p q` without a type; the `zero` case as
  `by_contra h; obtain ⟨σ, hσ, h⟩ := exists_ne_zero_of_pivotL1Norm_ne_zero h; obtain ⟨a, hla, -⟩ := ..; lia`.
- Helper names `Gauge.G1..G9` did not clash (earlier files used `z..` prefixes).
## Shells.lean (Spanning/Frames; 4/4 checks OK; subtree 419554 -> 419353)
- Fixed (ns New.Floors): def `PlaceData.shellNormalization F W := (∏ l ∈ range 𝔰.ϱ, F.floorModulus l) *
  P.kernelBound ^ (card F.FreeIndex * 𝔰.ϱ) * F.pairingNormSq W`; structure `Gauge.IsShell Γ j p q W S height`
  (fields one_le_height, height_ne_top, exists_cover (𝒢 finset, #𝒢 ≤ 2h^(9n), S ⊆ ⋃ Γ'∈𝒢, Γ'.positionsOfSize,
  Γ'.loss ≤ Γ.loss*h^2), hasDeepVector; use `hS.1..hS.4`); `Gauge.IsShell.setLIntegral_le (hS) (hW) (hj) (hq)
  (h_gain : ∀ x ∈ S, f x^2 ≤ e^2 * wsp) : headDensity * ∫⁻ in S ≤ e * L^(2e6 n³) * h^(1e5 n²) * shellNormalization W`;
  `Gauge.lintegral_le_of_shells` (shells of height 2^i). Free helpers deleted/inlined.
- Removing ALL docstrings (incl. structure field docstrings and the module doc) on fixed decls passed.
- `x ∈ Γ'.positionsOfSize` gives `x ∈ F.positions` via `h.1` (no unfolding needed).
- `lia` proves things like `2400n²(1+1e5n²)+2e6n³ ≤ 3e8n⁴` and `9n+50000n² ≤ 1e5n²` (𝔰.n must unfold to
  something+1), so it is fine to merge several exponent inequalities into one lia goal.
- Worked: inlining a per-piece `have` into grw: `ENNReal.tsum_le_tsum (g := fun _ ↦ B) fun Γ' ↦ by grw [..]; exact
  le_of_eq (by simp only [B, ..]; ring)` (by-block runs after the rewrite unifies ?f). Also `(by simp : ∑' _ : 𝒢, B ≤
  #𝒢 * B)` as a grw rule, and `← pow_le_pow_right₀ Γ.one_le_loss (by lia : a ≤ b)` to rewrite L^b on the RHS
  so no `h_scale` have is needed; finish with `exact le_of_eq (by simp only [B]; ring)` (ring does pow_add).
- Worked: `grw [← setLIntegral_eq_of_support_subset h_cover, lintegral_iUnion_le, ← ENNReal.tsum_mul_left,
  ENNReal.tsum_le_tsum H, ENNReal.tsum_mul_right, (by simp [..] : ∑' i : ℕ, ((2:ℝ≥0∞)^i)⁻¹ ≤ 2), ..]`.
- Worked: `have hS := hS i; generalize (2 : ℝ≥0∞) ^ i = h at hS ⊢` to reuse a generic-height argument inline.
- Worked: `suffices ∃ g ≤ min 1 e, A ∧ B by obtain ⟨g, h1, h2, h3⟩ := this; ..` and `refine ⟨_, le_rfl, ?_, hg⟩`,
  `refine ⟨_, min_le_left _ τ, ?_, ..⟩` (witness from unification); `⟨_, rpow_inv_natCast_pow (by positivity) _⟩`
  for `∃ τ : ℝ≥0∞, τ ^ k = x`.
- TRAP: `rw [← hc]` with `hc : h⁻¹ * h = 1` also rewrites the `1` in `min 1 e`; use
  `conv_lhs => rw [← one_mul (_ * _), ← hc]` (rewrites only the LHS).
- Use `pow_mul τ` (not bare `pow_mul`) in grw: bare forms can match `L ^ (2 * 10^6 * n^3)` first.
## FiniteShells.lean (Spanning/Frames; 4 checks: fail, fail, OK 410808, OK 410477; 47.6k -> ~24k bytes)
- COMMENTS INSIDE A FIXED STATEMENT (`-- ...` lines in a hypothesis) CAN BE DELETED: the statement check passed.
- Fixed (ns New.Floors.IntegralPlace.IsLargeLatticeData): defs `PlaceData.idealShell F J` (x ∈ positions with
  {ε | ε ∈ integers ∧ ∀ i k, ε * (g⁻¹ • (x-1)) i k ∈ integers} = integers.subtype '' J), `PlaceData.dyadicShell F t`
  (⋃ J with cardQuot ≠ 0 ∧ Nat.clog 2 cardQuot = t); `isShell_dyadicShell`, `lintegral_formMajorant_ne_top`,
  `enorm_floorForm_le`, `massIntegral_le_main_add_error`, `modulus_le_half`, `modulus_le_volume_nonunits`.
  Everything else was deleted/inlined; helpers kept: `dI`, `gen`, `shl` (= old lintegral_shells_le, used 3x).
- Useful facts: `exists_ideal_cardQuot_eq c hc : ∃ I, I.cardQuot ≠ 0 ∧ integers.subtype '' I = {x | c⁻¹.val*x ∈ integers}
  ∧ I.cardQuot = (P.modulus c)⁻¹`; `exists_gauge_of_formMajorant_ne_zero Z hj K p q h_ne` can be destructured
  WITHOUT its long ascription: `obtain ⟨α, hα, hs, hp, hq, hg, hcl, hL⟩ := ..` (the inner `let Γ` gets zeta-reduced).
- TRAP: `simp` UNFOLDS `(h.gauge α _ _).loss` (to `2 / modulus α`-ish), so `simp [Gauge.loss_ne_top]` failed; keep a
  `set Γ : Gauge F := h.gauge α hα hs` and `simp [.., Γ.loss_ne_top]` on a goal typed with Γ.
- TRAP: `simpa .. using lemma` normalizes `10 ^ 9` to a literal in the hypothesis but not inside a `let N := 10^9*..`
  in the goal -> mismatch. Fix: state the have with the literal and a fresh `∀ r` (`have hS (r) (hr : ..) : ..`),
  and make the arithmetic helper generic (`have he (N : ℕ) : min 1 Q⁻¹ ^ (t + N) * M * 2 ^ N ≤ ..`; grw finds N).
- Worked: `rw [..] at hS` where hS is `∀ r, .. → ∫⁻ x, f x ≤ ..` (rewrites under the binder, closed subterm).
- Worked: inline single-use `have`s as `fun a ha ↦ by ..` lambdas (expected type from the lemma); `(c := c)` named
  arg to pin an implicit before a `by grw [..]` argument; `(by simp : c.val ∈ {ε | ..})` as an argument;
  `((h.trans he).superset hmem).2 i k` (`.2` works on set-builder membership); `exact ⟨Γ, by simp [he], ..⟩` for
  `S ⊆ _` given `he : S = ∅`; `(PlaceData.enorm_floorForm_le ω).trans (shl ..)` saves the middle term of a calc;
  `rw [show x ^ (t + 12) = x ^ t * (x ^ 2) ^ 6 by ring]` then `grw [..]; exact le_of_eq (by ring)` (ring sees a let E).
- Worked: `have hes : e ≤ s := ENNReal.ofReal_le_ofReal <| by gcongr; calc ..` with e s `set` variables
  (grw cannot rewrite `genIndex η` inside a `set` variable, so prove `e ≤ s` directly).
- Worked: `(by simp [..] : T)` as the first arg of `ne_top_of_le_ne_top` so the later `shl ..` gets its implicit e;
  binders `{α hα hs} (hΓ : Γ = h.gauge α hα hs)` with inferred types in a helper statement.
- Merging calc steps: stop a step at `rw [lintegral_mul_const' _ _ (by simp)]` and continue with `grw [..]` in the
  same step (the integral produced by the rewrite matches a hypothesis made with `lintegral_indicator`).
## FixedLines.lean (Spanning/Frames; 40570 -> 20714 chars; checks: fail, OK, OK, OK)
- Fixed (ns New.Filling): def `chosenPlacesAndConj S` (open scoped Classical), `mem_chosenPlacesAndConj : w ∈ .. ↔ ∃ i s,
  s ∈ S.chosenPlaces i ∧ (w = s ∨ w = star s)`, `volume_integers_diff_intUnits_le (hT : T ⊆ S.chosenPlacesAndConj) :
  2 ≤ ofReal (S.b^9) ∧ volume (P.integers \ P.intUnits) ≤ (ofReal (S.b^9))⁻¹`, abbrev `placeFiber T blk i = {w ∈ T | blk w = i}`,
  defs `evalFiber T blk i : LocProd T →+* LocProd (placeFiber ..)`, `toFibers S T blk : U .. →* ∀ i, U ..`,
  `IsFillingData.exists_intermediateGroup_places` (statement has `-- (a)` `-- (b)` comments; I kept them).
- My helper names here (don't reuse): bq rz icv IsFillingData.{mm,o1,lu,ex,pm} ea fp ee eo cp ta ts mu uc mb.
- `open scoped Classical` + blank line + def worked again (section-scoped inside `section OnePlace ... end OnePlace`).
- POSITIVITY USES HYPOTHESES (`hb : 1000 ≤ S.b` in context): deleting such a `have` broke `positivity`/`gcongr` side goals.
- PARSE GOTCHA: `calc _ = X := by` + newline: the tactic lines must be indented MORE than the column of the `_` after
  `calc ` (column 4 + 5); otherwise "unknown identifier simp" / "expected ':='".
- `Classical.skolem.1 fun w ↦ by ..` failed (type of w unknown → by_cases instance failure). Use a typed
  `have ho (w : X) : ∃ o, .. := by ..` then untyped `obtain ⟨blk, hblk⟩ := Classical.skolem.1 ho` (hblk comes out beta-reduced).
- Worked: untyped `choose P' F' h' using fun i : ι ↦ S.exists_isFillingData (placeFiber T blk i)`; `choose Z hZ hY using
  fun i ↦ (h' i).o1 Sg i d hT (by rintro w rfl j; simp [hblk])` (no restated type; `pm` later unifies `?W i`, `?c i`).
- Worked: `obtain ⟨hB2, hV⟩ := lemma` BEFORE `set B := .. with hB` (the set abbreviates them, so no type ascription is needed);
  `obtain ⟨i, s, hs, rfl | rfl⟩ := .. <;> (try rw [q_star]) <;> rw [S.chosenPlaces_q i _ hs] <;> exact ..` (use `_`, not
  `s`: subst may remove `s`); `have hk : S.toPlaces T k ∈ F.congruenceSubgroup := hk` (from comap membership, by defeq);
  `exact hZ i k hk` in place of an `rfl` lemma rewrite; `refine ⟨U.of IsHermitianUnit.isUnit M ?_, ?_⟩`;
  `refine ⟨fun ⟨k, h⟩ ↦ h ▸ (..).2, fun hy ↦ ?_⟩`; `not_not.1 fun h ↦ hx (lemma h)` replaced `by_contra`;
  last calc step `_ = _ := by simp only [..]; ring` (the RHS comes from the goal).
- Bash `perl -pi`, `cp`, `grep`, and `cmd; cmd` all needed approval. Plain `tr -d ' \n\t' < f | wc -m` (score) and `rcx check` ran.
  For renames, use Edit replace_all on substrings, longest names first (e.g. `h_level` before `h_le`).
## RealPlaceGauge.lean (Spanning/Frames; 4 checks: fail, OK 393116, OK 392445, OK 391982)
- Fixed (ns New.Floors): `abbrev dualColumnGaussian`, `structure RealPlaceSizes 𝔰 ρ s b` (fields rho_eq,
  eight_mul_r_le_rho, k_eq, mul_cube_lt_s, pow_seven_le_k, ten_pow_le_varrho, two_le_b), defs `RealPlaceSizes.complexData`
  (PlaceData), `.haarRatio`, `.gauge (hρ : ρ ≤ L := by rfl) : Gauge hF.complexData`, `lengthAt g y := ‖toLp 2 (g⁻¹.val.val *ᵥ y)‖`,
  `inducedLength`, `realDepth a g g'`; lemmas `RealPlaceSizes.four_le : 4 ≤ ρ`, `.exists_isCommonBound hρ hS x y v`,
  `.haarRatio_ne_zero_and_groupMeasure_eq_smul`, `.stableProducts_eq`, `.depth_eq`, `realDepth_nonneg`; an anonymous instance.
- My helper names here: rpg3..rpg8, rpgA..rpgY (some under `RealPlaceSizes.`). DON'T reuse them in later files.
- Checker: deleting the docstrings of STRUCTURE FIELDS and a `--` comment inside a fixed def body was ACCEPTED. Unclosed
  `namespace`/`noncomputable section` at EOF is OK. `end NS` + `namespace NS` can become an anonymous `section`..`end`.
- calc TRAP: in `calc _ = X := by` + newline tactics, the tactic lines must be indented further than the `_` column.
- FAILED: `hg.1`/`hg.2` for `g ∈ floorUnipotent a` inside rpgC (a simp left goals open); kept the typed `obtain ⟨hf, hu⟩ : A ∧ B := hg`.
- FAILED: inlining `ProbabilityTheory.IdentDistrib` without its type ascription (implicit args mis-inferred). Keep a typed `have`.
- Worked: inlining 3 single-use lemmas (MeasurePreserving, entry-norm bound, sphereDensity integral bound) as `have`s
  or calc steps (`gcongr; simp only [μ]; rw [..]; calc ..`); `simp only [letVar]` unfolds a `let`; untyped
  `obtain ⟨..⟩ := lemma (d := s + 1) (by lia)`; `all_goals` + indented `obtain hz | hp := ..; · simp [← hz]` to share a case
  split; merging the two sides of a symmetric calc into one `simp (disch := fun_prop) only [...]`.
- Worked: `refine (hF.rpgB (q := fun i ↦ P i) a.castSucc (by simp) (ih ..)).insert ..` instead of a 220-char typed `have`
  (a named implicit arg fixes what the ascription used to fix); `rw [← ENNReal.mul_le_mul_iff_left hB0 hB1]; exact h B`
  instead of a typed `have`; `let e := Equiv.ofBijective _ hbj` (untyped); `set d := ..` (untyped).
## RealShells.lean (Spanning/Frames; 4 checks: OK 387196, fail, OK 385460, OK 385355; file ~49k -> ~30k)
- Fixed (ns New.Floors): `structure IsCutBessel F rep ρ s b F₀ f` (extends `IsCutPair b f rep (FullOrCut.select F₀ F)`,
  `RealPlaceSizes 𝔰 ρ s b`; field `irreducible`), defs `positionBall 𝔰 T` (entries of x-1 ≤ T^(99n)), `dyadicShell 𝔰 i`
  (IsLeast {l | entries ≤ 2^l} i), `IsCutBessel.formConst`; lemmas `measurableSet_positionBall`, `IsCutBessel.isCut_complexData
  : hF.complexData.IsCut F`, `.mul_pow_four_le_s : 10^10*n^4 ≤ s`, `.exists_gauge_isHead hF j p q K : ∃ L, ∃ hL : ρ ≤ L,
  (hF.gauge hL).IsHead j p ∧ ..IsHead j q ∧ ∀ R, (∀ l ≤ j, ‖∏p‖ ≤ R ∧ ‖∏q‖ ≤ R) → L^K ≤ ρ^K*(headWeight R K j p*headWeight R K j q)`,
  `.isShell_dyadicShell`, `.formConst_mul_setLIntegral_compl_positionBall_le`, `.lintegral_formMajorant_ne_top`, `.norm_floorForm_le`.
- My helper names here (ns IsCutBessel): mo (z ∈ (hF.gauge hL).ofSize i ↔ ‖z‖ ≤ L^i, Iff.rfl), rsV, rsM, rsW, rsD, rsF, rsO, rsI.
- Deleted a dead free theorem; inlined 8 single-use helpers. Inlining is easy when the helper's hypothesis names equal the
  caller's: `obtain ⟨a, ha, hd⟩ : ∃ a, .. := by <old body>`.
- FAILED (only error of check 2): `fun h ↦ by ...; cases i with ..` then `h a c`: `cases i` reverts+reintroduces every hyp
  depending on i under its ORIGINAL name, so an older `h` (depending on i) shadowed my local `h` ("Function expected").
  Use fresh names for locals that live across `cases`/`induction`.
- Worked: by-blocks inside rw/grw args run AFTER unification: `rw [← ofReal_le_ofReal_iff (by unfold X Y; positivity), ..]`
  replaced a 90-char typed `have`. Also passing typed haves as lambdas into a lemma call: `(fun _ ↦ by simpa [hF.mo] using h1)`,
  `(fun _ c hc ↦ by simpa .. )` for a `⊆` arg, `⟨u, hu, v, hv, hu', hv', by simpa using ..⟩`, `fun a ha ↦ ⟨_, by simpa .. using
  h a ha, by simp ..⟩`. Untyped `grw [(hF.gauge hL).lintegral_le_of_shells ..]` instead of a typed have.
- Worked: hoist a shared prefix above `by_cases!` (`rw [← ofReal_le_ofReal_iff _, ofReal_mul (Nat.cast_nonneg _), ofReal_natCast,
  ofReal_norm, enorm_mul]; grw [enorm_floorForm_le]`), then the zero branch closes by `simp [h0]` (h0 : ∀ x, integrand x = 0),
  the other by `grw [main bound]; refine ofReal_le_ofReal ?_; <inlined numeric lemma body>`.
- Worked: `simp only [IsHead, hF.mo, Units.val_inv_eq_inv_val, norm_inv, pow_one, exists_prop]` under `∃ hL : ρ ≤ L, ..` binders;
  `obtain ⟨h2, h1, hρ⟩ : 2 ≤ L ∧ 1 ≤ L ∧ 0 < ρ := by grind [hF.four_le]`; `obtain ⟨K, hK⟩ := exists_add_of_le hF.pow_seven_le_k` (untyped).
- `lia` proves `𝔰.n ≠ 0` and polynomial bounds like `(11n+1)(99n)+1 ≤ 2400n²` (it sees n = ϱ+1). gcongr closes `1 ≤ a`/`m ≤ k`
  side goals from hypotheses in context, so add such `have`s before inlining a lemma whose args supplied them.
- Calc/let: a calc on explicit `(L^a/τ)` proves a goal stated with `let T := L^a/τ` (defeq unfolds let), but `rw`/linarith don't see
  through lets; NNReal τ in a real calc: write `(τ : ℝ)` once in the first term.
## RealBandLimits.lean (Spanning/Frames; 4 checks, all OK: 379868 -> 379511 -> 379196 -> 379156)
- Fixed: defs `normalizedCellIntegral F p` (`variable (F) in`), `quotientPairing A B x = ∫ y, ⟪A y, B (y*x)⟫ ∂besselQuotMeasure`,
  lemma `exists_hasLocalBounds_of_isCutBessel` (needs `[Nonempty I]` from a `variable` declared AFTER the two defs; else
  the defs pick up the instance and change). Everything else was free.
- My helpers (sorry-free, short): ns IsCutBessel: rbI (⟪F(embedH k*x),F(embedH k*y)⟫=⟪F x,F y⟫), rbN (seal Finset.sum; Gram
  of Ξ = Gram of normalizedOrbitalIntegral σ), rbT, rbD (descent on top floor, generic φ), rbP (ρ ≤ b^(7n)), rbA (r = s+5n+5),
  rbB (‖x‖ ≤ b^(700nr) on positionBall); ns New.Floors: rbS (Cauchy–Schwarz on 𝖴∖G₁), rbM (L² Minkowski), rbX (numeric).
- Biggest win: inlining single-use lemmas whose statements repeat the long hypotheses (h_coeff, h_ball, deg_le) into the
  fixed theorem as `have`s placed before `refine ⟨J, {..}, ..⟩`. Their hypotheses come free. Also inlined one-line term
  lemmas at their call sites (`hF.norm_floorForm_le hi h.unit (fun _ ↦ (norm_wave _).le) fun Γ hp ↦ ...` inside
  `(le_mul_of_one_le_left (norm_nonneg _) hI1).trans (...)`). The expected type reaches the later explicit args.
- Worked: `𝔰.G₁` in place of `(𝔰.middleGram (1 : ℂ)).G` for binders, σ and the `∫ y : G × G` types (it unfolds
  reducibly; simp/rw still match). `obtain ⟨k, k', rfl⟩ := cartan_decomposition hσ hp h` needs no ascription. Typed `have h4 :
  ∀ᵐ ..` inlined as a refine arg `(X.mono Y.ge)`. `(by simp [cellDensity])` worked as a refine arg. A struct instance
  `{ stronglyMeasurable := .., bounded := by .., map_unipotent_mul := fun u hu y ↦ by .. }` replaced a `where` lemma.
  Dropping let/have binder types: `let Φ x := ..`, `let c y := ⟪F y, F (y*x)⟫_ℂ`, `let μ := ..`, `let Γ := hF.gauge (..)`,
  `have hQ x : ..`, `have e d u v : ..`, `(k)` binder in a lemma statement. Merged calc steps: `grw [hS]; exact le_of_eq
  (by ring)`, and one long `rw [..]` chain with a `_ = _` last step.
- Kept: the type ascriptions in `obtain ⟨⟨h0 : hF.haarRatio ≠ 0, ..⟩, hμ : μ = .., -, h2 : ..⟩ :=
  hF.haarRatio_ne_zero_and_groupMeasure_eq_smul` (structure ⟨⟨≠0,≠∞⟩, measure_eq, unfold, ratio_le⟩). Also kept lemmas whose
  proofs use nlinarith or `generalize .. at *` (they are context-sensitive) as separate lemmas.
## TopCorrelation.lean (Spanning/Frames; 3 checks: baseline 379112, OK 376120, OK 375419)
- Do NOT spend a check on the untouched original (the baseline score is not needed). The Bash sandbox
  allows only `rcx check`: no cp/grep/pipes, so there are no backups. Keep each edit small enough to undo by hand.
- Fixed (ns New.Floors): `sum_sum_mul_integral_nonneg`, `lintegral_ofReal_re_sum_sum_mul`,
  `exists_step_function_extension` (compactly supported step extension Φ of a locally constant φ),
  `besselOrbitalIntegral_congr (μ) (h_eq : ∀ y, W y ≠ 0 → W (γ⁻¹*y) = W (γ'⁻¹*y))`, defs
  `PlaceData.scaledOrbitalIntegral Z p l = (headDensity ϱ p 1).toReal • besselOrbitalIntegral groupMeasure
  Z.besselVector (weylElem ϱ p * l⁻¹)`, `PlaceData.unfoldedPairing Z p q l y`, `PlaceData.besselVector_mul_left
  (hk : k ∈ besselH ⊓ congruenceSubgroup)`, `continuous_besselVector`, `continuous_unfoldedPairing` (fun_prop);
  ns IntegralPlace.IsLargeLatticeData: `exists_gauge_isHead p q : ∃ Γ, (∀ᶠ r in nhds p, Γ.IsHead ϱ r) ∧ ..q`,
  `eventually_scaledOrbitalIntegral_mul_eq_self`, `exists_isCompact_scaledOrbitalIntegral_support`,
  `integrable_inner_scaledOrbitalIntegral`, `floorForm_top_eq_integral`.
- Worked: `obtain ⟨Γ, hp, hq⟩ := h.exists_gauge_isHead p q` (no type annotation needed); `exact ⟨gauge (star α*α)
  α_int α_star, hp, hq⟩` instead of an `isHead_iff : .. ↔ .. := Iff.rfl` + simpa (exact checks the defeq);
  `ext ⟨i, j⟩; refine integral_congr_ae ..` with no `besselOrbitalIntegral_apply` rw (it is rfl);
  `by_cases hy : W y = 0 <;> simp [hy, h_zero]`; `(Ne.ne_or_ne 0 h_ne).elim (Γ.hasMatrixSize_of_ne_zero .. hy)
  (..)` for an untyped `have hC`; `Z.le_unitaryLevel_one c.out.property`; `rw [(frameGram_diag_mul (h_le hk) _).2,
  (frameGram_diag_mul (h_le hg) x).1]`; inlining `simp (disch := fun_prop) only [← integral_const_mul,
  ← integral_finsetSum]` at each use instead of keeping a helper lemma; folding a 3-step group calc into
  `rw [show .. = .. by group, (weylElem_mul_left_comm hs).2]; group`; folding a single-use helper lemma into its
  caller's `obtain ⟨_, ⟨u, rfl⟩, hu⟩ : ∃ b, IsUnit b ∧ .. := (dense_of_ae P.ae_isUnit).inter_nhds_nonempty ..`;
  `rw [← show F.quotientMeasureFrom 𝔰.ϱ.succ = F.measureH by simp [descConv]]`; inlining the 4-fold
  `integral_prod_symm _ hΨ, .. hΨ.integral_prod_right ..` chain where Ψ's measure is a `let M₆`.
- Kept typed on purpose (inference was unclear): `have cong_open : IsOpen (F.congruenceSubgroup : Set T.G) :=
  unitaryLevel_open_compact.1` before `.preimage`; `h_step` types whose terms contain `(y, v).1`; `show φ x = 0 from
  by_contra ..` inside rw; the obtain of `exists_ne_zero_of_besselOrbitalIntegral_ne_zero (right_ne_zero_of_smul h)`
  (a later `set y' := ..` needs the exact syntactic term). Not tried: folding `identDistrib_unfoldedPairing` into the caller
  (risk: `fun_prop` measurability with a let-bound φ).
## TopCorrelation.lean (Spanning/Frames; 3 checks: baseline 379112, OK 376120, OK 375419)
- Do NOT spend a check on the untouched original (the baseline score is not needed). The Bash sandbox
  allows only `rcx check`: no cp/grep/pipes, so there are no backups. Keep each edit small enough to undo by hand.
- Fixed (ns New.Floors): `sum_sum_mul_integral_nonneg`, `lintegral_ofReal_re_sum_sum_mul`,
  `exists_step_function_extension` (compactly supported step extension Φ of a locally constant φ),
  `besselOrbitalIntegral_congr (μ) (h_eq : ∀ y, W y ≠ 0 → W (γ⁻¹*y) = W (γ'⁻¹*y))`, defs
  `PlaceData.scaledOrbitalIntegral Z p l = (headDensity ϱ p 1).toReal • besselOrbitalIntegral groupMeasure
  Z.besselVector (weylElem ϱ p * l⁻¹)`, `PlaceData.unfoldedPairing Z p q l y`, `PlaceData.besselVector_mul_left
  (hk : k ∈ besselH ⊓ congruenceSubgroup)`, `continuous_besselVector`, `continuous_unfoldedPairing` (fun_prop);
  ns IntegralPlace.IsLargeLatticeData: `exists_gauge_isHead p q : ∃ Γ, (∀ᶠ r in nhds p, Γ.IsHead ϱ r) ∧ ..q`,
  `eventually_scaledOrbitalIntegral_mul_eq_self`, `exists_isCompact_scaledOrbitalIntegral_support`,
  `integrable_inner_scaledOrbitalIntegral`, `floorForm_top_eq_integral`.
- Worked: `obtain ⟨Γ, hp, hq⟩ := h.exists_gauge_isHead p q` (no type annotation needed); `exact ⟨gauge (star α*α)
  α_int α_star, hp, hq⟩` instead of an `isHead_iff : .. ↔ .. := Iff.rfl` + simpa (exact checks the defeq);
  `ext ⟨i, j⟩; refine integral_congr_ae ..` with no `besselOrbitalIntegral_apply` rw (it is rfl);
  `by_cases hy : W y = 0 <;> simp [hy, h_zero]`; `(Ne.ne_or_ne 0 h_ne).elim (Γ.hasMatrixSize_of_ne_zero .. hy)
  (..)` for an untyped `have hC`; `Z.le_unitaryLevel_one c.out.property`; `rw [(frameGram_diag_mul (h_le hk) _).2,
  (frameGram_diag_mul (h_le hg) x).1]`; inlining `simp (disch := fun_prop) only [← integral_const_mul,
  ← integral_finsetSum]` at each use instead of keeping a helper lemma; folding a 3-step group calc into
  `rw [show .. = .. by group, (weylElem_mul_left_comm hs).2]; group`; folding a single-use helper lemma into its
  caller's `obtain ⟨_, ⟨u, rfl⟩, hu⟩ : ∃ b, IsUnit b ∧ .. := (dense_of_ae P.ae_isUnit).inter_nhds_nonempty ..`;
  `rw [← show F.quotientMeasureFrom 𝔰.ϱ.succ = F.measureH by simp [descConv]]`; inlining the 4-fold
  `integral_prod_symm _ hΨ, .. hΨ.integral_prod_right ..` chain where Ψ's measure is a `let M₆`.
- Kept typed on purpose (inference was unclear): `have cong_open : IsOpen (F.congruenceSubgroup : Set T.G) :=
  unitaryLevel_open_compact.1` before `.preimage`; `h_step` types whose terms contain `(y, v).1`; `show φ x = 0 from
  by_contra ..` inside rw; the obtain of `exists_ne_zero_of_besselOrbitalIntegral_ne_zero (right_ne_zero_of_smul h)`
  (a later `set y' := ..` needs the exact syntactic term). Not tried: folding `identDistrib_unfoldedPairing` into the caller
  (risk: `fun_prop` measurability with a let-bound φ).

## TopFloor.lean (Spanning/Frames; 4 checks: fail, OK 368316, fail, OK 367174 final)
- CHECKER: a fixed def written `open scoped Classical in` + docstring + `def` MUST KEEP ITS DOCSTRING. Without it the
  def is reported "missing target def:..." (failed twice). Other defs' docstrings can go. Keep such a docstring verbatim.
- The build lists ALL errors, and the other declarations still elaborate. So one failed check still checks every other
  edit, except tactics that come after a failing tactic in the same proof (masked). Plan: check 2 conservative, check 3
  a risky batch, check 4 = check 3 with the failed bits put back (verified).
- Fixed (ns New.Floors): defs `PlaceData.fiberPairing Z p q e` (dite ∃ l ∈ floorGroup ϱ, orbitPoint top l = e;
  ∫ k, ⟪SOI Z p (k*choose), SOI Z q (k*choose)⟫ ∂F.measureH), `headSumNormSq Z R ω l`, `lastEntryDensity π Z p q`;
  `headSumNormSq_eq_sum`, `orbitPoint_mem_lastVectorQuadric` (no IntegralPlace binder!); ns IntegralPlace.IsLargeLatticeData:
  `two_le_card`, `sum_headSumNormSq_le_fiberPairing`, `exists_step_function_eqOn_fiberPairing`, `integral_lastEntryDensity`,
  `continuous_lastEntryDensity`, `sum_lastEntryDensity_nonneg`, `sum_lastEntryDensity_nonneg_and_eq_inv_mul_lintegral`.
  My helper names (don't reuse): mib, fpo (fiberPairing at orbitPoint = integral), mvq, hnn, sim, soml, sfn, eso, ffq, ifv, sle.
- Worked: merged two sections into one `variable` block (the TopDensity lemmas bind their own `{F} (Z)`, which shadow).
  A fixed def that mentions N must come BEFORE `variable [IsHermitianUnit (latticeMiddleGram 𝔰 N).splitGram]`, or that
  instance becomes an extra argument. Helpers that must not get `[P : IntegralPlace A]`: put `omit [IntegralPlace A] in`.
- Worked: drop obtain annotations whose source is a plain lemma (`obtain ⟨u, hd, hu⟩ := h.exists_isotropic`,
  `obtain ⟨Φ, Φs, Φu, -, Φe⟩ := exists_step_function_eqOn_fiberPairing Z p q`); `he.1`/`he.2` on `e ∈ lastVectorQuadric T`;
  `obtain ⟨hf, hn⟩ := mvq hl hx` on set membership; `rintro k ⟨-, h, -⟩` on `k ∈ besselH ⊓ F.congruenceSubgroup`
  (congruence = intGL ∧ IsIntMatrix); `rw [fiberPairing, dif_pos h]`; `unfold scaledOrbitalIntegral; congr 1; exact
  besselOrbitalIntegral_congr _ fun y _ ↦ by simp [mul_assoc, besselVector_mul_left Z hk]`; inlining `h_int` as
  `(fun a b ↦ integrable_inner_scaledOrbitalIntegral Z (ω a) (ω b) hl)` into `sum_sum_mul_integral_nonneg (R := R)`;
  `integral_congr_ae ((ae_vectorOfLastEntry_mem_lastVectorQuadric hN h.two_le_card t).mono fun _ ↦ Φe _)` directly as a
  simp-only lemma; `Integrable.congr (..) (..)` written as a function call (not `.congr`) so μ comes from the goal; a
  `(by fun_prop : Continuous fun z ↦ ..)` ascription inside `.comp`; short hypothesis names (pure savings).
- FAILED: `· simp` for the IsEmpty-index case (use `rw [univ_eq_empty, sum_empty, mul_zero]; exact zero_le`);
  `have := F.card_eq; omega` (keep `: Fintype.card 𝔰.κ + 1 = Fintype.card ι + 2 * (m + 1) + 2`);
  `filter_upwards [P.ae_isUnit] with _ ⟨t, rfl⟩` (use `⟨t, ht⟩` + `subst ht`);
  `hC.inter_right (isClosed_of_entries_eq_one mem_floorGroup)` with no expected type (give `IsCompact (C ∩ T.floorGroup 𝔰.ϱ)`).
- Mem-type trap: a `Set`-coerced membership `hl : l ∈ ↑S` is fine as an argument of a lemma that expects `l ∈ S`, but
  `mul_mem hl ..`/`inv_mem hl` need the expected type to be known (fine inside `fpo Z p q (mul_mem hl ..)`). For
  `fun h' ↦ ..` under `indicator_of_notMem`, keep a typed `have ho : g * β θ' ∉ K`.
