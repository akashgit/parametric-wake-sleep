# Library
## New/Spanning/Frames/Lengths.lean (done: 28369 -> ~12790 chars, 4 checks)
Checker / format facts (apply everywhere):
- Docstrings, `/-! -/` module docs, comments: delete freely (statements are compared after elaboration).
  Field docstrings inside fixed `structure`s can go too. `noncomputable section` and trailing `end`s at EOF can be
  dropped (keep explicit `noncomputable def`). Keep `section ... end` when it scopes a shadowing `variable`.
- `local notation "𝔅" => 𝔰.BesselIndex` FAILS in this build ("elaboration function for ..term𝔅 has not been
  implemented") and the statement check then reports "statement changed". Don't use local notation/macros.
- Keep `omit [StarRing A] in` etc. (they change statements). Unused `variable`s can be deleted.
- One failing decl does not hide errors in other decls, but a broken statement hides errors in its proof.
Lemmas in this file (namespace New.Floors / New.Floors.Size), useful for files importing it:
- `mem_ofSize_mono (h : α ∈ S.ofSize i) (hij : i ≤ j := by lia) : α ∈ S.ofSize j` (same for
  `HasMatrixSize.mono`, `mem_vecsOfSize_mono`). Pin the target with `(j := ...)` so the default `by lia` runs with no mvars.
- `sub_mem_ofSize : α∈i → β∈i → α-β ∈ i+1`, `neg_mem_ofSize`, `star_mem_ofSize`, `S.mul_mem_ofSize : x∈i → y∈j → x*y ∈ i+j`,
  `dotProduct_mem_ofSize (hw : ∀ a, v a ≠ 0 → w a ∈ ofSize i) (hv : v ∈ vecsOfSize j) : w ⬝ᵥ v ∈ ofSize (i+j+1)`,
  `HasMatrixSize.mulVec/mul` (size i+j+1), `form_mem_ofSize : star v ⬝ᵥ splitGram *ᵥ w ∈ i+j+3`,
  `hasMatrixSize_splitGram : S.HasMatrixSize 1 T.splitGram`, `S.splitGram_and_inv_mem.2 a n` (inverse entries size 1),
  `det_mem_ofSize`, `CongrBelow.apply_eStar/of_congrBelow/form_eq_left/form_sub_form/sub_smul/mulVec`.
- `level (inl b)` is defeq to `↑b`, `level (inr (inl m))` defeq to `𝔰.ϱ`; pass such hyps directly (no simpa).
Tactic patterns that worked:
- `convert mem_ofSize_mono (j := N) (term) using 1` then `simp only [...]; ring`: avoids restating a long `have h : lhs = rhs`.
- Term-mode `Finset.sum_congr rfl fun k _ ↦ by ...` closes `dotProduct` goals directly (unifier unfolds it);
  for `(M *ᵥ v) k` goals first `simp only [Matrix.mulVec, dotProduct]` (else non-beta redexes break `rw`).
- Disjunction helper `l ≤ level k ∨ ∃ b, b.val < l ∧ k = inl b`, consumed with `obtain hk | ⟨b, hb, rfl⟩ := ...`,
  beats an `∃`-helper plus `le_or_gt` at each use.
- Inline single-use or two-use helpers when the inlined form is shorter. `simp [...] <;> lia` is safe if simp may close the goal.
- `obtain ⟨h1,h2,h3⟩ := oppositeIndex_involutive_and_floorOf_level k` works without a type ascription;
  `simp only [weylRatio, weylElem, weylOn]` once upfront, then `simp [mul_apply, ...]` in the branches.
## New/Spanning/Frames/Lengths.lean (done: 28369 -> ~12790 chars, 4 checks)
Checker / format facts (apply everywhere):
- Docstrings, `/-! -/` module docs, comments: delete freely (statements are compared after elaboration).
  Field docstrings inside fixed `structure`s can go too. `noncomputable section` and trailing `end`s at EOF can be
  dropped (keep explicit `noncomputable def`). Keep `section ... end` when it scopes a shadowing `variable`.
- `local notation "𝔅" => 𝔰.BesselIndex` FAILS in this build ("elaboration function for ..term𝔅 has not been
  implemented") and the statement check then reports "statement changed". Don't use local notation/macros.
- Keep `omit [StarRing A] in` etc. (they change statements). Unused `variable`s can be deleted.
- One failing decl does not hide errors in other decls, but a broken statement hides errors in its proof.
Lemmas in this file (namespace New.Floors / New.Floors.Size), useful for files importing it:
- `mem_ofSize_mono (h : α ∈ S.ofSize i) (hij : i ≤ j := by lia) : α ∈ S.ofSize j` (same for
  `HasMatrixSize.mono`, `mem_vecsOfSize_mono`). Pin the target with `(j := ...)` so the default `by lia` runs with no mvars.
- `sub_mem_ofSize : α∈i → β∈i → α-β ∈ i+1`, `neg_mem_ofSize`, `star_mem_ofSize`, `S.mul_mem_ofSize : x∈i → y∈j → x*y ∈ i+j`,
  `dotProduct_mem_ofSize (hw : ∀ a, v a ≠ 0 → w a ∈ ofSize i) (hv : v ∈ vecsOfSize j) : w ⬝ᵥ v ∈ ofSize (i+j+1)`,
  `HasMatrixSize.mulVec/mul` (size i+j+1), `form_mem_ofSize : star v ⬝ᵥ splitGram *ᵥ w ∈ i+j+3`,
  `hasMatrixSize_splitGram : S.HasMatrixSize 1 T.splitGram`, `S.splitGram_and_inv_mem.2 a n` (inverse entries size 1),
  `det_mem_ofSize`, `CongrBelow.apply_eStar/of_congrBelow/form_eq_left/form_sub_form/sub_smul/mulVec`.
- `level (inl b)` is defeq to `↑b`, `level (inr (inl m))` defeq to `𝔰.ϱ`; pass such hyps directly (no simpa).
Tactic patterns that worked:
- `convert mem_ofSize_mono (j := N) (term) using 1` then `simp only [...]; ring`: avoids restating a long `have h : lhs = rhs`.
- Term-mode `Finset.sum_congr rfl fun k _ ↦ by ...` closes `dotProduct` goals directly (unifier unfolds it);
  for `(M *ᵥ v) k` goals first `simp only [Matrix.mulVec, dotProduct]` (else non-beta redexes break `rw`).
- Disjunction helper `l ≤ level k ∨ ∃ b, b.val < l ∧ k = inl b`, consumed with `obtain hk | ⟨b, hb, rfl⟩ := ...`,
  beats an `∃`-helper plus `le_or_gt` at each use.
- Inline single-use or two-use helpers when the inlined form is shorter. `simp [...] <;> lia` is safe if simp may close the goal.
- `obtain ⟨h1,h2,h3⟩ := oppositeIndex_involutive_and_floorOf_level k` works without a type ascription;
  `simp only [weylRatio, weylElem, weylOn]` once upfront, then `simp [mul_apply, ...]` in the branches.

## New/Spanning/Frames/Levels.lean (done: 40772 -> 21225 chars, 4 checks)
Checker facts learned:
- **Fixed `instance`s (incl. anonymous `instance::`) are compared VERBATIM like defs: keep the body text
  exactly (I kept even the inner `-- comment`).** Changing `fun_cases f; all_goals infer_instance` to `<;>`
  got "definition instance:: changed". Docstrings before defs/instances can still be deleted.
- Removing unused `variable`s ({ν ρ} [SFinite ν], {s}, {S}, (b)) that fixed statements rebind anyway is safe;
  keep the order of the remaining variables. Non-fixed lemmas: drop `omit ... in` and `{F : ...}` rebinding
  (use the `variable {F}`), and rename to short names (`lvA`...; avoid `L1`, that is `MeasureTheory.L1`).
Golfs that compiled here:
- Delete trivial wrapper lemmas (`F.field.1`/`.2`) and use the structure field directly, even in `simp [F.f.2]`.
- `obtain ⟨h1, h2⟩ := hs` for `hs : s ∈ H ⊓ K` (subgroups). Drop the type ascription on
  `obtain ⟨γ, hγ, ν, hν, rfl⟩ := exists_..._mul_... h`.
- `calc _ = X := term_or_by` (the first `_` is taken from the goal), also with term proofs that contain `by`.
- Inline a single-use helper lemma as a `(by ...)` argument when all its mvars are fixed by unifying the
  later arguments (e.g. the `hE` of `IsDisintegration.map` inside `.unique`).
- `hμ ▸ lintegral_congr_of_ae_imp ...` instead of `rw [← hμ]; exact`. `lt_or_ge`/`lt_trichotomy` with no ascription.
- `linear_combination c * Ring.inverse_mul_cancel _ t.isUnit.star` (proof term inline, no `have`).
- Replace `calc` + `avg` let in a proof: `rw [lintegral_mconv_dirac, h_split, lintegral_mconv_symm hf,
  lintegral_mconv_symm (by fun_prop)]; simp only [mul_assoc]; exact lemma_about_avg` (rewrite the specific-`f`
  occurrence FIRST so the `(by fun_prop)` version cannot match the wrong side).
Failed: passing `(by rw [groupMeasure, ...])` as the `h_factor` argument of `lintegral_mul_left_eq_of_factor`
  ("failed to rewrite using equation theorems for groupMeasure"). Keep an explicit `have` with the stated type
  when the tactic needs a concrete goal shape.
## New/Spanning/Frames/Levels.lean (done: 40772 -> 21225 chars, 4 checks)
Checker facts learned:
- **Fixed `instance`s (incl. anonymous `instance::`) are compared VERBATIM like defs: keep the body text
  exactly (I kept even the inner `-- comment`).** Changing `fun_cases f; all_goals infer_instance` to `<;>`
  got "definition instance:: changed". Docstrings before defs/instances can still be deleted.
- Removing unused `variable`s ({ν ρ} [SFinite ν], {s}, {S}, (b)) that fixed statements rebind anyway is safe;
  keep the order of the remaining variables. Non-fixed lemmas: drop `omit ... in` and `{F : ...}` rebinding
  (use the `variable {F}`), and rename to short names (`lvA`...; avoid `L1`, that is `MeasureTheory.L1`).
Golfs that compiled here:
- Delete trivial wrapper lemmas (`F.field.1`/`.2`) and use the structure field directly, even in `simp [F.f.2]`.
- `obtain ⟨h1, h2⟩ := hs` for `hs : s ∈ H ⊓ K` (subgroups). Drop the type ascription on
  `obtain ⟨γ, hγ, ν, hν, rfl⟩ := exists_..._mul_... h`.
- `calc _ = X := term_or_by` (the first `_` is taken from the goal), also with term proofs that contain `by`.
- Inline a single-use helper lemma as a `(by ...)` argument when all its mvars are fixed by unifying the
  later arguments (e.g. the `hE` of `IsDisintegration.map` inside `.unique`).
- `hμ ▸ lintegral_congr_of_ae_imp ...` instead of `rw [← hμ]; exact`. `lt_or_ge`/`lt_trichotomy` with no ascription.
- `linear_combination c * Ring.inverse_mul_cancel _ t.isUnit.star` (proof term inline, no `have`).
- Replace `calc` + `avg` let in a proof: `rw [lintegral_mconv_dirac, h_split, lintegral_mconv_symm hf,
  lintegral_mconv_symm (by fun_prop)]; simp only [mul_assoc]; exact lemma_about_avg` (rewrite the specific-`f`
  occurrence FIRST so the `(by fun_prop)` version cannot match the wrong side).
Failed: passing `(by rw [groupMeasure, ...])` as the `h_factor` argument of `lintegral_mul_left_eq_of_factor`
  ("failed to rewrite using equation theorems for groupMeasure"). Keep an explicit `have` with the stated type
  when the tactic needs a concrete goal shape.

## New/Spanning/Frames/TwoGauges.lean (done: ~24k -> ~12.5k chars, 4 checks, 1st check passed)
Fixed decls (namespace New.Floors.Size): `leadingMinor_mem_ofSize`, `GaugesDifferLe.of_succ / .on_whole_space_of_hasShortDual
  / .hasMatrixSize_sub_one`, `head_products_mem_ofSize`, `dual_mem_vecsOfSize`, `head_entries_mem_ofSize`, `hasMatrixSize_of_isHead`.
  Non-fixed helpers (head_prod_mul_dual, hasMatrixSize_weylElem_inv, hasMatrixSize_inv_of_mem_unipotentBelow) were inlined
  as `have`s into their only user: this saves the binder lists.
What compiled:
- `obtain ⟨f, hf, fl⟩ := hg` on def-wrapped ∃ (`InducedLengthLe`, `HasShortDual`, `AgreesModulo`, nested too) with NO
  type ascription (rcases unfolds defs with whnfD). Also `intro i ω hω hl` on a `GaugesDifferLe` goal.
- `convert big_term using 1` then `simp only [e, mulVec_add, mulVec_sub, mulVec_smul]; module`: replaces a stated
  `have h_terms : lhs = rhs`. Pin the outer size with `mem_vecsOfSize_mono (j := goalSize)`; inner `_mono` default `by lia` is fine.
- `convert ih ... using 1 <;> ring` for an index like `t + k*(j+1)` vs `t + k + k*j` (goal on a fixed predicate).
- `rw [← show ξ⁻¹ * x * ξ' = γ by simp [mul_assoc], lemma hξ hξ' _ hj]`: rewrite γ into a shape the lemma's LHS matches.
- A `let X := (...: T.G).val.val` in context unifies with `↑↑(...)` in goals (rw/kabstract unfolds let fvars).
- `choose h1 h2 h3 using fun a ↦ lemma (a := a) args...` (partial application; leave the last explicit arg out).
- Passing lambdas/`by` blocks directly as args of `GaugesDifferLe.on_whole_space_of_hasShortDual` works when the `have`
  carries the full expected type (that type fixes r, g, g', c early).
- `have hS := HasMatrixSize.one.sub h'; rw [sub_sub_cancel] at hS` (no need to restate the size).
- `exI (l := d) (by lia) m` (Lengths: `l ≤ level k ∨ ∃ b, b.val < l ∧ k = inl b`) replaced a 3-case `obtain e | (e | e) := m`.
- `g.val.val` is the same term as `(g : Matrix _ _ A)`: use it in non-fixed `have` types (shorter).
Failed: changing `have : 1 *ᵥ e_k - s *ᵥ e_k ∈ ...` to the transposed form `e_k - sᵀ k ∈ ...` broke a later
  `by simpa using this` ("Type mismatch after simplification"). simp normal forms of mulVec/transpose differ, so keep the
  form that matches the goal's shape.
## New/Spanning/Frames/TwoGauges.lean (done: ~24k -> ~12.5k chars, 4 checks, 1st check passed)
Fixed decls (namespace New.Floors.Size): `leadingMinor_mem_ofSize`, `GaugesDifferLe.of_succ / .on_whole_space_of_hasShortDual
  / .hasMatrixSize_sub_one`, `head_products_mem_ofSize`, `dual_mem_vecsOfSize`, `head_entries_mem_ofSize`, `hasMatrixSize_of_isHead`.
  Non-fixed helpers (head_prod_mul_dual, hasMatrixSize_weylElem_inv, hasMatrixSize_inv_of_mem_unipotentBelow) were inlined
  as `have`s into their only user: this saves the binder lists.
What compiled:
- `obtain ⟨f, hf, fl⟩ := hg` on def-wrapped ∃ (`InducedLengthLe`, `HasShortDual`, `AgreesModulo`, nested too) with NO
  type ascription (rcases unfolds defs with whnfD). Also `intro i ω hω hl` on a `GaugesDifferLe` goal.
- `convert big_term using 1` then `simp only [e, mulVec_add, mulVec_sub, mulVec_smul]; module`: replaces a stated
  `have h_terms : lhs = rhs`. Pin the outer size with `mem_vecsOfSize_mono (j := goalSize)`; inner `_mono` default `by lia` is fine.
- `convert ih ... using 1 <;> ring` for an index like `t + k*(j+1)` vs `t + k + k*j` (goal on a fixed predicate).
- `rw [← show ξ⁻¹ * x * ξ' = γ by simp [mul_assoc], lemma hξ hξ' _ hj]`: rewrite γ into a shape the lemma's LHS matches.
- A `let X := (...: T.G).val.val` in context unifies with `↑↑(...)` in goals (rw/kabstract unfolds let fvars).
- `choose h1 h2 h3 using fun a ↦ lemma (a := a) args...` (partial application; leave the last explicit arg out).
- Passing lambdas/`by` blocks directly as args of `GaugesDifferLe.on_whole_space_of_hasShortDual` works when the `have`
  carries the full expected type (that type fixes r, g, g', c early).
- `have hS := HasMatrixSize.one.sub h'; rw [sub_sub_cancel] at hS` (no need to restate the size).
- `exI (l := d) (by lia) m` (Lengths: `l ≤ level k ∨ ∃ b, b.val < l ∧ k = inl b`) replaced a 3-case `obtain e | (e | e) := m`.
- `g.val.val` is the same term as `(g : Matrix _ _ A)`: use it in non-fixed `have` types (shorter).
Failed: changing `have : 1 *ᵥ e_k - s *ᵥ e_k ∈ ...` to the transposed form `e_k - sᵀ k ∈ ...` broke a later
  `by simpa using this` ("Type mismatch after simplification"). simp normal forms of mulVec/transpose differ, so keep the
  form that matches the goal's shape.

## New/Spanning/Frames/Correlations.lean (done: subtree 491547 after 1st pass -> 491126; 4 checks; 1st passed)
STATEMENT CHECKER FACTS (important, verified):
- Renaming a *type variable* in `variable` (`{R ι : Type}` -> `{A ι : Type}`) is OK: I merged two `variable` blocks
  that differed only in that name (and in variable order, but the order of *used* vars stayed the same). Saved ~340 chars.
- Renaming *explicit hypothesis* names of fixed theorems (`h_near` -> `h`, `h_congr` -> `hc`) => "statement changed".
  NEVER rename hypothesis binders of fixed theorems. Local names in proofs are free.
- Inline non-fixed helpers; if a helper needs fewer instances than the section has, give it its own binders
  (`lemma oe {A : Type} [CommRing A] ...`) instead of `omit [...] in` (otherwise it picks up instance vars the user omitted).
Fixed lemmas (ns New.Floors): `PlaceData.isNear_mul_iff (hξ : ξ ∈ partialUnitriangularGroup j) : F.IsNear j (ξ*g) ↔ F.IsNear j g`
  [simp]; `IsNear.anti (h_near) (hji : j ≤ i)`; `IsNear.of_floorGroup_mul (h_near : IsNear i (x*g)) (hx : x ∈ floorGroup j)
  (hji := by first|rfl|lia) : IsNear j g`; `measurableSet_isNear`; `quotientMeasureFrom_isNear_le`; `Gauge.isBalanced_of_isNear`;
  `Gauge.orbitPoint_mem_vecsOfSize`; `Gauge.one_le_loss` [simp]; `IsPairingKernel.{mono, partialCorrelation_eq_integral_floorMeasure,
  integrable_partialCorrelation_succ, enorm_partialCorrelation_le, partialCorrelation_mul_left}`, `stronglyMeasurable_partialCorrelation` [fun_prop].
What compiled:
- Term-mode `let ⟨ξ, hξ, h⟩ := h_near; ...` and `fun ⟨η, hη, h⟩ ↦ ...` on def-wrapped ∃ (`IsNear`); `⟨_, _, _⟩` for an `IsNear` goal.
- `hs.1`/`hs.2` for `hs : s ∈ H ⊓ K` (Subgroup inf).
- `rw [lemma]` WITHOUT its explicit `MeasurableSet s` argument: it becomes a side goal (avoids restating the set in a `have`).
- Replacing a 4-step calc: `rw [← setLIntegral_eq_of_support_subset (s := S)]` -> `refine le_trans (lintegral_mono fun σ ↦ ih ..) ?_`
  (use `le_trans`, not `(..).trans`: `.trans` elaborates the receiver with no expected type) -> `rw [setLIntegral_const, pow_succ]; gcongr; simpa using ..`.
- Fubini: `rw [def, eq_succ_mconv, integral_mconv h, integral_integral_swap]` and then `· exact h.comp_measurable measurable_mul` as the side goal.
  (If you pass the integrability to `integral_integral_swap` directly, the HO unification `uncurry ?f` likely fails.)
- `h_eq ▸ enorm_integral_le_lintegral_enorm _`; `have := hk.measurable; .integral_prod_right (by fun_prop)` (term mode).
- `convert (hClosed.mul_right_of_isCompact hK).measurableSet using 1; ext g; exact ⟨fun ⟨..⟩ ↦ .., by rintro ⟨ξ, hξ, x, hx, rfl⟩; ..⟩`
  (no `open Pointwise` needed when the set product comes from the lemma).
- Merging two `simpa`s (simplify a law with `[h_conj]`, then unfold with `[def, descConv, hf]`) into one simpa with the union of the simp sets.
- `have hc (k) : ...` with an untyped binder when the type is fixed by later use.
- `rw [show X = Y by tac] at h` beats `have : X = Y := ..; rw [this] at h`.
- Budget plan that worked: check 1 = big safe rewrite; checks 2–3 = riskier batches; keep the last check for reverting failures only.
## New/Spanning/Frames/QuadricVolumes.lean (done: 36k-byte file, passed on check 4; subtree 488013)
- Bash is mostly DENIED here (no python/sed/cat); only `./rcx check`, `wc`, `ls` ran. Edit by hand with Write/Edit.
- **`Function.Injective` -> `Injective` in a fixed statement => "statement changed"** (even with `open Function`).
  Keep qualified names in fixed statements exactly as written. (It was fine inside proofs.)
- Short helper names can clash with existing decls: `sk` gave "Function expected at sk". Use names like `qvS`/`qvH`.
- `(fun i k ↦ by ... : Γ.HasMatrixSize 1 M).mul ...` FAILS ("Function.mul": the ascription unfolds the def). Use a `have`.
- `mem_vecsOfSize_mono (j := j + 4) (hM.mulVec h)` + `rw [mulVec_mulVec, gram_floorBasis] at hp` worked (saves restating a type).
- Inlining `have h_box : (n*ν)⁻¹ * (n*ν*y) ∈ F.boxSet := by rwa [inv_mul_cancel_left]` as a `by` arg of
  `head_entries_mem_ofSize` FAILED (rewrite pattern not found: the expected type has a different shape). Keep that `have`.
- Worked: `obtain ⟨h1, h2⟩ := hn` for `hn : n ∈ floorUnipotent a` (no ascription); `exact ⟨volume, .., fun blk h j ↦
  lemma .. (by grw [..])⟩` in place of refine + have; `exact ⟨quadricMeasure .. _, rfl, fun .. ↦ lemma (by simp ..) .. (by ..) _⟩`;
  `grw [volume_ofSize_le]; exact le_trans (le_of_eq (by ring)) (pow_le_pow_right₀ Γ.one_le_loss (Nat.mul_le_mul h (by lia : j+1 ≤ j+2)))`
  in place of `set d` + 3-step calc (ring treats ℕ subtraction as an atom); `rw [.., show X = Y by tac]` in place of `have`;
  `lemma (S := S) (j := j) u fun β hβ β' hβ' ↦ by simpa ..` inside `grw [← ..]` (pin implicits so the `by` has no mvars);
  `one_apply_ne (fun h ↦ by simp [h] at hk : k ≠ eStar a)` inside rw (the ascription is needed);
  inlining a small `Size.*` helper into its only caller (by_cases on `a.val ≤ BesselIndex.level k`).
- Unused non-fixed lemmas (e.g. `PlaceData.lintegral_floorQuadricMeasure_eq`, `orbitPoint_floorWeyl_inv_mul`) deleted with no problem.
## New/Spanning/Frames/QuadricPlancherel.lean (done: passed checks 2 and 4; subtree 485432)
- Bash: only `./rcx check` works (cp/cat denied, even inside the workdir). No backups, so keep the last passing text in mind.
- A `·` bullet that fails is admitted and the rest is still checked. Every decl with no error is verified. On the last check
  you can be bolder: if it fails, fall back to the last passing body for each decl that had an error.
- **`(e : T).le` does NOT give type T**: the ascription leaves e's own type (e.g. `ite .. = 0`), so a later grw/HO unification
  sees the unfolded form. Use `(show T from e).le` (worked) or a `have`.
- `let f := s.indicator fun w ↦ f₀ (t⁻¹ *ᵥ w)` FAILED (coercion T.G→Matrix not inserted without the let's type). Keep `let f : (B → A) → ℂ := ..`.
  Fine without types: `let φ w : ℂ := ψ (.. T.splitGram *ᵥ w) * f w`, `let N v : T.G := .. heisenbergElem a v ..`,
  `have H (v) : .. N v ..`, `have hp (v y) : .. F.floorBasis b *ᵥ v ..`, `(t)` binder in a non-fixed lemma whose statement has
  `P.heisenbergElem a t` before `t.1`, `let Φ := {z | F.IsNear (b+1) z}.indicator f`, `set s := σ * .. with he`.
- With a lemma like `Γ.exists_isSolvedIn (.inr rfl)`, pin `(b := b)`: `rfl` alone does not fix the implicit floor index.
- Dropping restating ascriptions on `obtain` worked: `exists_floorGroup_mul_floorUnipotent ht₀` (gives `∃ t ∈ floorGroup (a+1),
  ∃ r ∈ floorUnipotent a, t₀ = t * r`), `exists_ne_zero_of_ae ae_mem_floorUnipotent h` (gives `∃ n ∈ floorUnipotent a, Φ n ≠ 0`),
  `conj_mem_floorUnipotent (heisenbergElem_mem_floorUnipotent a t) σ hσ`.
- `h_subst` (a restated integral) replaced by `rw [lintegral_eq_of_dirac_mconv_eq ((heisenbergMeasure_mconv_dirac hr).2.trans
  (heisenbergMeasure_mconv_dirac (mul_mem hr hn₀)).1.symm), lintegral_eq_of_dirac_mconv_eq (dirac_mconv_heisenbergMeasure_comm ht)]`
  on the main goal (direction: `∫⁻ f x = ∫⁻ f (g*x*g')`).
- A 4-step calc became one term: `(eq).symm.trans_le <| le_trans (lintegral_le_of_ae_imp ae h) <| (mp.lintegral_comp hm).trans_le <| ..`.
- Inlined into args as `by` blocks (the expected type is known by the time they run): the `unipotentBelow` membership arg of
  `correlation_plancherel` (`by simpa [mul_assoc] using mul_mem (Subgroup.mem_inf.1 hr).2 hq`), `h_near` of
  `orbitPoint_mem_vecsOfSize`, and the `floorUnipotent` membership arg of `hΦ`. Kept: restated `h_fourier`/`h_law` statements
  (`congr n` depth is unpredictable), and the `obtain ⟨f₀,..⟩ : ∃ f₀, .. :=` ascription (to unfold the let κ).
- Fixed lemmas here (ns New.Floors.Gauge): `floorMassLe_of_chart`, `floorMassLe_one(_of_le)`, `correlation_support`,
  `correlation_plancherel`, `simpleRootSum_weylRatio_conj`, `partialCorrelation_weylRatio_heisenbergElem`, `parseval_heisenbergMeasure_le`.
## New/Spanning/Frames/Depth.lean (done: 60k file; checks 3+4 passed; subtree 476186)
- Workflow that worked: Write the file in chunks (Write part 1 ending in a `-- PART2` marker, then Edit the marker away).
  Check 1 = strip all docstrings/comments + moderate inlining (only 1 error). Fixed defs/abbrevs with their docstrings
  removed passed (docstrings are not part of "verbatim").
- Huge cheap win: **rename non-fixed helpers to 3-char names** (`dqO`, `dqS`...; Edit with replace_all) and give locals short
  names (`h_close`→`hl`). No clashes with a `dq` prefix.
- **Merging two `variable` sections** worked: I added `{p : ℕ → Aˣ}` / `{Γ : Gauge F}` to the first section's `variable`
  at the right positions (the binder order of the used vars is unchanged) and moved the third section's
  `namespace Gauge ... end Gauge` into it. Unused variables are not added to earlier lemmas.
- `omit [..] in` lines on helpers can just be deleted (the extra instance args are harmless).
- **Merging a single-use lemma L into its caller**: if the caller ends with `grw [.., L ..]` on `X * ∫.. ≤ X * C`, write
  `rw/grw [..]; gcongr` and then paste L's body (substituting args, e.g. `y`→`τ * y`). Worked twice.
- Inlining a fixed-lemma helper together with its `seal Finset.sum in` (the seal now sits on the fixed lemma): OK.
- Inlined `IsShortFrom.isStable` as the anonymous constructor `⟨h_orth, _, .refl _ _, by simpa .. using h⟩` (OK even with
  `x ∈ {ω | IsStable ..}` as the expected type). `obtain ⟨..⟩ := h` works on def-wrapped ∃ (`IsNear`, `closeBelow`
  membership, `stableProducts` membership), so the `obtain .. : ∃ .. :=` ascriptions can go.
- `refine (eq_or_ne _ 0).elim (fun h ↦ h.trans_le zero_le) fun h ↦ ?_` replaces `by_cases h : <long integral> = 0`.
- `rw [← (lemma hn).1, ..]` in place of `have h_right_inv := (lemma hn).1`; `calc _ = .. := by conv_lhs => ..` and
  `_ ≤ _ := term` steps are fine.
- FAILED: `simp only [Ψ, indicator_of_mem (lemma ..)]` with the membership proof inlined, when the lemma's statement
  shows `star (p a)` but the goal has a `let c := star (p a)` (later Type mismatch). Keep `have h : .. c.val .. := lemma ..`.
- FAILED: `rw [show A = B by simp only [..]]` where the `have h : A = B` version worked (pattern not found; A contains
  `weylElem (a + 1) p * (n * ν)`, i.e. `a : Fin` plus a coercion). Keep such `have`s.
## New/Spanning/Frames/Densities.lean (done: 46.4k bytes; all 4 checks passed; subtree 473476 -> 472199)
- **Removing ALL docstrings (module doc, decl docs, structure field docs, also on fixed defs/structures) and comments is
  accepted.** This gives most of the gain. Also: delete unused non-fixed theorems (`IsBessel.besselOrbitalIntegral_besselU_mul`),
  inline a non-fixed lemma used once (`Gauge.integral_weight_mul_floorForm_succ` -> body of `integral_psi_mul_floorForm_succ`
  with `(φ := fun c ↦ ψ (η * c))`; the bullets' `simp only ..; ring` still worked).
- Removing `section`/`end` plus a repeated `variable {j p q W x}` is fine. Keep `omit [...] in` on fixed theorems.
- FAILED: inlining `have h_plain := Γ.isPairingKernel_frameCorrelation_one hW b` into simp args: later `fun_prop` needs the
  `IsPairingKernel` hyp IN CONTEXT for measurability of `partialCorrelation`. Keep such hyps (untyped `have h := ..` is fine).
- Worked (tactic `calc`): `calc _` as first line and `_ = _ := by tac` / `_ ≤ _ := by gcongr ..` as last step (by-blocks run
  after unification with the goal). Did NOT try `calc _` when the first step's proof is a term with HO unification.
- Worked: `simp [← (Γ.isPairingKernel_frameCorrelation hW j p q).partialCorrelation_eq_integral_floorMeasure, ..]` instead of
  restated `have h (y z) : ..`; `by_cases hy : W y = 0 <;> simp [hy, h_zero y]`; `have h_eq := h_law.integral_eq` (IdentDistrib);
  untyped `let ν := F.groupMeasure.prod ..`; `have := hW.stronglyMeasurable` (fun_prop finds `this`);
  passing `(ite_eq_left a.isLt)` directly as `h_conv : F.floorMeasure b = (volume.withDensity ρ).map (fun c ↦ (v c)⁻¹) ∗ₘ ζ`
  (unifier finds ρ, v); `rw [show A = B from term, show C = D by simp [..], ..]` instead of two haves;
  `(integral_finsetSum _ fun i _ ↦ (conjCLE.integrable_comp_iff.2 h1).mul_prod h2).symm` (no restated integrability);
  replacing a restated `h_form` with `simp only [floorForm, ← partialCorrelationProduct_eq Γ hW, h_weyl, h_ratio, ..]` on the goal;
  `(show F.IsNear .. by simpa [mul_assoc] using ..).of_floorGroup_mul (inv_mem hx)` inline; `(Size.hasMatrixSize_of_isHead ..).1`.
- Fixed here (ns New.Floors): `PlaceData.IsCut.isNear_of_ne_zero (hk : F.IsCut W) (h : W x ≠ 0) : F.IsNear j x`,
  `Gauge.isPairingKernel_frameCorrelation(_one)`, `PlaceData.partialCorrelationProduct_eq Γ hW : pCP j W x (weylRatio j p q) (weylElem j p)
  = F.formIntegrand j p q W x 1`, `frameGram_diag_mul (h : x ∈ partialUnitriangularGroup (b+1) ⊓ floorGroup b) y : (..).1 ∧ (..).2`,
  `Gauge.hasMatrixSize_of_ne_zero`, `Gauge.isCompact_hasMatrixSize`, `integrable_and_integral_succ_eq_mul_floorForm`.
## New/Spanning/Frames/QuadricVolumes.lean (done: 36k-byte file, passed on check 4; subtree 488013)
- Bash is mostly DENIED here (no python/sed/cat); only `./rcx check`, `wc`, `ls` ran. Edit by hand with Write/Edit.
- **`Function.Injective` -> `Injective` in a fixed statement => "statement changed"** (even with `open Function`).
  Keep qualified names in fixed statements exactly as written. (It was fine inside proofs.)
- Short helper names can clash with existing decls: `sk` gave "Function expected at sk". Use names like `qvS`/`qvH`.
- `(fun i k ↦ by ... : Γ.HasMatrixSize 1 M).mul ...` FAILS ("Function.mul": the ascription unfolds the def). Use a `have`.
- `mem_vecsOfSize_mono (j := j + 4) (hM.mulVec h)` + `rw [mulVec_mulVec, gram_floorBasis] at hp` worked (saves restating a type).
- Inlining `have h_box : (n*ν)⁻¹ * (n*ν*y) ∈ F.boxSet := by rwa [inv_mul_cancel_left]` as a `by` arg of
  `head_entries_mem_ofSize` FAILED (rewrite pattern not found: the expected type has a different shape). Keep that `have`.
- Worked: `obtain ⟨h1, h2⟩ := hn` for `hn : n ∈ floorUnipotent a` (no ascription); `exact ⟨volume, .., fun blk h j ↦
  lemma .. (by grw [..])⟩` in place of refine + have; `exact ⟨quadricMeasure .. _, rfl, fun .. ↦ lemma (by simp ..) .. (by ..) _⟩`;
  `grw [volume_ofSize_le]; exact le_trans (le_of_eq (by ring)) (pow_le_pow_right₀ Γ.one_le_loss (Nat.mul_le_mul h (by lia : j+1 ≤ j+2)))`
  in place of `set d` + 3-step calc (ring treats ℕ subtraction as an atom); `rw [.., show X = Y by tac]` in place of `have`;
  `lemma (S := S) (j := j) u fun β hβ β' hβ' ↦ by simpa ..` inside `grw [← ..]` (pin implicits so the `by` has no mvars);
  `one_apply_ne (fun h ↦ by simp [h] at hk : k ≠ eStar a)` inside rw (the ascription is needed);
  inlining a small `Size.*` helper into its only caller (by_cases on `a.val ≤ BesselIndex.level k`).
- Unused non-fixed lemmas (e.g. `PlaceData.lintegral_floorQuadricMeasure_eq`, `orbitPoint_floorWeyl_inv_mul`) deleted with no problem.

## New/Spanning/Frames/StandardLevel.lean (done: 64k-byte file, subtree 466365 -> 464772; all 4 checks used, last passed)
- **`instance:` entries in fixed.json are compared like definitions (the VALUE)**: changing the instance's tactic
  proof => "definition instance:... changed". Keep instance bodies verbatim, AND keep every file-local lemma they
  reference under the same name and statement (here `boxSet_eq`). The same applies to `def:` (e.g. `gauge` referenced
  `inv_modulus_pow_le`, `exists_kernel_isDisintegration_coordinateBox_le`, `idealZeta_mul_inv_modulus_pow_le`: keep
  those names and statements). Docstrings and comments inside a fixed def/instance can be deleted.
- Backups: every check's candidate is saved as `.checks/NNN/cand/New/.../File.lean`; Read it to restore a passing version.
- PARSE PITFALLS (a parse error drops the rest of the decl, so later errors stay hidden until the next check):
  * `calc _ = X := by` with the tactic on the next line: the tactic must sit at a column > the column of that first `_`
    (the one after `calc `). Otherwise put the tactic on the same line.
  * `⟨h, by simpa using f a⟩` with arguments continued on the next line at a low column breaks; keep it on one line.
- Worked: inlining a single-use helper lemma into the fixed theorem as `obtain ⟨B, hB, hB1⟩ : ∃ B, P B ∧ Q B := by <old body>`
  (saves all the hypothesis binders). Do it early in the proof, before other haves, so `grind` sees the same context.
- Worked: inlining a helper `∃ η, A ∧ B ∧ C` straight into a structure literal: `let`s in the proof, then
  `field := ⟨term, fun s hs ↦ by ..., fun y ↦ by ...⟩` inside `exact ⟨{ B with ... }, proof, rfl⟩`.
- Worked: reusing a generic lemma's proof body inline: `show topEichler hD hL (φ p) ∈ S` then
  `generalize φ p = e at he hl ⊢` (the hyps must be stated in terms of `φ p`, not its unfolded form).
- A `let T := latticeMiddleGram 𝔰 N` in a proof is fine: `rw [B.gram_floorBasis]` (stated for the unfolded term) still
  matches `T.splitGram` goals, and instance search works through the let.
- `include h` (no `in`) placed after the fixed decls whose statements must not get `h` covers all later helpers.
- `calc _ ≤ X := by tac` followed by `_ ≤ _ := term` steps (including the last step) works. `intVectors R _` in a `have`
  type infers the index. `have hv := sub_mem he hz` with no type works.
- `h.foo (y := y) hx ...` to pin an implicit that only occurs in the conclusion, in place of an `obtain ... : <type>`.
- Fixed abbrev/structure/class: dropping field docstrings is fine. Unused `leadingMinor_mem_of_isNear` deleted OK.
## New/Spanning/Frames/BesselVector.lean (done: 44.3k -> 21.0k bytes; checks 2,3 passed; subtree 457967)
CHECKER FACTS (verified, rejections in check 1):
- **`instance` bodies are compared verbatim like defs** ("definition instance:: changed"). Keep the body token-identical
  (incl. helper names it uses, e.g. `Z.le_unitaryLevel_one`, so keep that lemma). A `--` comment inside it CAN go (check 3 OK).
- **`theorem X : T where ...` => "statement changed"** (the checker reads the text up to `:=`). Use `:= ⟨⟨⟨..⟩, ..⟩, ..⟩`.
- **`open scoped Classical in` + `def` with its docstring removed => "missing target def:..."**. An empty `/-- -/` between
  them fixed it.
- `theorem` -> `lemma` on fixed decls is fine (saves 2 chars each). Dropping `seal Finset.sum in`: unclear, I kept it.
- No closing `end New.Floors` / `end` at EOF: fine.
Useful facts (ns New.Floors; IsLargeLatticeData from StandardLevel):
- `IntegralPlace.IsLargeLatticeData.boxSet_eq : F.boxSet = unitaryLevel integers 1 T.splitGram` (needs [h]).
- `F.partialGroupMeasure_zero_eq` proves `F.groupMeasure = ascConv heisenbergMeasure (𝔰.ϱ+2) ∗ₘ F.quotientMeasureFrom 0`;
  a named helper lemma `bvG` for it, then `rw [bvG]`, beats a `have h_conv` in each proof.
- `Z.2.1`/`Z.2.2` for `Z : F.IntermediateGroup` (subtype of `Set.Icc K(g) K`) give `K(g) ≤ Z.val`/`Z.val ≤ K`.
- `h.integral_data.2.2` can be passed directly as the `hg : g.val ∈ integers ∧ star g.val = g` argument.
What compiled:
- Fubini again: `rw [← integral_indicator hs, bvG, integral_mconv hi, integral_integral_swap]` then `· main` and
  `exact hi.comp_measurable measurable_mul` for the side goal. `simp only [← lemmaWithIntegralRHS Z]` folded the inner integral.
- `rw [Set.indicator_of_mem]` / `rw [.., dirac_apply_of_mem, mul_one]` leaving the membership as a later goal closed by `exact ⟨..⟩`.
- Merging a 2-step `calc` of grw's into one `grw [lintegral_mul_const_le, lintegral_mono hb, lintegral_indicator_const_le,
  hm, mul_assoc, mul_comm F.unipotentMass]` (the final rfl closes it).
- `(hm c).trans_ne (ENNReal.mul_ne_top ..)` in place of a `have h_fin` that does `rw [hm]; exact ..`.
- `integral_congr_ae (ae_ascConv_mem_unipotentBelow.mono fun u hu ↦ hI u (unipotentBelow_le_besselU hu))` inline in rw.
- In `rw [lemma (y := x*y) (g := g) h (by simpa .. using ..)]`, pin the implicits so the `by` block has no metavariables.
- `rw [extendedBesselChar, dite_eq_left hex]; obtain ⟨hv, hvy⟩ := hex.choose_spec` then use `hex.choose` (no `set`).
- `Continuous f := (isLocallyConstant_of_eventually_mul (by filter_upwards [..] with k hk y; exact ..)).continuous`.
- simp args with unresolved implicits/instances (`groupMeasure_ne_top Z.2.2`, `Z.isOpen.measure_ne_zero F.groupMeasure ⟨1, one_mem _⟩`) work.
- `let S (c : C) : Set T.G := {..}` in tactic blocks.
FAILED: `⟨⟦⟨y, hy⟩⟧, fun c ↦ (Quotient.eq_mk_iff_out.trans (rightRel_apply.trans mem_subgroupOf)).symm⟩` (type mismatch);
  keep the 3-step `calc` with the `rightRel (..) c.out ⟨y, hy⟩` middle step written out.
## New/Spanning/Frames/FiberMeasures.lean (done: roughly halved, eyeball estimate; passed on check 3, subtree 451713)
Env facts: Bash only allows `rcx check` (no grep/cp/ls); use Read on context.lean (it holds only the direct import's statements).
Useful (ns New.Floors, sections with [P : IntegralPlace A]); non-fixed helpers were renamed by me, so re-derive if needed:
- `P.exists_hyperbolic_basis h_rank : ∃ B : Matrix κ (Fin 2 ⊕ Fin (card κ - 2)) A, Bᴴ * B = planeSumGram 1` (obtain works w/o ascription).
- `P.isDisintegration_of_hyperbolic_basis h_rank hB`, `h.unique h' : l b = l' b` (b implicit, usable in rw),
  `(isDisintegration_map_quadricMeasure hE h_card F.modulus_det hS hS_sq).map h_form h_left`,
  `F.isDisintegration_floorVolume i (h : μ = floorVolume i)` (`rfl` ok), `.isFiniteMeasureOnCompacts _`, `map_inclMatrix_eq_floorVolume f`,
  `gram_inclMatrix f M`, `gram_mul`, `form_flatChart conjTranspose_one hp`, `star_mulVec_dotProduct : star (M *ᵥ v) ⬝ᵥ w = star v ⬝ᵥ Mᴴ *ᵥ w`,
  `(form_vectorOfLastEntry hN).1` (statement is `let J := ..; A ∧ B`; `.1` works in rw), `P.modulus_star_and_neg _` (.1 star, .2 neg),
  `submatrix_mulVec_equiv`, `skewUnitMul_coe`, `P.ae_isUnit`, `P.map_mul_volume`.
- Default arg of `F.floorQuadricMeasure 𝔰.top`: `rw [show F.floorQuadricMeasure 𝔰.top = F.floorQuadricMeasure 𝔰.top (P.skewUnitMul (-N) hN')
  by simp [splitGram, latticeMiddleGram]]` worked.
What compiled:
- `(by fun_prop)` args inside `rw [lemma (by fun_prop) ..]` are run AFTER the rewrite unifies (rw wraps in withSynthesize).
- `rw [quadricMeasure, Measure.map_map, Measure.map_map]` then `· exact (by fun_prop : Measurable _).measurePreserving _` and `all_goals fun_prop`.
  Plain `map_map` is AMBIGUOUS (Matrix.map_map) under `open Matrix Measure`.
- `LeftInverse.isClosedEmbedding (f := fun e i ↦ ..) (fun x ↦ by ext; simp [..]) (by fun_prop) (by fun_prop)`.
- `Classical.epsilon_spec (p := (P.IsDisintegration volume (1 : Matrix κ κ A) ·)) ⟨_, proof⟩` for a def `:= Classical.epsilon ..`.
- `(congrArg (submatrix · R.symm R.symm) hE).trans (by simp [R, ← ext_iff, one_apply])` (defeq to `Cᴴ*M*C`, C := E.submatrix id R.symm).
- `simp (disch := fun_prop) only [nfm h_rank hB, integral_map]` pushes integral_map under binders. BUT it also rewrote the RHS
  `∫ e, f e ∂F.floorQuadricMeasure ..` (fQM unfolds to a map?) -> do `rw [← h.map_eq, integral_map h.aemeasurable hf.aestronglyMeasurable]` FIRST.
- Iterated->product integral: `rw [integral_const_mul, ← Complex.real_smul, ← integral_smul_measure]; exact (integral_prod _ hi).symm`
  (exact handles the `f ∘ K` defeq that rw at instances transparency cannot).
- Merging 2-step simp calls into one simp with the union of lemmas worked 3 times (gram, vector coords, units algebra).
FAILED:
- MeasurePreserving chains with `_` measures (`measurePreserving_prodAssoc _ volume ζ`) -> isDefEq TIMEOUT (unfolds Measure.prod
  against `volume` on products). Keep the typed intermediate `have`s (with a `let ν`) from the original.
- When a final `simp [.., h]` must match a hyp `h` containing `↑u` for a unit u, keep `set u : Aˣ := ..` (else simp first normalizes
  `↑(-(star π)⁻¹)` in the goal and `h` no longer matches).
- `(by simpa .. using\n  long_term (args))` split across lines inside parens -> parse error; put the `using` term in a `have` first.
## New/Spanning/Frames/OneFrame.lean (done: passed checks 3 and 4; subtree 448355(rejected 1st) -> 445727)
- Deleting ALL docstrings/comments (also on fixed `def`s closeMass/cutSquare/climbConst) passed: "verbatim" ignores docstrings.
- `by grind` (for `ν ∈ unipotentBelow (a+1)` from `hν : ν ∈ unipotentBelow a`) worked in a small lemma but FAILED once that
  proof was inlined into a big context (extra ∀-hyps, `let S`). Fix that passed: `by clear * - hν; grind`.
- fun_prop for `Measurable (F.weightedSquareIntegral j (frameCorrelation W ..))` needs the `IsPairingKernel` facts in context
  (`have ker₁ := Γ.isPairingKernel_frameCorrelation_one hW_cut 0`); removing those haves broke 3 fun_props.
- `card_range` in a simp list gave "Ambiguous term" (open Finset + Fintype) after my edits; `Finset.card_range` fixed it.
- By-blocks inside rw terms run AFTER unification: `rw [ENNReal.le_div_iff_mul_le (.inl (by simp)) (.inl (by simp)),
  ← lintegral_mul_const' _ _ (by simp)]` worked.
- 3-step descConv calc -> `rw [show l + (i + 1) = l + 1 + i by lia, descConv, lintegral_mconv_symm (by fun_prop)]`,
  `simp only [mul_assoc]`, `refine le_trans (lintegral_mono fun τ ↦ ih (by lia) (τ * g)) ?_`, then finish. Use `pow_succ _ i`
  (plain `pow_succ` would hit the literal `10 ^ 4` first: Nat offset unification `4 =?= ?n+1`).
- 4-step calc ending in a swap -> `rw [← lintegral_floorMeasure_congr rfl hs, lintegral_lintegral_swap (by fun_prop),
  ← lintegral_const_mul _ (by fun_prop), lintegral_mconv_symm (by fun_prop)]; exact lintegral_mono fun y ↦ ..` (order the
  rewrites so the first pattern match is on the intended side).
- `obtain ⟨a, rfl⟩ : ∃ a : Fin 𝔰.ϱ, (a : ℕ) = l := ⟨⟨l, hlϱ⟩, rfl⟩` instead of `let a : Fin _ := ⟨l, h⟩` (no ↑a/l mismatches).
- Inlining a used-once lemma as a lambda argument worked: `le_add_self.trans (aux hK (fun l hjl hl ↦ by <whole proof>) le_rfl
  hj.step)`; the goal of the `by` comes from aux's hypothesis type. Also worked: a lambda `(fun s hs ↦ by simp [..])` in place of
  a restated hypothesis for `parseval_heisenbergMeasure_le`; `refine le_trans (lintegral_mono fun n ↦ inf_le_left) (le_of_eq_of_le ?_ zero_le)`.
- Worked: dropping ascriptions on `obtain ⟨h1, h2⟩ := ih 1 (hk.mono j.le_succ)` / `have := ih 1` (fun_induction ihs are clean),
  on `obtain .. := exists_ne_zero_of_ae ae_floorMeasure_mem h` (h : pivotL1Norm ≠ 0, a def), `let D := ..` types, `have := hW_cut.stronglyMeasurable`.
- FAILED: `(ae_descConv_mem ae_floorMeasure_mem).mono fun x hx ↦ by simpa ..` inside `integral_eq_zero_of_ae` ("Function
  expected"); keep the named `have h (x) (hx : x ∈ floorGroup (l+1)) : k .. = 0` and pass `.mono h`.
- Fixed here: `exists_ne_zero_of_pivotL1Norm_ne_zero`, `lintegral_partialCorrelation_sq_le`, `IsPairingKernel.{measurable_weightedSquareSum
  [fun_prop], fixesLeft_weightedSquare(Sum)_and_eq_zero, pivotL1Norm_sq_le_of_floorMassLe_one, weightedSquareIntegral_eq_add_succ,
  weightedSquareIntegral_le_weightedSquareIntegral_zero, lintegral_weightedSquare_le_weightedSquareSum}`, `Gauge.{lintegral_invDepthWeight_descConv_le,
  measurable_cutSquare [fun_prop], headDensity_mul_lintegral_le_mul_pairingNormSq}`, defs `Gauge.closeMass/cutSquare/climbConst`.
## New/Spanning/Frames/FiniteDepth.lean (done: 35.6k -> ~17k bytes; checks 2,3 passed; subtree 440160)
- Bash `cp` needs approval here (denied); only `./rcx check` and `wc` ran. No backup, so edit carefully.
- Non-fixed `exists_ideal_depth_eq` was unused, deleted. Helpers (ns IsLargeLatticeData) that I added:
  `spE a x y : ∃ c : Aˣ, F.stableProducts a x y = {t | c⁻¹.val * t ∈ integers}`;
  `spS (hξ : ξ ∈ T.partialUnitriangularGroup (a+1)) (hx : ξ * x ∈ unitaryLevel integers 1 T.splitGram) :
   F.stableProducts a x y ⊆ P.integers`; `fmH Z hx` (from `formMajorant j p q Z.besselVector x ≠ 0`) gives
  `∃ y, ∃ σ ∈ floorGroup j, ∃ τ ∈ floorGroup j, ⟪W(σ*y), W(1*(σ*(y*x)))⟫ ≠ 0 ∧ ⟪W(τ*(wp⁻¹*y)), W(weylRatio j p q*(τ*(wp⁻¹*y*x)))⟫ ≠ 0`
  (one helper replaced two copies of a 250-char `obtain ... :` type annotation). `umP`/`cmS` are common-multiple lemmas.
- A helper that sums up two duplicated proof preambles: state its conclusion once, then the callers use `obtain ⟨y, σ, -, -, -, hp, -⟩ := fmH Z hx`.
- `obtain ⟨..⟩ := lemma args` with NO type annotation works when the lemma's own conclusion is what you need (I dropped
  several restated `obtain ⟨..⟩ : <long type> :=`). `choose d d1 d2 d3 using fun i ↦ lemma Z i x h` works.
- Pinning implicits on a local `have hP {ρ z z'} ...`: `hP (z := y) (z' := y * x) hσ (by simpa using h1)` beats an annotated obtain.
- `let X := fromBlocks (M x⁻¹) 0 (..) (..)` without its `Matrix (..⊕..) (..⊕..) A` annotation compiled.
- Inlining an `h_subset : Γ.ofSize k ⊆ Γ'.ofSize 1` argument as `(fun _ b hb ↦ by simpa [..] using ..)` compiled.
- `apply lt_irrefl X` and then a tactic `calc X = .. < X` replaces `have hX : X < X := calc ..; exact hX.false`.
- `simpa using ENNReal.mul_lt_mul_left (by simp [X] : X ≠ 0) (by simp [X] : X ≠ ∞) hσ_lt` (the annotations are needed: simpa's
  term has no expected type).
- FAILED: `rw [← partialUnitriangularGroup_mulVec_eStar ..]` on the goal `w (eStar a) ∈ integers` (pattern not found: the
  goal only matches up to defeq). Keep `have : (ξ.val.val *ᵥ w) (eStar a) ∈ integers := ..; rwa [lemma] at this`.
- `Finset.mem_range_succ_iff : a ∈ range (b+1) ↔ a ≤ b` replaces `Nat.lt_succ_iff.1 (Finset.mem_range.1 h)`.
- Short hypothesis names (`hL`, `d1`, `C1`, ...) saved ~700 chars on a 17k file. Do this pass every time.
## New/Spanning/Frames/Gains.lean (done: 69160 -> 38454 bytes; checks 1,3,4 passed; subtree 433189 -> 430383)
- Bash: only `./rcx check` and `wc -c` allowed (no cp/grep/cat). Read/Edit/Write tools work. Keep a mental diff log so a
  failed last check can be undone with inverse Edits.
- Strategy that worked: check 1 = strip docs/comments + only safe golf (passed); later checks = renames + inlining.
  Lean errors stay local to the failing decl (a failed decl is still added with sorry), so one check shows every bad spot.
- LOOK FOR ROUND-TRIP LEMMAS: `partialCorrelation_mul_eq_integral_sectionPoint` was used to rewrite pC -> ∫ψ.. and the next
  lemma (`lintegral_section_le`) rewrote it straight back. Inlining the outer lemma made both unnecessary (-3k chars).
- Rename non-fixed helpers to short names (`Gauge.gA`, top-level `gC`/`gH` instead of `PlaceData.IsPairingKernel.gC`,
  call as `gC hK hd`); `theorem`->`lemma` for non-fixed; short hyp names (h1, e1, c1..); `∀ g,`/`∫⁻ g,` without `: T.G` in
  NON-fixed statements is fine. Merging `(j : ℕ)`+`variable {j p q W x}` into implicit binders was accepted.
- FAILED: `let S := {σ | t.val.val *ᵥ orbitPoint j σ ∈ ..}` (can't infer binder type) -> needs `let S : Set T.G := ..`.
  OK untyped: `let k := frameCorrelation W 1`, `let r (g : T.G) := ..`, `let ν := ascConv .. ∗ₘ ..`, `let D := ..`,
  `have c1 := Γ.isPairingKernel_frameCorrelation_one hk j`, `have s1 := Γ.correlation_support ht h3 c1 (g*x)`,
  `obtain ⟨t, ht, h3, h4⟩ := exists_hasMatrixSize_of_isNear hj hp (..) (..)` (dropped long ascriptions).
  Kept `let w : T.G := weylElem ..` and `let d : T.G := weylRatio ..` typed (unsure about coercions).
- grw/rw (kabstract) DOES unfold let-fvars once the head symbol matches (`grw [← weylElem_star]` matched `w⁻¹`;
  `grw [h1]` with `h1` about `pL 0 k ..` matched `pL 0 (frameCorrelation W 1) ..`), but NOT when the let var itself
  is the head (`rw [weylElem_succ]` cannot see inside `w`). A pattern `Set.indicator ?s ?f g` will not match a def
  that only unfolds to an indicator (`invDepthWeight`): keep the typed `have h : invDW .. ≤ .. := Set.indicator_le_self _ _ g`.
- `calc _ ≤ _ := sq_lintegral_le (by fun_prop) (by fun_prop) hc` worked (term with HO unification fixed by `hc`);
  `calc _ ≤ _ := gC hK hd` too. Last step `_ ≤ _ := by exact sum_le_sum_of_subset ..` (by-block runs after goal unification).
- Inlining a helper lemma that has an `hu : u = ..` hypothesis into a caller where `u` is a `let`: swap `simp [hu, ..]`
  for `simp [u, ..]`; this worked. A constant `C` that becomes a product `K * fM * fC` must be written out in calc steps.
- `refine (lemma .. fun n hn h0 ↦ ?_).trans_eq (one_mul _)` then `have h1 := Set.mem_of_indicator_ne_zero h0;
  rw [Set.indicator_of_mem h1, one_mul]; exact ⟨h1, by simp only [φ₂, k₂, mul_assoc n, le_refl]⟩` worked.
- `by_cases h : P <;> simp [invDepthWeight, h, div_eq_mul_inv, hΦ g]` (conditional simp lemma) replaced a 2-bullet split.
## New/Spanning/Frames/Depth.lean (done: 60k file; checks 3+4 passed; subtree 476186)
- Workflow that worked: Write the file in chunks (Write part 1 ending in a `-- PART2` marker, then Edit the marker away).
  Check 1 = strip all docstrings/comments + moderate inlining (only 1 error). Fixed defs/abbrevs with their docstrings
  removed passed (docstrings are not part of "verbatim").
- Huge cheap win: **rename non-fixed helpers to 3-char names** (`dqO`, `dqS`...; Edit with replace_all) and give locals short
  names (`h_close`→`hl`). No clashes with a `dq` prefix.
- **Merging two `variable` sections** worked: I added `{p : ℕ → Aˣ}` / `{Γ : Gauge F}` to the first section's `variable`
  at the right positions (the binder order of the used vars is unchanged) and moved the third section's
  `namespace Gauge ... end Gauge` into it. Unused variables are not added to earlier lemmas.
- `omit [..] in` lines on helpers can just be deleted (the extra instance args are harmless).
- **Merging a single-use lemma L into its caller**: if the caller ends with `grw [.., L ..]` on `X * ∫.. ≤ X * C`, write
  `rw/grw [..]; gcongr` and then paste L's body (substituting args, e.g. `y`→`τ * y`). Worked twice.
- Inlining a fixed-lemma helper together with its `seal Finset.sum in` (the seal now sits on the fixed lemma): OK.
- Inlined `IsShortFrom.isStable` as the anonymous constructor `⟨h_orth, _, .refl _ _, by simpa .. using h⟩` (OK even with
  `x ∈ {ω | IsStable ..}` as the expected type). `obtain ⟨..⟩ := h` works on def-wrapped ∃ (`IsNear`, `closeBelow`
  membership, `stableProducts` membership), so the `obtain .. : ∃ .. :=` ascriptions can go.
- `refine (eq_or_ne _ 0).elim (fun h ↦ h.trans_le zero_le) fun h ↦ ?_` replaces `by_cases h : <long integral> = 0`.
- `rw [← (lemma hn).1, ..]` in place of `have h_right_inv := (lemma hn).1`; `calc _ = .. := by conv_lhs => ..` and
  `_ ≤ _ := term` steps are fine.
- FAILED: `simp only [Ψ, indicator_of_mem (lemma ..)]` with the membership proof inlined, when the lemma's statement
  shows `star (p a)` but the goal has a `let c := star (p a)` (later Type mismatch). Keep `have h : .. c.val .. := lemma ..`.
- FAILED: `rw [show A = B by simp only [..]]` where the `have h : A = B` version worked (pattern not found; A contains
  `weylElem (a + 1) p * (n * ν)`, i.e. `a : Fin` plus a coercion). Keep such `have`s.

## New/Spanning/Frames/Shells.lean (done: 18043 -> 6356 bytes; checks 3+4 passed)
- **`noncomputable section` must stay if the fixed def had no keyword**: swapping it for `noncomputable def` gave
  "definition def:... changed" (the build itself was fine). Only drop the section when the def already says `noncomputable`.
- Fixed here: `PlaceData.shellNormalization`, `structure Gauge.IsShell` (field docstrings removed: OK),
  `Gauge.IsShell.setLIntegral_le` (hS hW hj hq h_gain: `hd * ∫⁻ S f ≤ e * L^(2e6 n³) * height^(1e5 n²) * shellNormalization W`),
  `Gauge.lintegral_le_of_shells`. I deleted all 4 free lemmas (subset_positions, inv_height_mul_height,
  setLIntegral_formMajorant_le, setLIntegral_le_inv_height) and inlined them into the last theorem.
- Math trick: instead of splitting into close and remote cases, take one σ with `σ^(400n²) * 2^i = L^(1200n²)` and use
  `Gauge.formMajorant_sq_le` (its hypothesis `σ<1 → HasDeepVector σ⁻¹` covers both cases), with gain `min (min 1 e) σ`.
- Worked: `⟨_, rpow_inv_natCast_pow (by positivity) _⟩` with a `_` witness for `∃ σ, σ ^ k = X`;
  `ENNReal.div_mul_cancel (h0 : a≠0) (hI : a≠∞) : b / a * a = b`; `ENNReal.mul_le_iff_le_inv (r≠0) (r≠∞) : r*a ≤ b ↔ a ≤ r⁻¹*b`;
  `min_choice a b` + `rcases .. <;> rw [h']`; `lt_of_pow_lt_pow_left' 2 (by rwa [one_pow])` to get σ<1 from σ^2<1;
  `refine (lemma .. (e := ..) fun x hx ↦ ?_).trans ((ENNReal.mul_le_iff_le_inv ..).1 ?_)` saves restating a calc RHS;
  `hC : S ⊆ ⋃ Γ' : 𝒢, S ∩ Γ'.1.positionsOfSize := fun x hx ↦ by simpa [hx] using hs hx`;
  a whole calc folded into one `grw [lintegral_mono_set hC, lintegral_iUnion_le, ← ENNReal.tsum_mul_left,
  ENNReal.tsum_le_tsum h, show ∑' _ : 𝒢, B = #𝒢 * B by simp, hc, ..., ← pow_le_pow_right₀ one_le (show a ≤ b by lia)]`;
  `rw [← setLIntegral_eq_of_support_subset h_cover]` then `grw [..., ENNReal.tsum_mul_right, show ∑' i:ℕ, ((2:ℝ≥0∞)^i)⁻¹ ≤ 2 by
  simp [ENNReal.inv_pow, ENNReal.tsum_geometric], ...]`. In this development `lia` proves polynomial facts in `𝔰.n` that need n ≥ 1.
- `gcongr _ * ?_ * _` templates with `_` work. FAILED: plain `gcongr` on `g^a * g^r ≤ σ^a * (min 1 e)^r` with
  `g = min (min 1 e) σ`: it went through `min_le_min` and left `σ ≤ e`. Fix: `gcongr ?_ ^ _ * ?_ ^ _ <;> simp [min_le_iff]`.
- `ring` handles symbolic exponents: `(σ^(400n²) * 2^i)^(225000n²) = σ^(9*10^7*n^4) * ...`, `L^(a+b+1)` vs `L^a*L^b*L`.
- Bash here allowed only `ls`, `wc`, `./rcx check` (cat/grep/cp denied): use the Read tool for files.
## New/Spanning/Frames/FiniteShells.lean (done: 47591 -> ~19.8k bytes; checks 3,4 passed)
- Bash `cat >>` / compound commands denied too: append file parts with Edit (anchor on the last line). Edit `replace_all`
  "theorem " -> "lemma" LOST THE SPACE (wrote `lemmaisShell..`): put the trailing space in new_string as well.
- Fixed: defs idealShell, dyadicShell; isShell_dyadicShell, lintegral_formMajorant_ne_top, enorm_floorForm_le,
  modulus_le_half, modulus_le_volume_nonunits, massIntegral_le_main_add_error. Dropping `variable [h : ..]` and the
  `omit h in` before the defs was fine. My helpers (ns IntegralPlace.IsLargeLatticeData):
  `dE x : ∃ c J, c∈R ∧ J.cardQuot≠0 ∧ J.cardQuot=(modulus c)⁻¹ ∧ subtype''J={ε | c⁻¹*ε∈R} ∧ (x∈F.positions → x∈F.idealShell J)`;
  `gE (hx : x ∈ F.idealShell J) : ∃ c, c∈R ∧ J.cardQuot=(modulus c)⁻¹ ∧ subtype''J = {ε | c⁻¹*ε∈R}`;
  `lsL` = old lintegral_shells_le (Z r hj hr hΓ hp hq hg {f e} (hf : ∀ {x}, f x ≤ formMajorant..) he :
  headDensity * ∫⁻ f ≤ min 1 e ^ r * Z.massRatio * Γ.loss^(10^9 n^4)); `cD ξ β` = exists_unit_common_divisor.
- `modulus_le_half` proof: `obtain ⟨I,h0,h1,h2⟩ := exists_ideal_cardQuot_eq c hc; rw [ENNReal.le_inv_iff_le_inv, ← h2]`,
  then `exact_mod_cast (Nat.two_le_iff _).2 ⟨h0, mt Submodule.cardQuot_eq_one_iff.1 (I ≠ ⊤ proof)⟩`.
- FAILURES (cost checks): (1) a `by simp`/`by simpa` passed as an argument inside an `exact`/term whose type gets fixed
  only by unifying with LATER args or the result type, e.g. `ne_top_of_le_ne_top (by simp ..) (lemma ..)` or
  `hx (h.mem_unitaryLevel hg fun i k ↦ by simpa ..)`: unsolved/mismatch. Fix: a `have` with the type written out.
  (2) `simpa [headDensity, Γ] using lsL .. (e := Q⁻¹) (r := t+N)` mismatched; the original form with generic `e r` in a
  `have hS (e) (r) (hr) (hD) : .. := by simpa ..` then `hS Q⁻¹ _ (by lia) hD` worked. (3) `mem_filter.2 ⟨by .., hl⟩` where
  the element is still a metavariable -> whnf TIMEOUT (unfolded cardQuot) that took the whole decl down: give the
  element's type, e.g. `have hm : (⟨J,hJ⟩ : {J // ..}) ∈ s := ..`. (4) `(by simpa using\n  term : T)` with the term on
  the next line at a low column -> parse error; use `have := term` first. (5) generic `mul_mem` for membership in
  `↑(P.integers.toAddSubgroup)` -> instance failure; use `P.integers.mul_mem`.
- Worked: `obtain ⟨α, hα, hs, hp, hq, hg, hc, hL⟩ := exists_gauge_of_formMajorant_ne_zero ..` WITHOUT the long
  `let Γ := ..; ..` type (rcases zeta-reduces it), then `set Γ := h.gauge α hα hs`. Passing `(r := r) (e := e)` named args
  to `Γ.lintegral_le_of_shells (..).trans ?_` instead of writing the calc RHS. Inline cover proof
  `(fun x hx ↦ by obtain .. := dE (F := F) x; exact mem_iUnion.2 ⟨_, mem_iUnion₂.2 ⟨J, ⟨hJ, rfl⟩, ..⟩⟩)`.
  `grw [mul_assoc (S ^ t * D ^ 6), ← hL E (by lia), show t + 12 = t + 2 * 6 from rfl, pow_add, pow_mul, h_md, ..]`
  then `exact le_of_eq (by ring)` (rw picks the first match in pre-order, LHS before RHS, so choose patterns the LHS
  doesn't match). `lia` proved `4*(200n²*6+10^9n^4) ≤ K` from `10^10 n^4 ≤ K`. `.mkOfMulEqOne a b (by linear_combination ..)`
  plus `show (ξ:A) * (ξ⁻¹.val * x) ∈ _` to read off the inverse.
## New/Spanning/Frames/FixedLines.lean (done: ~898 lines -> ~470; checks 2,3,4 passed; subtree 409502 -> 408822)
Env: Bash allows `rcx check` and `echo`; grep/cat/ls DENIED -> use Read with offset to map error line numbers.
Fixed decls (ns New.Filling): `chosenPlacesAndConj` (open scoped Classical def; kept `/-- -/`), `mem_chosenPlacesAndConj :
  w ∈ S.chosenPlacesAndConj ↔ ∃ i s, s ∈ S.chosenPlaces i ∧ (w = s ∨ w = star s)`, `volume_integers_diff_intUnits_le hT :
  2 ≤ ofReal (S.b^9) ∧ volume (P.integers \ P.intUnits) ≤ (ofReal (S.b^9))⁻¹`, `placeFiber T blk i = {w ∈ T | blk w = i}`,
  `evalFiber T blk i : LocProd T →+* LocProd (placeFiber ..)`, `S.toFibers T blk` (MonoidHom.pi of U.map evalFiber),
  `IsFillingData.exists_intermediateGroup_places`. Removing `-- (a)` comments inside a fixed theorem statement: OK.
CHECKER/LEAN FACTS learned (check 1 failures):
- **positivity reads hypotheses** like `hb : 1000 ≤ S.b` / `1 ≤ S.b` (needed for `0 < S.b^10`, gcongr side goals). When
  inlining `S.thousand_le_b` etc., KEEP `have hb := S.thousand_le_b` in context.
- **`calc _ = X := by` + tactics on the next line**: the tactics must be indented MORE than the column of that first `_`
  (else parse error "Unknown identifier simp"). Later steps only need to be indented more than their own `_`.
- A generic helper `fP {p : T → Prop} : (∀ w, p w) ↔ ∀ i (w : fibre), p ⟨w, _⟩` used via `exact fP blk` is needed; the
  inlined anonymous-constructor proof hit an isDefEq TIMEOUT for valuations (fine for equality goals).
- Full `simp [Units.smul_def, tA, one_apply, apply_ite f]` did NOT close a matrix-entry equation with `(u.map f)⁻¹`; keep long simp only list.
What compiled:
- One big `variable` block (WeilData, S, [S.IsAdmissible], T T₀, [T.StarStable], [P], F, ι, blk, fibre instances, Fintype, P', F')
  for all theorems; theorems only pick up instance vars whose deps occur in the statement. DEFS must come BEFORE it
  (a def would absorb extra instance vars and change its signature). Fixed theorems with own binders go outside the section.
- Inline a single-use lemma generic in `Z` into the caller: `let Z := ⟨..⟩; have h_index : Z.val.relIndex .. := by
  show (H.map p).relIndex _ = _; rw ..`; `refine ⟨Z, .., ?_⟩; clear_value Z; simp only [Option.elim_some]` then paste body.
- `choose P' F' h' using fun i ↦ S.exists_isFillingData (placeFiber T blk i)` (no typed `have h_levels`); also
  `choose Z hZ hZ' using fun i ↦ oP (h' i) Sg i d hT (by rintro w rfl j; simp [hblk])`.
- 3-step product calc -> `have : ∏ i, _ ≤ ∏ i, _ := prod_le_prod fun i _ ↦ h_le i;
  simp only [h_prod, prod_mul_distrib] at this ⊢; convert mul_le_mul' (le_refl k) this using 1 <;> ring`.
- `rw [..]; refine prod_congr rfl fun i _ ↦ ?_` replaces `have h_fiber (i) : long = long := ..; simp only [h_fiber]`.
- `∀ i : ι,`/`∏ i : ι,` -> `∀ i,`/`∏ i,`; `have hM i : ...` (untyped binder); anonymous `[T.StarStable]`; `let p := ..` w/o type;
  `have := S.pow_chain` (no ascription) before omega; `obtain ⟨h0, -⟩ : A = 0 ∧ _ := ...`; `of_not_not fun h ↦ ..` for by_contra.
- `fun k (hk : S.toPlaces T k ∈ C) ↦ by ..` to retype a `k ∈ C.comap p` binder (defeq).
- `simpa [c] using lemma` instead of `have h_comp : .. := by simp [c]; rw [h_comp]; exact lemma`.
- CAREFUL with replace_all on `∀ i : ι, ` — it also hit the fixed def `toFibers`; restore defs verbatim afterwards.
## New/Spanning/Frames/RealPlaceGauge.lean (done: 1338 -> ~830 lines; passed on check 4; subtree 399396)
CHECKER/STRATEGY FACTS:
- Fixed decls here: defs complexData, gauge, haarRatio, lengthAt, inducedLength, realDepth, abbrev dualColumnGaussian, structure
  RealPlaceSizes (I KEPT its field docstrings, untested whether they may go), `instance :` (its docstring removed: OK).
  Removing docstrings of fixed defs/lemmas = OK. `open X Y in` + fixed lemma: I kept an empty `/-- -/` between (passed).
- Biggest safe win: delete non-fixed decls nothing uses (theorems not in fixed.json are free!), strip docstrings/comments,
  rename helpers to `z1..z37`, drop the explicit `(hF : RealPlaceSizes ..)` binder from helpers (the `variable (hF)` is
  auto-included when the statement mentions `hF.complexData`; call as `z9 hF ..`).
- Errors don't mask other DECLARATIONS, but inside one decl a failed `have` can produce a misleading follow-on error
  ("'calc' expression has type") later in the same proof. Read the error's line before blaming a lemma (I lost a check).
GOTCHAS (verified):
- Moving `RealPlaceSizes.foo` lemmas out of the `RealPlaceSizes.` namespace breaks bare refs to @[simps] lemmas
  (`complexData_levelUnit`): write `hF.complexData_levelUnit` (dot notation on the simps lemma works).
- `(y : (𝔰.middleGram 1).besselU)` binder: numeral defaults to ℕ when `y` is only used in `x * y` -> instance failure;
  keep `(1 : ℂ)` there (fine when the body unifies it, e.g. `η ∗ₘ dirac y.val`).
- After `open Complex`, `ofReal_pow (by linarith)` is AMBIGUOUS (ENNReal vs Complex); a concrete arg (`h.le`) or
  `(by linarith : 0 ≤ L)` disambiguates. `ofReal_pow (by positivity)` was OK in the original (unclear why).
- `have h5 : g ∈ partialUnitriangularGroup (a+1) := unipotentBelow_le_.. h2` then use h5: inlining the `≤`-application
  into `mem_..1 (le h2) ..` left an unsolved `by simp` side goal. Keep the typed have.
WORKED: `calc _ = .. := by tac` (first term `_`) in many lemmas; `∃ ζ ζ', IsOrthogonalBelow a ζ ∧ ..` (binder types
  inferred); `∀ k, ‖ω k‖ ≤ R`; `∫⁻ u in {u : ι → ℂ | ..}`; `obtain ⟨Q, D, hD, h⟩ := lemma C (d := s + 1) (by lia)` (no
  ascription); `obtain ⟨C, h1, hC⟩ := z30 hF x y v (by simp)`; passing `fun g hg t ↦ (hC _ (hk t)).2 g hg` for a ∀-hyp;
  `all_goals\n  obtain h | hp : 0 = q u ∨ 0 < q u := (norm_nonneg _).eq_or_lt\n  · simp [← h]` to share a case split;
  `realDepth_nonneg.eq_or_lt` with obtain-ascription `0 = d ∨ 0 < d` (d a `set` var); `set e := hF.complexData.orthonormalPart`
  (no type); `(T.heisenbergElem a (v, β) : 𝔰.G₁).val.val` = `((.. : G₁) : Matrix ..)` (same term, rw still matches);
  merging the lintegral helper lemma into the fixed conjunction lemma via `refine ⟨.., fun f hf hI ↦ ?_, ?_⟩` + `·` block;
  `exact h5.lintegral_eq.symm.trans (by simp [..])`; `((measurable_subtype_coe.measurePreserving μ).prod (.id θ)).comp
  measurePreserving_swap` inline; `grw [hle, ← ofReal_mul .., div_mul_div_cancel₀ .., div_self .., ofReal_one]` closes `1 ≤ 1`;
  `simpa [z13, Measure.inv, Measure.map_smul, measurable_inv.aemeasurable] using z12 hF` (rewrites hyp and goal alike).
Useful lemmas (ns New.Floors, RealPlaceGauge): `hF.haarRatio_ne_zero_and_groupMeasure_eq_smul` (4-way conj),
  `hF.four_le : 4 ≤ ρ`, `realDepth_nonneg`, `hF.stableProducts_eq`, `hF.depth_eq`, `hF.exists_isCommonBound hρ hS x y v`.
## New/Spanning/Frames/RealShells.lean (done: 45.2k -> 21.7k chars; checks 1-4 all passed)
- **LOCAL NOTATION TRICK (passed, ~3% gain)**: for repeated hF-dependent terms, in proofs and in NON-fixed statements:
  `set_option hygiene false in` / `local notation "ⓓ" => hF.complexData` (also `"ⓖ" => hF.gauge hL`,
  `"ⓥ" => (π * ρ ^ 24) ^ 𝔰.k * ρ ^ (9999 * 𝔰.n)`, `"ⓒ" => hF.isCut_complexData`, `"ⓢ" => 𝔰.scaledVolumeRatio`,
  `"ⓨ" => ‖(y : ℂ)‖`). The names resolve at the use site (hF, hL, y must be in scope). Use NON-letter tokens (circled
  ⓐ..ⓩ): Greek/Fraktur/script letters are identifier chars, so `𝔇.foo` would lex as one identifier. These all parse:
  `ⓓ.formMajorant j p q F x`, `ⓖ.IsHead j p`, `↑ⓓ.levelUnit⁻¹`, `ⓨ⁻¹ ^ K`, `min 1 ⓨ⁻¹ ^ 6`, `Gauge ⓓ`, `formMajorant_sq_le ⓖ ⓒ hj`.
  I left fixed statements untouched (I don't know whether the fixed check compares text).
- Fixed: structure IsCutBessel, defs positionBall/dyadicShell/formConst, measurableSet_positionBall, isCut_complexData,
  mul_pow_four_le_s, exists_gauge_isHead, isShell_dyadicShell, formConst_mul_setLIntegral_compl_positionBall_le,
  lintegral_formMajorant_ne_top, norm_floorForm_le. Deleted the unused norm_leadingMinor_le_of_besselOrbitalIntegral_ne_zero.
- My helpers (ns New.Floors.IsCutBessel): `o1 hF : 1 ≤ ρ`; `mG hF hL : z ∈ (hF.gauge hL).ofSize i ↔ ‖z‖ ≤ L ^ i` (Iff.rfl);
  `vE hF : hF.complexData.volumeExponent = s`; `pN` pairingNormSq ≤ haarRatio^2*card I; `dV` HasDeepVector (ofReal τ^2)⁻¹
  from `x ∉ positionBall 𝔰 T`, `L^(11n) ≤ T`, `T⁻¹ ≤ τ/2`; `fM` FloorMassLe j (ofReal V) 1; `oM` 1 ≤ ofReal V;
  `fL` = old formConst_mul_lintegral_le.
- Inlining single-use helpers (statement+body) into the sole caller passed twice: the support lemma went into the
  `by_cases!` branch, and the final shell bound went after `refine ofReal_le_ofReal ?_`. Keep the type ascription in
  `have hH : L ^ n ^ 6 ≤ ρ ^ n ^ 6 * H := hP R hm` when H is a `set` var, so that later grw/calc steps match.
- `have h := term` with no type annotation worked for `hF.o1.trans hL`, `y.norm_pos`, `exists_add_of_le h`.
  `simp [h0] at this; rwa [this, mul_zero, norm_zero, mul_zero]` turned `‖floorForm‖ₑ ≤ hd * ∫⁻ 0` into `floorForm = 0`.
- Replacing a helper iff lemma with an inline `simp only [IsHead, hF.mG, Units.val_inv_eq_inv_val, norm_inv, pow_one,
  exists_prop]` worked even under `∃ hL : ρ ≤ L, ...`. `grw [mP (mP (h R ..) this) (le_max_of_le_left this), wS K ..]`
  (implicit args left as mvars) followed by `exact le_of_eq (by ring)` worked.
## New/Spanning/Frames/RealBandLimits.lean (done: 49.6k -> 24.1k bytes; checks 2 and 4 passed)
- Fixed: defs normalizedCellIntegral (keep `variable (F) in`), quotientPairing, theorem
  exists_hasLocalBounds_of_isCutBessel. Keep `variable [Nonempty I]` AFTER the fixed defs (instance vars
  would otherwise get included in the defs and change them). Moving quotientPairing up was fine.
- **Global `set_option hygiene false` (no `in`) followed by many `local notation "ⓓ" => hF.complexData`
  lines works** (saves ~25 chars per notation vs `... in`). Notations used: ⓓ ⓒ ⓗ(haarRatio) ⓚ(formConst)
  Ⓝ(normalizedCellIntegral F) ⓦ(weylElem 𝔰.ϱ) ⓧ(cellChart 𝔰 𝔰.ϱ) Ⓖ((𝔰.middleGram (1:ℂ)).G) ⓑ(besselQuotMeasure)
  ⓠ(quotientPairing) ⓘ(b⁻¹ ^ 12) Ⓜ(hF.complexData.groupMeasure) ⓝ(card I). Dot access `ⓒ.foo`, `ⓑ.map c` fine.
  Don't put notation names in `rw [quotientPairing]` lists (need the identifier).
- Inlined ~12 non-fixed lemmas into the fixed main theorem as `have`s (biggest gain: lemmas restating the main
  theorem's long hypotheses). Added `set_option maxHeartbeats 0 in` before the fixed theorem: accepted.
  Kept separate: general lemmas (Minkowski, a numeric `n r` bound) and the `seal Finset.sum in` lemma.
- Renaming hyps to 1-2 chars plus anonymous `have :` for facts used only by gcongr/linarith/positivity/fun_prop
  (they find shadowed `this✝` too) passed.
- LAYOUT PITFALL: `exact f (by simpa ... using` + continuation on the next line at a SMALLER column -> parse error
  ("expected ')'"). Keep such mid-line `by` blocks on one line.
- FAILED: replacing a `_ ≤ <long expr> := by gcongr` calc step with `grw [h9, hρ]` (then the next `ac_rfl` failed;
  the goal's form differed, maybe the gauge's implicit L is not syntactically ρ). Keep gcongr steps.
- Worked: `rw [← ofReal_le_ofReal_iff (by positivity), ofReal_norm, enorm_mul]; grw [enorm_floorForm_le, hd, one_mul,
  ← lintegral_add_compl _ (measurableSet_positionBall (explicit T)), mul_add]; exact (add_le_add h6 h7).trans (by grw ..)`
  with h6/h7 stated using let-bound c, C, Φ (defeq through lets is fine); `grw [setLIntegral_const, hv,
  mul_pow (ENNReal.ofReal x), ← hm, hα]; exact le_of_eq (by ring)` instead of a 3-step calc;
  `exact le_trans (le_of_eq (by ring)) (mul_le_of_le_one_left (by simp) hK)`; passing `(by grw [..])` as a hypothesis
  argument whose type is fixed by unifying the lemma's conclusion; `obtain ⟨k, k', rfl⟩ := cartan_decomposition ..`
  without the type ascription; a single-use `where`-proved structure lemma inlined as `{ f := .., g u hu y := by .. }`;
  `let c y := ⟪F y, F (y * x)⟫_ℂ`, `let Φ x := ..`, `have jf {i} (hi : i ≤ 𝔰.ϱ) p q : J i p q = .. := ite_eq_left hi`;
  `generalize 𝔰.n = n, 𝔰.r = r at h4 h3 ⊢`; `rw [cellDensity, ite_eq_right (lt_irrefl _), toReal_ofReal (by positivity),
  posPart_def]` directly on a bigger goal instead of a separate `density_eq` have.
- Useful lemmas (ns New.Floors.IsCutBessel): `hF.norm_floorForm_le hj y hω h_local` (wave/heads decay, inline it with
  `Γ.formIntegrandL1Norm_sq_le_of_char ⓒ hi hp trivial fun _ _ ↦ rfl` / `.._of_heads ⓒ hi hp trivial rfl (by simp)`),
  `hF.gauge.integral_psi_mul_floorForm_succ ⓒ ⟨i, h⟩ ⓚ ξ (hF.lintegral_formMajorant_ne_top h.le)`, `hF.o1 : 1 ≤ ρ`.
## New/Spanning/Frames/TopCorrelation.lean (done: ~36k -> ~25k bytes; check 1 failed on 1 line, checks 2,3 passed; subtree 376900)
- Bash only allows `./rcx check` (no grep/cp/ls). Use the Read tool to inspect files. Be careful with Edit replace_all:
  `"h_int "`->`"hi"` ate the space, and occurrences followed by `)`/`.`/EOL were left unchanged. Replace the bare token instead.
- **Section variables for non-fixed helpers:** with `variable {F} (Z : F.IntermediateGroup) (p q : ℕ → Aˣ)` in scope,
  drop `{F : PlaceData ι T (m + 1)} (Z ..) (p q ..)` from helper headers. Call sites `iS Z p q hl` stay the same because
  section vars come first. Without `omit ... in`, extra unused instance vars get included. That was fine (only a linter warning).
- Inlined a once-used generic lemma (`identDistrib_unfoldedPairing`, whose statement has `let`s) into the caller as
  `have h_law : IdentDistrib Φ Ψ (..) M₆ := by <old proof>`, since the caller already had the same `let Φ Ψ`. It worked, also with φ
  a `let` (fun_prop used `hφ : Measurable φ` in context). Also inlined a 4-fold Fubini helper as 4 `rw [integral_prod_symm _ hΨ, ..
  hΨ.integral_prod_right ..]` with `hΨ : Integrable Ψ M₆` (M₆ a `let`; the unifier unfolds it).
- FAILED: after inlining a generic `∃ y, W y ≠ 0 ∧ W (γ⁻¹ * y) ≠ 0` lemma with concrete γ = `weylElem p * l⁻¹`, `simp [h0 y hy]`
  failed: simp first rewrites `(a * b)⁻¹` with `mul_inv_rev`, so the hypothesis no longer matches. Fix: `simp only [h0 y hy]; simp`.
- Worked: `exact ⟨gauge (star α * α) (by simpa using hp.self_of_nhds 0 (Nat.zero_le _)) (by simp [mul_comm]), hp, hq⟩`
  where `hp : ∀ᶠ r in nhds p, B α r` with a `let B` that is defeq to `Γ.IsHead`. No `simpa only [isHead_iff]` needed.
- Worked: `(frameGram_diag_mul (h hk) (g * x)).2.trans (frameGram_diag_mul (h hg) x).1` instead of two restated haves;
  `Z.2.2 c.out.2 : ↑c.out ∈ unitaryLevel integers 1 _`; `obtain ⟨h1, h2⟩ := Subgroup.mem_inf.1 hk`.
- Kept the type annotations on `obtain ⟨..⟩ : ∃ k ∈ T.floorGroup i, .. := exists_ne_zero_of_ae (ae_descConv_mem ..) hy` and
  on `IsOpen (F.congruenceSubgroup : Set T.G)` (needed for unification with `.preimage (by fun_prop)`).
- Fixed here (ns New.Floors[.IntegralPlace.IsLargeLatticeData]): `exists_gauge_isHead p q : ∃ Γ : Gauge F, (∀ᶠ r in nhds p,
  Γ.IsHead 𝔰.ϱ r) ∧ ∀ᶠ r in nhds q, Γ.IsHead 𝔰.ϱ r` (use as `h.exists_gauge_isHead p q` to fix F),
  `besselOrbitalIntegral_congr μ (h_eq : ∀ y, W y ≠ 0 → W (γ⁻¹*y) = W (γ'⁻¹*y))`, `PlaceData.besselVector_mul_left Z
  (hk : k ∈ besselH ⊓ F.congruenceSubgroup) x`, `sum_sum_mul_integral_nonneg`, `lintegral_ofReal_re_sum_sum_mul`,
  `exists_step_function_extension`, `integrable_inner_scaledOrbitalIntegral Z p q hl`, `floorForm_top_eq_integral Z p q ξ`.
## New/Spanning/Frames/TopFloor.lean (done: passed on check 2 (370997), check 3 after renames (370330); 1 check unused)
- **CHECKER RULES LEARNED (important):** fixed theorem statements are compared TEXTUALLY: moving binders into `variable`
  (even when the elaborated type is identical) gives "statement of X changed". Keep the fixed headers verbatim, binders too.
  Docstrings on fixed defs CAN be dropped, EXCEPT: `open scoped Classical in` + def with no docstring -> "missing target
  def:..."; putting `/-- -/` between `open ... in` and `def` fixed it.
- Biggest wins: drop all docstrings/comments/module doc; drop `obtain ... : <restated type> := lemma args` ascriptions
  (use `obtain ⟨..⟩ := lemma args`); inline single-use helper lemmas into `·` bullets (`replace hl := hCf hl` to adapt);
  rename long local hyps (`h_pairing`->`hP`) with Edit replace_all. WATCH SUBSTRINGS: `f_eq`->`fe` broke `le_of_eq`.
- Non-fixed helpers can use section vars (`variable {F} (Z) (p q)`): call as `fpo Z p q hl`. A helper that must be usable
  inside a lemma with its own `{A : Type} ...` binders (no IntegralPlace instance) must NOT pick up `[P : IntegralPlace A]`:
  declare it before the `variable [P : ...]` line (split the variable lines, same order so fixed defs are unchanged).
- Fixed here: `PlaceData.fiberPairing Z p q e` (dite on `∃ l ∈ floorGroup ϱ, orbitPoint top l = e`), `headSumNormSq Z R ω l`,
  `lastEntryDensity π Z p q`, `orbitPoint_mem_lastVectorQuadric hl`, `two_le_card` (use `h.two_le_card`),
  `exists_step_function_eqOn_fiberPairing Z p q : ∃ Φ, HasCompactSupport Φ ∧ (∀ᶠ v in nhds 0, ∀ x, Φ (x+v) = Φ x) ∧ (∀ k ∈
  besselH ⊓ F.congruenceSubgroup, ..) ∧ ∀ e ∈ lastVectorQuadric T, Φ e = fiberPairing Z p q e`,
  `integral_lastEntryDensity`, `continuous_lastEntryDensity`, `sum_lastEntryDensity_nonneg(_and_eq_inv_mul_lintegral)`.
- FAILED: `· simp` to close `μ K * ∑ θ : i, f θ ≤ ..` for `IsEmpty i` (from `obtain _ | ⟨⟨θ₀⟩⟩ := isEmpty_or_nonempty i`);
  keep `rw [univ_eq_empty, sum_empty, mul_zero]; exact zero_le`.
- Worked: a `by simpa .. using h` inside a lambda argument of `refine` (the by-block runs after unification with the goal).
  Did NOT risk the same inside a `rw [lemma (fun .. ↦ .. (by ..))]` (the term is elaborated before the goal is known).
