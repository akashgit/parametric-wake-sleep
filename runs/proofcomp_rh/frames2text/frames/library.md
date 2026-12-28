# Library

## Checker behaviour (learned on New/Spanning/Frames/Lengths.lean)
- `rcx check` takes ~10-20 min: run it with `run_in_background: true` and a big timeout.
  Bash allows only plain single commands (no `cd`, `&&`, pipes into other cmds, grep/ls denied);
  use Read for files.
- Fixed-theorem statement check is TEXTUAL (binders + type, whitespace-insensitive). Moving a
  lemma's own binders `{A : Type} {𝔰 : Shape} ...` into `variable`/`omit` sections => "statement
  of X changed" even though elaborated type is identical. Keep each fixed signature token-for-token;
  only proofs are free. (`omit [StarRing A] in` before a lemma that had it originally is fine.)
- Docstrings/comments, module doc, `noncomputable section`/final `end`s can be dropped (defs
  that are explicitly `noncomputable def` keep their keyword). Unclosed namespace at EOF was OK.
- context.lean may be empty ("no imports from this part"): then lemma names from the imported
  library are unknown — keep proof skeletons, golf only locally.

## Lemmas in New/Spanning/Frames/Lengths.lean (namespace New.Floors; Size lemmas in New.Floors.Size)
- `Size T` structure fields: `ofSize`, `mul_mem_ofSize`, `sum_mem_ofSize` (card ≤ 𝔰.r+1),
  `neg_mem_iff_and_star_mem_iff` (put in simp set: gives -x/star x ∈ ofSize i ↔ x ∈ ofSize i),
  `zero_one_mem_ofSize i : 0 ∈ _ ∧ 1 ∈ _`, `splitGram_and_inv_mem`.
- `mem_ofSize_mono (h : α ∈ S.ofSize i) (hij : i ≤ j := by lia)`, same for `HasMatrixSize.mono`,
  `mem_vecsOfSize_mono`; `sub_mem_ofSize : α-β ∈ ofSize (i+1)`; `neg_mem_ofSize`, `star_mem_ofSize`,
  `dotProduct_mem_ofSize (hw : ∀ a, v a ≠ 0 → w a ∈ ofSize i) (hv : v ∈ vecsOfSize j) :
  w ⬝ᵥ v ∈ ofSize (i+j+1)`, `HasMatrixSize.mulVec/mul/sub/one/inv`, `hasMatrixSize_splitGram`,
  `form_mem_ofSize : star v ⬝ᵥ T.splitGram *ᵥ w ∈ ofSize (i+j+3)`, `det_mem_ofSize`,
  `adjoint_apply_mem_ofSize`, `lengthLeAt_one_iff`, `lengthLeAt_mulVec_iff`.
- `CongrBelow l ω ω' := ∀ k, l ≤ level k → ω' k = ω k`; `IsOrthogonalBelow l ω := ∀ b : Fin ϱ,
  b < l → ω (eStar b) = 0`; lemmas `.refl/.symm/.trans/.apply_eStar/.smul/.mulVec/.sub_smul/
  .form_eq_left/.form_sub_form`, `IsOrthogonalBelow.of_congrBelow/.smul/.mulVec/.congrBelow_mulVec`,
  `le_level_eStar b : ϱ ≤ level (eStar b)`, `weylRatio`, `coe_weylRatio` (diagonal), `weylRatio_inv`.
- Imported (FloorGroups) names seen: `oppositeIndex_involutive_and_floorOf_level k`,
  `floorOf_level_cases k` (use with grind), `partialUnitriangularGroup_mulVec_eStar`,
  `mem_partialUnitriangularGroup`, `unipotentBelow_mulVec_apply`, `U.form_mul_inv_eq x`,
  `IsHermitianUnit.isUnit`, `weylElem`, `weylOn`.

## Golf patterns (all VERIFIED to compile in Lengths.lean)
- Tactic proofs `intro k hk; ...; exact f ... (by grind ...)` -> term `fun k hk ↦ f ... (by ...)`.
- Inline single-use `have h : T := t` when the use site fixes the type by unification
  (expected-type propagation works well: `S.mul_mem_ofSize`, `mem_ofSize_mono` with autoParam
  `by lia`, nested `fun b ↦ ...` args all elaborate fine).
- `obtain rfl | h := eq_or_ne i k <;> simp [..., *]` to merge near-identical simp branches.
- Matrix entries: `(X * Y) a b` is defeq to `(fun j ↦ X a j) ⬝ᵥ (fun j ↦ Y j b)`, so
  `dotProduct_mem_ofSize ...` can be given directly without `rw [mul_apply']`.
  Same for `w ⬝ᵥ v` vs `∑ a, w a * v a` (`S.sum_mem_ofSize (by simp) fun a ↦ by ...`).
- Long `have h3 : LHS = RHS := by simp only [...]; ring` + `rw [h3]; exact e` ->
  `convert (e : _ ∈ S.ofSize (i + j + 6)) using 1` then `simp only [...]; ring`
  (ascription pins the size so convert leaves just the element equation).
- `have : f x = 1 := by simp [hf]; simp [this]` -> `simp [hf]` directly.
- `obtain ⟨h1, h2, h3⟩ : <restated type> := lemma k` -> drop the restated type (it was verbatim).
- Inlining a 2-use helper (`sfm`) whose body is one term saved ~90 chars.
- `have e : card {..} = <simp result> := by simp [...]; lia` -> `simp [...]` on the goal, then `lia`.
- Nested inline: `dotProduct_mem_ofSize hw fun m ↦ dotProduct_mem_ofSize hw' hv'` works
  (sizes are fixed by unification, the outer `mem_ofSize_mono` autoParam closes the bound).
- Budget strategy that worked: check 1/2 = strip docs + safe golfs (find statement problems),
  check 3 = bundle of moderate golfs, check 4 = 1-2 high-confidence golfs; keep each edit
  separate and revertible so a failed last check can fall back to the last passing version.
- Lengths.lean result: subtree 503747 (docs stripped) -> 503159 after golfing.
- Typical yield: stripping docs ~60% of file; proof golf a further few hundred chars.

## Learned on New/Spanning/Frames/Levels.lean (PlaceData, floorMeasure, groupMeasure)
- **`instance:` entries in fixed.json are checked like DEFINITIONS: the body must be verbatim**
  (`<;>` instead of the original two lines => "definition instance:: changed"). Keep instance
  bodies exactly, inner `--` comments included (not tested whether comments may go).
  Structures and defs passed with their docstrings and field docstrings removed.
- The checker reports statement/definition problems ("REJECTED") and still prints a subtree size;
  a build failure would presumably be reported separately.
- **Renaming is a big, safe win**: free (non-fixed) helper lemmas -> `zA..zH`, local `have`s ->
  2-character names (`k1`, `o3`, `p5`...), `let avg` -> `w`. Saved about 900 chars here. Use Edit
  replace_all, longest names first when one is a substring of another (h_formula before h_form,
  h_commute before h_comm, h_left before h_le). Never replace-all a name that is also a binder
  in a fixed statement (e.g. `hρ_right`, `hf_inv`, `h_eq`): edit those occurrences one at a time.
  Pitfall: a pattern with a trailing space ("h_le ") drops the space and misses `h_le,`.
- Unused section `variable`s ({ν ρ} [SFinite ν], {s}, {S}, (b)) can go when every lemma
  re-binds them. `omit [...] in` before free lemmas can go too.
- Golfs VERIFIED here: term-mode field projections `F.field.2.1 s hs` in place of
  `obtain ⟨-, h, -⟩ := ...; exact h s hs`;
  `hμ ▸ e` for `lintegral (floorMeasure l) f = lintegral μ Φ` (hμ : floorMeasure l = μ);
  `obtain ⟨a, b⟩ := Subgroup.mem_inf.mp hs` (no type); dropping the restated type in
  `obtain ⟨γ, hγ, ν, hν, rfl⟩ : ∃ ... := lib_lemma h` (Lib exists-lemmas matched verbatim);
  `obtain ⟨i, hij⟩ := Nat.exists_eq_add_of_le hj`;
  `obtain ⟨f, ..⟩ := exists_pos_lintegral_lt_of_sigmaFinite μ top_ne_zero` (no type);
  `rw [show X = Y by tac, ...]` in place of a single-use `have`; `simp [show a = b by lia, ...]`;
  `linear_combination c * Ring.inverse_mul_cancel _ t.isUnit.star` (proof term inline);
  `(by simpa ... using hρ)` inline as an argument whose type is fixed by the call;
  `(ae_lt_top (by fun_prop) hf_int.ne).mono fun g hg ↦ ?_` inline;
  `rw [..., (commute_weylElem hs).inv_left.eq]` inline; `(lemma hn).1` in place of
  `obtain ⟨h, -⟩`; `rw [ih (by lia) hu, ...]` with ih generalized over implicit args;
  `fun_cases floorMeasure` then `all_goals simp_all [F.field.1, ae_measureH_mem_besselH]`
  (closes the 3 non-first cases without naming the hypotheses);
  `exact fun h ↦ F.zG a (by rw [...])` for `≠` goals; inlining a single-use helper as a
  `have hI : Injective .. := by ...` inside the one lemma that uses it.
- Lib names seen (FloorMeasures): `descConv`, `ascConv`, `descConv_add`, `descConv_succ`,
  `heisenbergMeasure`, `weylLaw`, `ae_mem_mconv`, `ae_descConv_mem`, `mconv_comm_of_ae`,
  `floorGroup_eq_bot`, `exists_floorGroup_mul_unipotentBelow`,
  `exists_floorGroup_mul_floorUnipotent`, `heisenbergMeasure_mconv_dirac` (a conjunction),
  `exists_factor_orbitPoint`, `isDisintegration_floorVolume`, `ae_mem_floorUnipotent`.
- Levels.lean result: 501647 (docs stripped, before fixing the instances) -> 501394 -> 501098
  -> 500193 after the renames (check 4 OK). Renaming beat all other proof golfs put together.

## Learned on New/Spanning/Frames/TwoGauges.lean (GaugesDifferLe, heads, Cramer)
- Lean reports EVERY failing declaration in one build, but inside one tactic block it stops at
  the first failing tactic (later lines are unchecked). Errors inside a nested `have .. := by`
  don't stop the outer block. So one check can test many independent golfs at once.
- VERIFIED: `theorem` -> `lemma` on a fixed theorem is accepted. `namespace New.Floors.Size`
  in place of `namespace New.Floors` + `section` + `namespace Size`; merged `variable` lines;
  no `end`s at EOF. Free helpers can use the section variables instead of rebinding them.
- VERIFIED golfs: `obtain ⟨f, hf, hfl⟩ := hg` straight through defs (InducedLengthLe,
  HasShortDual, AgreesModulo nested in one flat pattern); `h _ _ hO hL` applying a
  GaugesDifferLe hypothesis, result obtained without a type; `have hμ := lemma ...` then
  `rw [U.form_mulVec_mulVec, U.form_mulVec_mulVec, X.form_sub_form ..] at hμ` in place of a
  restated `have` type; `convert (big_term : _ ∈ S.vecsOfSize (n)) using 1` +
  `simp only [hω₀, mulVec_add, mulVec_sub, mulVec_smul]; module` (no `set M` needed);
  `convert form_mem_ofSize hfl hl using 1; rw [...]; simp`; `fun i ω hω _ ↦ ⟨_, proof, by simp ..⟩`
  for GaugesDifferLe/AgreesModulo witnesses fixed by a later component; `_` for the size in
  `have h4 : S.HasMatrixSize _ (↑(s⁻¹ * (s * g)) : Matrix ..) := A.mul B` (keeps the nlinarith
  goal the same); `h4.mono (j := 60 * 𝔰.n ^ 2) (by nlinarith)`; `choose q1 q2 q3 using fun a ↦
  lemma (a := a) hK ...` (named section var arg); `fun a h ↦ hg a (by lia)` in place of
  `ha.trans hj_lt`; `refine mem_ofSize_mono (i := ..) (inner _ hl (fun a b ↦ ?_) fun b ↦ ..)`
  without the `(by lia)` autoParam; lemmas inlined into `rw [...]` args:
  `det_of_isLowerTriangular L fun b d (hbd : b < d) ↦ by simp [...]` (explicit `L`, not `_`!);
  inlining a whole single-use Cramer helper (statement ~400 chars) into its one caller.
- FAILED: `Pi.single (eStar a) 1 - M *ᵥ Pi.single (eStar a) 1` written without the
  `(1 : Matrix ..) *ᵥ` (simp normal forms then differ; probably eStar's type/DecidableEq);
  `simp only [mulVec_single_one, transpose_apply]` then `rw [← Units.inv_mul_cancel_left P x]`
  (pattern not found). Safe version: `set P : Aˣ := ∏ ..` then
  `rw [show (M *ᵥ Pi.single (eStar a) 1) i = P⁻¹.val * (P.val * M i (eStar a)) by simp, ← h10]`.
- Lib names seen here: `leadingMinor_frameGram_partialUnitriangularGroup_mul hξ hξ' x hj`,
  `leadingMinor_frameGram_weylElem (T := T) hj p (j := ⟨l, _⟩) hl`, `splitGram_mulVec_apply`,
  `floorOf_besselFrame`, `U.form_mulVec_mulVec g v w`, `U.form_mul_inv_eq x`,
  `inverse_star_unit`, `det_eq_one_of_unitriangular (lev := id)`, `det_of_isLowerTriangular`,
  `partialUnitriangularGroup_apply_eStar hs hb _ hne`, `mem_partialUnitriangularGroup`,
  `Units.inv_mul_cancel_left`, `mulVec_single_one`, `Fintype.sum_of_injective` (open Fintype).
- TwoGauges result: subtree 497186 rejected (2 errors) -> 497163 OK at check 2 -> 496928 OK at
  check 3 (two single-use helper lemmas `zB` weylElem-inv bound, `zC` s⁻¹ bound inlined into
  `hasMatrixSize_of_isHead` as `have`s; saved ~235 chars). Check 4 tried: replacing a restated
  `have hi : HasMatrixSize (..) ↑s⁻¹ := by ...; simpa only [sub_sub_cancel] using
  HasMatrixSize.one.sub h3` with `have hi := HasMatrixSize.one.sub h3; rw [sub_sub_cancel] at hi`
  + renaming ω₀/hω₀o/... to w/ho/.... -> 496785 OK (check 4, final). Both golfs VERIFIED.
- Strategy that worked: check 1 = everything aggressive (errors localized), check 2 = fixes
  (revert only the failing golfs to the original form), checks 3-4 = further bundles, keeping a
  backup of the last passing text (Write a .txt copy; `cp` needs approval).

## Learned on New/Spanning/Frames/Correlations.lean (Gauge, IsPairingKernel, partialCorrelation)
- **Merging the file's 3 `section`/`variable` blocks into one PASSED** (~500 chars saved): after the
  fixed defs (explicit `(F : PlaceData ι T m)`), write `open Sum Set Size` +
  `variable {F} {i j l : ℕ} {a : Fin 𝔰.ϱ} {Γ : Gauge F} ... {k : T.G → T.G → ℂ} {d : T.G}` and
  move all later lemmas (incl. `namespace IsPairingKernel`) into the same `namespace New.Floors`.
  The checker does NOT compare implicit-argument ORDER or explicit→implicit via `variable {F}` for
  theorems (only the declared text). Renaming a section var (R → A) is fine. Keep lemmas whose
  statement has the explicit-F (e.g. `Gauge.one_le_loss (Γ : Gauge F)`) before `variable {F}`.
- `omit [Place A] in` matches a NAMED instance variable `[P : Place A]` (matched by type).
- Do NOT name helpers zA..zH here: Levels already has `PlaceData.zA..zH`, so with `open PlaceData`
  a new `zA` would be ambiguous. Used `wA`, `wB`.
- Dropping `Filter`, `HyperbolicBasis`, `Finset`, `PlaceData` from `open` lines was fine (unused).
- VERIFIED golfs: term-mode `let ⟨ξ, hξ, h⟩ := h_near; ⟨ξ, .., h⟩` and `fun ⟨η, hη, h⟩ ↦ ..`
  straight through a Prop def (`IsNear := ∃ ξ ∈ R j, ξ * g ∈ box`); a whole lemma as term mode:
  `let ⟨..⟩ := h` newline `have h5 : T := ..` newline `have hc (k) : T := fun i ↦ by ..` newline
  `⟨⟨_, ..⟩, ..⟩`; `hs.1`/`hs.2` for `hs : s ∈ H ⊓ K`; `calc _ = X := by rw ..` (first LHS `_`);
  `(e.symm).trans_le (lintegral_mono ..)` to merge two calc steps; inlining a `have h_ae` as
  `(ae_descConv_mem ae_floorMeasure_mem).mono fun x hx h ↦ ..`;
  `rw [partialCorrelation, quotientMeasureFrom_eq_succ_mconv, integral_mconv hk.wB,
  integral_integral_swap]` then `· simp only [partialCorrelation, mul_assoc]` /
  `· exact hk.wB.comp_measurable measurable_mul` (rw leaves the Integrable side goal; passing the
  `comp_measurable` term directly to `integral_integral_swap` would need HO unification);
  `(hk.wB.comp_measurable measurable_mul).integral_prod_right` with no ascription; one helper
  with implicit `{g y l}` replacing two; merging two `simpa`s into
  `simpa [partialCorrelation, descConv, h, hk.conj_eq_self s hs.2] using hk.equivariance h3 h3 g y`;
  `convert (closed.mul_right_of_isCompact hK).measurableSet using 1` +
  `exact Set.ext fun g ↦ ⟨fun ⟨ξ, hξ, h⟩ ↦ ⟨ξ⁻¹, inv_mem hξ, _, h, inv_mul_cancel_left ξ g⟩,
  fun ⟨ξ, hξ, x, hx, e⟩ ↦ ⟨ξ⁻¹, inv_mem hξ, by simp [← e, hx]⟩⟩` (no `open Pointwise`);
  `by simpa [mul_assoc]` for `η * ξ⁻¹ * (ξ * g) ∈ S` from `η * g ∈ S`; `rw [show X = Y by tac]
  at h`; `fun k hk ↦ by rw [..]` for CongrBelow goals; `rw [.., (wA.mulVec hs le_rfl)
  .congrBelow_mulVec hν k hk]`; `have := hk.measurable; .integral_prod_right (by fun_prop)`.
- FAILED: `fun_prop` cannot prove `AEStronglyMeasurable f μ` directly; keep
  `Measurable.aestronglyMeasurable (by fun_prop)`.
- PARSE PITFALL: `by simpa using f` newline `(args)` at a LOWER column => "unexpected token '(';
  expected '⟩'". Keep an application on one line inside nested `by` blocks.
- Kept on purpose: `have h1 : MeasurableSet {g : T.G | ..} := measurable_mul_const c ..` (rw of
  `mconv_apply_eq_lintegral h1` needs the setOf form, not a preimage); `have : k ≠ inl a := ..`
  as an fvar for simp (a lambda's inferred type is `_ → False`, so simp would treat it as conditional);
  `(hk.lemma (l := l))` in a simp set (stops it from unfolding forever).
- Correlations result: check 1 one parse error; check 2 OK 492740; check 3 492631 + 1 fun_prop
  error; check 4 = check 3 with that line reverted -> OK 492664 (final). File 567 -> 284 lines.

## Learned on New/Spanning/Frames/QuadricVolumes.lean (sections, Heisenberg integrals)
- **BEST TRICK: trial copies.** Keep the safe proof in the fixed lemma and add full copies of it
  under free names (`zvA`, `zv1`, ...) that carry the risky golfs (one golf per copy). Errors are
  reported per declaration, so one check tests 3-7 alternatives at once. On the next check move the
  passing golfs into the real lemma and delete all copies (copies only inflate the score).
  Copies can drop the `:= by ...` default args (just plain hypotheses).
- First look at fixed.json for lemmas that are NOT fixed and NOT used in the file: delete them
  (here `PlaceData.lintegral_floorQuadricMeasure_eq` + its helper, ~1000 chars).
- `seal Finset.sum in` before a helper was NOT needed (the copy without seal passed).
- Inlining a single-use helper whose statement was long (~600 chars): inside the caller's
  `gcongr with v` block do `rw [show D *ᵥ v = u.val • v by simp [D, smul_mulVec]]` and paste the
  helper's proof. To close `Φ x ≤ χ y` where `χ` is a `let`-bound indicator (rw can't see through a
  let fvar): `exact h.trans_eq (indicator_of_mem hm (C * Ψ ·)).symm` (give the function explicitly;
  `_` fails because `?f x` with `x` in the context is not a pattern).
- VERIFIED: global `open ... BesselIndex` instead of 3x `open BesselIndex in`; `have h1 (x) : ..`
  (binder without type); `fun k ↦ h (inr (inl k)) (by simpa [level] using hl)` as a simp arg;
  `IsOrthogonalBelow.congrBelow_mulVec (fun b hb ↦ qC hn (by simpa using hb)) (inv_mem hν)`;
  `obtain ⟨l, _, hl, h1⟩ := Γ.exists_blockKernel` (no type; `_` keeps the instance hyp);
  `obtain ⟨h1, h2⟩ := hn` for `hn : n ∈ floorUnipotent a`; dropping the restated type in
  `obtain ⟨h4, -, h5⟩ := head_entries_mem_ofSize ...` (keep the `have h3 : .. ∈ F.boxSet` that
  fixes the implicit g); `exact ⟨volume, .., fun blk h j ↦ lem (..) (by grw [..])⟩`;
  `exact (h2.mul Γ.splitGram_and_inv_mem.1).mulVec h` (size 1+1+1 defeq 3);
  `calc _ ≤ ..` everywhere; `rw [.., show X = Y by simp [..], ..]` for single-use haves.
- VERIFIED: `grw [volume_ofSize_le, ← pow_mul, ← pow_add]` then
  `exact pow_le_pow_right₀ Γ.one_le_loss (by nlinarith [Nat.mul_le_mul h1 (Nat.le_succ (j + 1))])`
  replaces a `set d` + 3-step calc (~250 chars).
- VERIFIED: replacing `have h1 : <long lintegral ≤ 1 * B'> := by refine lem .. (fun t h ↦ ?_) ..`
  + `grw [h1]` by `grw [lem (j := j + 1) (C := 1) (B := B') u hI (fun t h ↦ ?_) (by simp ..)]`;
  the main goal comes FIRST after grw (`· simp ..`), then the `?_` goal.
- FAILED: `zero_le _` ("Function expected": `zero_le` has implicit args now; use `by simp`).
- Names: `skewMeasure_le_of_sub_mem`, `heisenbergElem_inv`, `heisenbergElem_mulVec`,
  `mem_vecsOfSize_of_congrBelow_heisenbergElem`, `head_entries_mem_ofSize`, `map_mulVec_volume`,
  `card_subtype_succ_le_floorOf_eq`, `lintegral_eq_mul_lintegral_map`, `isSolvedIn_volume`,
  `IsDisintegration.isSolvedIn_quadricMeasure`, `apply_eq_one_apply_of_mem_floorGroup`.
- Helpers named `qA..qD` (Levels has zA..zH, Correlations wA/wB).
- FAILED: inlining `have h3 : (n*ν)⁻¹ * (n*ν*y) ∈ F.boxSet := by rwa [..]` as `by rwa [..]` inside
  the anonymous-constructor arg of `head_entries_mem_ofSize` (implicit g not yet known when the
  rw runs). Keep haves that fix implicit args of a later lemma call.
- FAILED: `obtain ⟨..⟩ := lemma ..` where the restated type is what pins implicit args; check per
  case with a copy.
- QuadricVolumes result: check 1 OK 495697 (incl. 2 copies); check 2 one failing copy (492737
  with copies); check 3 one failing copy; check 4 clean OK **488065** (file 558 -> 315 lines).
  Workflow: checks 1-3 = safe main + trial copies, check 4 = adopt the passing copies only.

## Learned on New/Spanning/Frames/QuadricPlancherel.lean (Plancherel, Parseval, Heisenberg)
- Context (statements only) = QuadricVolumes. Helpers named `yA` (FourierSqNormLe helper), `yB`
  (partialCorrelation_heisenbergElem_eq_integral); trial copies `zc*/zd*/zf*`.
- **WHITESPACE IS FREE**: newline+indent costs 0, `;` costs 1. Never join lines with `;`.
- Per-declaration errors + trial copies worked again (every check had 1 failing copy and a clean main).
  Copies need no `omit` line or default args. Keep the main conservative for big single-block
  proofs (the first failure hides everything after it); try risky golfs in copies.
- FAILED: `(e : T).le` to fix the type for `grw`. A type ascription does NOT change the inferred
  type of `e` (it stays the unfolded `ite ..`), so the grw pattern was not found. VERIFIED fix:
  `(show T from e).le`.
- FAILED: dropping `classical` (simp on `indicator` then fails) and dropping a `have hΦ : Measurable Φ`
  (a `by fun_prop` autoParam of a lemma needed it from context). FAILED: `simp [lemma]` in place of
  `simp only [lemma, mul_zero, zero_mul]` (unsolved goals). FAILED: `let f := s.indicator fun w ↦
  f₀ (t⁻¹ *ᵥ w)` without the type (the coercion of `t⁻¹` to a matrix needs the expected type).
  FAILED: `.trans_eq (congrArg (_ * ·) ?_)` (type mismatch); `congrArg (HMul.hMul _) ?_` WORKS.
- VERIFIED golfs: lemma binders without types `(t x y)` when the statement fixes them; `have h (v) :`;
  `let N v : T.G := ..` (untyped binder); `have hs := lemma ..` + `have h1 := hk.equivariance
  (pow_mem hs.2 ε) hs.2 ..` (no types, no `set`), then `rw [h _ hs, ..] at h1`; `hs.2` for
  `hs : s ∈ floorUnipotent a` (a `⊓`), even inside `mul_mem hr.2 hq`; dropping restated types in
  `obtain ⟨n₀, hn₀, h⟩ := exists_ne_zero_of_ae ..` and `obtain ⟨t, ht, r, hr, rfl⟩ :=
  exists_floorGroup_mul_floorUnipotent ..`; `obtain ⟨f₀, h2, h3⟩ := exists_factor_orbitPoint b
  (Φ := fun σ ↦ ..) (by fun_prop) (by simp +contextual [..])` (an explicit lambda in place of `let κ` +
  `have` + a restated type; `h3 σ hσ` still works as a simp lemma); `· simp [h]` for
  `h : ∫⁻ .. = 0` against the goal `∫⁻ .. ≤ _`; `interval_cases ε <;> simp [..]` for `ε ≤ 1`;
  `rw [lintegral_eq_of_dirac_mconv_eq ((lem hr).2.trans (lem h').1.symm), ..]` straight on the goal
  (no `have h_subst`); `(show X = Y by tac) ▸ h_close ..` inside an anonymous constructor;
  whole fixed lemma as a term `Γ.floorMassLe_of_chart (by simp) fun _ _ ↦ ⟨1, (lem ..).trans
  (by simpa using h _), measurable_one, by simp⟩`; inlining `Function.Injective` haves
  `h4.comp (Sum.inr_injective.comp Sum.inl_injective)` as arguments.
- **BIG WIN: drop a long `have h_fourier : LHS = RHS` used only by `rw [h_fourier] at h6; exact h6`.**
  Use `h6.trans_eq (congrArg (C * ‖·‖ₑ ^ 2) ?_)`: the expected type supplies RHS, then run the same
  proof (`simp only [..]; congr 3 with σ; ..`) on the new goal (add `Fin.val_succ` to simp so that
  `↑a.succ` matches `↑a + 1`). Same idea for `simp only [h9, h10]; exact lem ..`:
  `refine ((lem ..).trans_eq' (lintegral_congr fun v ↦ congrArg (‖·‖ₑ ^ 2) ?_)).trans_eq ?_`, then
  `· <proof of h9>` and `rw [..]` + `congr 1` + `exact (lintegral_congr_ae ..).symm` (congr 1 closes
  `K' = K` when they differ only as `j + 6 + 6` vs `j + 12`). Saved ~600 chars here.
- Names seen: `exists_factor_orbitPoint b (Φ := ..) hmeas hinv`, `measurePreserving_mulVec_orbitPoint`,
  `orbitPoint_mem_vecsOfSize hσ hsize hnear`, `isNear_mul_iff`, `conj_mem_unipotentBelow`,
  `unipotentBelow_le_partialUnitriangularGroup`, `IsPairingKernel.{equivariance,
  partialCorrelation_mul_left, integrable_partialCorrelation_succ, isNear_of_partialCorrelation_ne_zero,
  partialCorrelation_eq_integral_floorMeasure}`, `FourierSqNormLe.map`, `IsSolvedIn.fourierSqNormLe`,
  `heisenbergMeasure_mconv_dirac` (∧), `dirac_mconv_heisenbergMeasure_comm`, `mul_heisenbergElem`,
  `heisenbergElem_mul/_inv`, `simpleRootSum_conj_heisenbergElem`, `lintegral_heisenbergMeasure_le`.
- Result: check 1 = 498381 (7 errors: copies + one grw); check 2 = 496738 with copies, 1 failing copy;
  check 3 = 491738 with copies, 1 failing copy; check 4 = OK 491586 WITH copies (all passed), then
  removed the copies (~7k chars) and put a passing copy's proof into a fixed lemma WORD FOR WORD
  (identical statement, so no re-check needed). File 420 -> 229 lines.
- Final-check tactic: with no checks left, only (a) delete trailing copies and (b) paste a passing
  copy's proof verbatim. Do not stitch golfs from different copies into one unchecked proof.
- More VERIFIED in check 4: `let φ w := ψ (..) * f w` (untyped, when `f` has a type),
  `have h5 : Measurable φ := by fun_prop` (no `unfold φ` needed), inlining
  `have h8 : Integrable f μ := (h6.integrable_comp h4.aestronglyMeasurable).1 (..)` as `(..).bdd_mul ..`.
  Not adopted because each sat in a copy next to other changes (see rule above).

## Learned on New/Spanning/Frames/Depth.lean (stableProducts, depth, depthWeight, heads)
- **Merged 3 sections (2 namespaces) into ONE `namespace New.Floors` + one `open` + one `variable`
  line PASSED**: union of opens `Matrix MeasureTheory Measure ENNReal Sum Set Function FloorGroups
  Size Place PlaceData Finset BesselIndex ProbabilityTheory U` (dropped TraceOne, HyperbolicBasis,
  Fintype: unused). Variable line includes `[P : Place A] ... {Γ : Gauge F} {g x y σ ξ : T.G}
  {a : Fin 𝔰.ϱ} {p : ℕ → Aˣ}`; nested `namespace PlaceData ... end PlaceData` keeps fixed names;
  then `namespace Gauge` + `variable (Γ a)` (binder update to explicit, keeps `Γ.foo a ...` calls),
  later `variable {Γ a}` for the part where they were implicit. Put Γ before a in the variable
  line so explicit-arg order (Γ, a) is unchanged. Checker accepted it (subtree ~485k -> ~472k).
- Helper names here: `kO kU kB kI kF kS kT kW kH kM kC kP kL kD kQ kG kE` (PlaceData.zA..zH exist
  from Levels -> never use z* in PlaceData; Gauge has yA/yB).
- Global `g x y` section vars let free helpers drop their `{g y : T.G}` binders (implicit, inferred).
- **FAILED**: `(h hν).antisymm (by simpa using h (y := ν * y) (inv_mem hν))` where `h {ν y}` has an
  implicit not fixed by `hν`: the by-block runs with a metavariable. Fix: `(h (y := y) hν)`.
- **FAILED**: `hn.1, hn.2` (hn : n ∈ H ⊓ K) as SIMP lemmas (wrong shape for side goals); keep
  `Subgroup.mem_inf.mp hn`. As a term argument (`inv_mem hn.1`) it worked; for safety in rw args
  use `obtain ⟨h1, -⟩ := Subgroup.mem_inf.1 hn`.
- **FAILED**: `simp only [Ψ, indicator_of_mem (lemma ..)]` when the lemma's point is written with a
  `let c` unfolded: keep `indicator_of_mem (show sectionPoint a c.val n ∈ .. from lemma ..)`.
- **PARSE FAIL**: `⟨fun b hb ↦ by simp [..],` newline `_, ..⟩` -> "unexpected token '_'". Use
  `refine ⟨.., fun b hb ↦ ?_, ..⟩` + bullets.
- VERIFIED golfs: `by_cases h0 : <long integral> = 0; · exact h0.trans_le zero_le; obtain .. :=
  exists_ne_zero_of_ae .. h0` -> `by_contra! H` + `exists_ne_zero_of_ae .. (zero_le.trans_lt H).ne'`
  + later `refine H.not_ge ?_` (saves restating the integral, twice);
  `refine (lintegral_le_of_ae_imp ae_mem fun n hn ↦ (?_ : _ ≤ RHS n)).trans ?_` replaces a long
  `have h_point (n) (hn) : LHS ≤ RHS := ..` + `grw [lintegral_le_of_ae_imp .. h_point]`;
  `refine (Eq.trans_le ?_ (h j le_rfl)).trans ?_` + `· conv_lhs => rw [..]` + `simp [..]` replaces a
  calc whose intermediate steps restated integrals; in an induction step
  `rw [succ_lemma, lintegral_mconv_symm (by fun_prop)]` +
  `refine (lintegral_le_of_ae_imp .. fun ν hν ↦ lem ..).trans ?_` + `grw [..]` replaces a 3-step calc;
  merging two calc steps `conv_lhs => rw [..]` then `rw [..]; simp only [mul_assoc]`;
  inlining a whole `have h_section` grw-chain into the main grw (`show .. by simp [c]`,
  `pow_le_pow_right₀ Γ.one_le_loss (show <ineq> by nlinarith)` as grw items);
  `convert (mem_vecsOfSize_mono (..) : _ ∈ Γ.vecsOfSize (i + 9)) using 1` + `simp [..]` replaces a
  restated `have h_eq` + rw (also after `rw [LengthLeAt]`); dropping `omit [...] in` before free
  helpers; inlining `IsShortFrom.isStable` as `⟨h_orth, _, .refl _ _, h⟩` (give the witness ω
  explicitly when only tactic blocks would determine it); dropping restated types of
  `Γ.exists_commonBound ..`, `exists_unit_smul_mem_closePairs`, `mem_vecsOfSize_of_mem_closePairs`,
  `obtain ⟨ω, ⟨o, ω', e, k⟩, hω⟩ := hc` (hc : ↑c ∈ F.stableProducts a x y);
  `setLIntegral_orthonormalPart_le (.inl rfl) (hφ.lintegral_le (17 + 4))` passed inline (no typed
  `have h_volume`); grw `[setLIntegral_orthonormalPart_le (j := 7) (hρ := .inr rfl) (..), ← pow_add]`
  + `exact pow_le_pow_right₀ Γ.one_le_loss (by lia)`; `(show j ≤ 𝔰.n from hj.step)` in grw;
  `(h1.anti hj)` for IsNear (`IsNear k g → j ≤ k → IsNear j g`); a `have h (a) : HasShortDual ..`
  feeding `on_whole_space_of_hasShortDual .. fun a _ ↦ h a` in place of a separate helper lemma.
- Lib names seen: `isOpen_closePairs_and_zero_mem_and_isCompact_closure` (∧∧), `IsCommonBound.
  {inv_volume_le, volume_le, lintegral_le, measurable}`, `exists_commonBound g hg x hx v`,
  `setLIntegral_orthonormalPart_le`, `setLIntegral_sectionMeasure_le`, `lintegral_heisenbergMeasure_le`,
  `ascConv_heisenbergMeasure_{succ,invariant,dirac_comm}`, `lintegral_mconv_{symm,dirac}`,
  `lintegral_dirac_mconv`, `lintegral_eq_of_dirac_mconv_eq`, `ae_ascConv_mem_unipotentBelow`,
  `ae_mem_floorUnipotent`, `weylElem_{succ,mul_left_comm,mulVec_eStar}`, `isNear_mul_iff`,
  `hasMatrixSize_of_isHead`, `dual_mem_vecsOfSize`, `GaugesDifferLe.on_whole_space_of_hasShortDual`,
  `.hasMatrixSize_sub_one F.star_levelUnit`, `congrBelow_sub_one_mulVec`, `conj_mem_unipotentBelow`.
- Checks 3-4 (trial copies): VERIFIED `refine ⟨_, ⟨ho w hw, ..⟩, ?_⟩` + `simp only [star_mulVec_dotProduct,
  conjTranspose_conjTranspose, IsHermitianUnit.conjTranspose_eq]` FIRST, then `rw [← form_mulVec_mulVec σ,
  ..]` (no restated `have h : .. = ..`); dropping a `have h0 : (ν *ᵥ P *ᵥ w) (inl b) = 0` via
  `rw [.., mulVec_mulVec]` + `exact mul_eq_zero_of_right _ (congrFun hw.1 b)`.
  FAILED: `invDepthWeight_mul_left` without `classical`; `measurable_depthWeight` as a bare term
  `measurable_prod _ fun a _ ↦ ..` without `change` (Type mismatch: keep `change`);
  `ho.mem_nhds (by simpa [update_eq_self_iff.2 e.symm, ..] using hk)` in place of the typed
  `have m : (..) ∈ F.closePairs := by rwa [..]` (simp normal forms of the coerced inverses differ;
  also a by-block's wrapped args at a LOWER column than `by` fail to parse).
- Result: original subtree ~485k -> 476282 (check 2 OK, with copies) -> final ≈473.2k (check 4
  only failure was the kO golf, reverted to its check-1..3 text). File 917 -> ~430 lines.
  Strategy that worked: check 1 = big aggressive rewrite (5 decls failed, all localized),
  check 2 = fixes + 2 copies, check 3 = adopt + 5 copies, check 4 = adopt + 2 small golfs, revert
  the failing one to known-good text afterwards (safe: per-declaration errors).

## Learned on New/Spanning/Frames/Densities.lean (IsCut, floorForm, formMajorant, pairing kernels)
- context.lean = Depth only. Deleted the unused, non-fixed `Place.IsBessel.besselOrbitalIntegral_besselU_mul`
  (~1.5k chars). Inlined the non-fixed `Gauge.integral_weight_mul_floorForm_succ` into the fixed psi lemma:
  `refine integrable_and_integral_succ_eq_mul_floorForm Γ hW a.castSucc (φ := fun c ↦ ψ (η * c))
  (by fun_prop) (fun _ ↦ (P.norm_psi _).le) h_fin ...`.
- Dropped the inner `section ... end` + duplicate `variable {j p q W x}` (defs keep the explicit vars) -> OK.
- **fun_prop gets measurability of `partialCorrelation`-terms from `IsPairingKernel` hyps IN CONTEXT**
  (`have k1 := Γ.isPairingKernel_frameCorrelation_one hW b`, `have k2 := Γ.isPairingKernel_frameCorrelation
  hW b p q`). Inlining them into simp args broke 3 fun_prop calls. Without a Γ: `have := hW.stronglyMeasurable`
  + `fun_prop [partialCorrelation]` proves `Measurable` but NOT `AEMeasurable`.
- by-blocks inside `rw [lemma (by tac)]` run AFTER the rewrite unifies:
  `rw [← lintegral_mul_const _ (by fun_prop [partialCorrelation])]` worked. Errors in nested by-blocks
  (and in `have .. := by`) are logged without aborting the enclosing proof -> later lines still checked.
- VERIFIED golfs: `simpa [← ofReal_norm] using ofReal_toReal_le` for `‖((t.toReal:ℝ):ℂ)‖ₑ ≤ t`
  (`simp [ofReal_toReal_le]` FAILED: no progress); `by simpa [← ofReal_norm] using h y` for
  `‖ω y‖ₑ ≤ 1` (also `ofReal_norm (ω y) ▸ ofReal_le_one.2 (h _)`); inline in grw:
  `grw [enorm_mul, ← ofReal_norm, ofReal_le_one.2 (hω_le _)]` then `simp [..]` (no `one_mul`);
  term-mode `let ⟨u, hu, hb⟩ := hk.exists_mul_mem_box h` + `⟨u, .., hb⟩` for IsNear;
  `obtain ⟨y, hy, h⟩ : ∃ y, W y ≠ 0 ∧ W (γ⁻¹ * y) ≠ 0 := by by_contra! H; refine hγ (PiLp.ext fun i ↦
  integral_eq_zero_of_ae (.of_forall fun y ↦ ?_)); by_cases hy : W y = 0 <;> simp [hy, H]`;
  `refine lintegral_mono fun g ↦ (enorm_integral_le_lintegral_enorm _).trans ?_` straight on a goal
  `F.defL ≤ F.defR` (defs unfold by unification, no `rw [def]`), then `simp only [pivotL1Norm]`;
  `rw [← lintegral_const_mul' _ _ enorm_ne_top]`; `rw [show σ * (u * g) = .. by group,
  hW.map_unipotent_mul _ (proof), show .. by simp [v', ..], .., show .. from .., inner_smul_left, ..]`
  as one rw chain in place of 5 typed haves (after `simp only [frameCorrelation]` to expose `W`);
  `calc _ = ∫⁻ σ in S, .. := Eq.symm (setLIntegral_eq_of_support_subset fun σ hσ ↦ ..)` +
  `_ ≤ _ := by rw [setLIntegral_const]; gcongr; exact ..` (final `_ = _`/`_ ≤ _` calc steps are OK);
  `have : W (σ * g) = 0 := of_not_not fun e ↦ h' (..)`; `(frameGram_diag_mul hn y).imp (congrArg φ)
  (congrArg φ)` for a pair of `χ`-facts, used as `(hl (inv_mem hn) _).1` in simp sets (simp abstracts `_`);
  inlining single-use `have h_invariant/h_subst/h_fiber` as `congrArg f <| by simp [..]` inside
  `lintegral_congr fun c ↦ ..` and the calc of the enclosing proof; `have h := hL.integral_eq` +
  `rw [..] at h` + `simp only [h, ..]` (no restated h_fubini); `have hSi := hL.integrable_iff.2 hRi`;
  untyped `let ν := F.groupMeasure.prod (..)`/`let M := ν.prod ..`; `simp only [.., floorForm,
  ← partialCorrelationProduct_eq Γ hW, show .. by simp [..], show .. from descConv_succ a, ..]` (simp
  rewrites `F.formIntegrand j p q W x 1` inside `F.formIntegrand .. 1 z.2`: extra-arg matching works);
  `simp [← lemma.partialCorrelation_eq_integral_floorMeasure, ..]` straight (no restated `have`s);
  `rw [e, m, e, ← U.form_mulVec_mulVec x f (M y *ᵥ f), k]` (let `M z := (z : Matrix ..)` OK) in place
  of a 2-step calc; `have k : .. := lem ((iff h.2).1 h.1)` for `h : x ∈ H ⊓ K`; `theorem`->`lemma`.
- VERIFIED (check 4): the h_conv argument as bare `(ite_eq_left a.isLt)` (no typed `show F.floorMeasure ..
  = (volume.withDensity ..).map .. ∗ₘ heisenbergMeasure .. from ..`, ~190 chars): unification of the
  unfolded `floorMeasure` (an `ite`) pins ρ, v, ζ. Kept typed `obtain ⟨V, hV_ne, hV⟩ : ∃ V : ℝ≥0∞, ..`.
- FAILED: `(hI hp i).conj` / `.star` for Integrable ("And.conj": `Integrable` is an `And`, no such
  field). Keep `(Complex.conjCLE.integrable_comp_iff.2 h).mul_prod h'`.
- EDIT PITFALL: an Edit whose old_string ends in "lemma zz4 " and new_string "lemma zz4" glues the name to
  the next token (`zz4{p`). Keep the trailing space or anchor on a longer unique string.
- Result: check 1 466225 (6 fun_prop errors only), check 2 467212 w/ copies (1 failing example),
  check 3 OK 469896 w/ copies, check 4 469172 w/ copies, main clean (only the 2 `.conj/.star` copies
  failed); final = check-4 main minus copies + passing copy zz8 pasted verbatim (est. ≈465k, not re-checked). File 713 ->
  ~343 lines. Checks 3-4 workflow again: adopt passing copies verbatim, add 2-4 new copies per check.

## New/Spanning/Frames/StandardLevel.lean (1009 -> 600 lines, 63.7k -> 34.9k bytes)
- Fixed: `IntegralPlace.exists_isLatticeData`, `exists_isCommonBound`, `groupMeasure_boxSet_le`,
  `le_partialGroupMeasure_boxSet`, `closePairs_eq`, `two_le_two_div_modulus`, the coset lemma,
  `form_/continuous_vectorOfLastEntry`, defs `gauge`/`vectorOfLastEntry`, 2 abbrevs, structure+class,
  instance `isHaarMeasure_groupMeasure`. VERIFIED: comments/docstrings INSIDE the fixed `gauge` def,
  the instance body and the `form_vectorOfLastEntry` statement may be deleted; `theorem`->`lemma` OK.
- The verbatim `gauge` body pins helper NAMES you must keep: `inv_modulus_pow_le α j`,
  `idealZeta_mul_inv_modulus_pow_le`, `exists_kernel_isDisintegration_coordinateBox_le`, `closePairs_eq`,
  `two_le_two_div_modulus`, `exists_isCommonBound`; the instance needs `boxSet_eq`, `h.unimodular`.
- NAMESPACE: `lemma IntegralPlace.foo` == `namespace IntegralPlace ... end` (bare `integers`, `isAdelic`,
  `intUnits`, sibling helpers resolve). Renaming a helper away from the `IntegralPlace.` prefix breaks
  bare-name lookups; prefixing 2 helpers is cheaper than a namespace block (verified check 4).
- PITFALL: calc step tactic lines must be indented past the first `_` of the calc (parse error otherwise).
- FAILED: untyped binders `{b} (v) {i}` when the type is only fixed by a later `b.2` (invalid projection);
  `by rw [← h5, modulus_det_eq_one hV]` inlined as a field of `⟨E, h2, by lia, _⟩` ("did not find
  pattern": expected type not yet known) -> keep the typed `have`.
- VERIFIED inlining: whole helper lemmas inlined as `obtain ⟨θ, _, h5, h6, h7⟩ : <restated ∃ ..> := by
  <helper body>` (helper args become the surrounding locals); multi-line `field := by ..` inside
  `exact ⟨{ B with .. }, ..⟩`; `show <goal>` + `generalize φ (..) = e at h h' ⊢` to reuse a helper body
  stated for a generic `e`; `exact .smul (by rwa ..) (.sub ..)` for a typed have; `refine .mul (.mul ?_ ?_)
  ?_ <;> simp [..]`; `IsIntMatrix.mulVec (by ..) k3`; untyped obtains (`exists_norm_neg_one`,
  `exists_content`, `gauge.exists_blocks`); an iff-helper after `ext ⟨v, β⟩; simp only [Set.mem_preimage,
  Set.mem_ofPred, mul_one, Set.mem_prod, Set.mem_univ_pi]`.
- VERIFIED type-annotation drops (check 4, all passed): `let T := latticeMiddleGram 𝔰 N`;
  `let J := hyperbolicGram (FloorPairs 𝔰.top m) (1 : Matrix ι ι A)` (replaces a 2-line Matrix type);
  `let β := P.skewUnitMul (..)`; `let φ p := B.floorBasis _ *ᵥ flatChart J β p` (p's type from flatChart);
  `let Φ p := topEichler .. (φ p)`; `have h1 (t w a) : φ ((t, w), a) 𝔰.z = t`; `have h3 (t : A) (w a)
  (ht : IsUnit t)` (keep `t : A` when a binder type like `IsUnit t` needs it); `have h3 (i) : (f i : κ) ≠ _`
  for an Equiv f; `let K := unitaryLevel integers 1 _`, `let H := T.besselH`, `let ν := (haarMeasure K₀).inv`;
  matrix products `let N := (y * x⁻¹).val.val * F.orthonormalPart`, `let Y := V.val.submatrix id (σ ∘ inr)`,
  `let W := x⁻¹.val.val * (..)`; `have k2 (a j) : (C * Y) a j = 0`; `have k4 (a) : (N * Y) (eStar a) j = 0`;
  `have h3 (u t) : star u ⬝ᵥ Y *ᵥ t = star (Yᴴ *ᵥ u) ⬝ᵥ t`. (Kept typed: `let η : Measure T.G`, `hT`.)
- Results: check 1 REJECTED 467204 (calc indent only), check 2 REJECTED 477282 w/ copies (2 copy
  failures), check 3 OK 469462 w/ copies, check 4 OK 478747 w/ 4 copies (all passed). Final = check-4 file
  minus the original bodies, with passing copies t18/t16 renamed to the fixed names (statements were
  verbatim copies) — not re-checked, est. ≈457k (check-3 minus its ~11k of copies ≈ 458.5k, minus more). Renaming a passing copy in place of the original was
  easier than pasting its body (use one Edit: old = original decl + "\n\nlemma t18 {N : A}", new = header).

## Learned on New/Spanning/Frames/BesselVector.lean (extendedBesselChar, besselVector, massRatio)
- **`open scoped Classical in` + fixed `def` with NO docstring => "missing target def:X"** (the
  checker cannot find the def). Keep a minimal docstring `/-- χ -/` between the `open .. in` and `def`.
- **`where` structure syntax changes the extracted statement** (text up to `:=`) => "statement of X
  changed". Write `:= { field := .., f2 a b := by .. }` instead (field binders like `f2 a b :=` work).
- Deleted the unused non-fixed lemmas (`leadingMinor_mem_of_besselOrbitalIntegral_ne_zero`,
  `card_cosets_mul_groupMeasure`). Helpers here: `mB bvN bvI bvA bvM bvC bvE bvL` (avoid z*/y*/w*/q*/k*).
- Lib names: `ascConv_mconv_unitaryLevel_coset (hg : g ∈ integers ∧ star g = ..)` (θ := dirac 1 +
  `mconv_dirac_one`), `h.integral_data.2.2`, `boxSet_eq`, `F.partialGroupMeasure_zero_eq` (keep as a
  helper `bvC`: `rw [F.partialGroupMeasure_zero_eq]` directly FAILED), `unitaryLevel_open_compact`
  (.1 open, .2 compact), `conj_mem_unitaryLevel`, `unitaryLevel_one`, `mem_partialUnitriangularGroup_of_mem_besselU`,
  `besselS_le_normalizer_besselU`, `simpleRootSum_mul`, `inv_mul_simpleRootSum_mem`, `self_dual`,
  `ae_ascConv_mem_unipotentBelow`, `unipotentBelow_le_besselU`, `mconv_apply_eq_lintegral`, `integral_mconv`.
- VERIFIED golfs: `by_contra fun h ↦ hy (dite_eq_right h)` for "≠ 0 → ∃" of a `dite` def;
  `fun_cases extendedBesselChar` + 2 bullets for a norm bound; continuity as a term
  `(isLocallyConstant_of_eventually_mul (Filter.eventually_of_mem (open.mem_nhds (one_mem _)) fun _ hk _ ↦
  lem hk)).continuous`; `simp only [def, ← mul_assoc, mul_mem_cancel_right hk]` for right-invariance;
  `⟨⟦⟨y, hy⟩⟧, fun c ↦ Iff.symm (Quotient.eq_mk_iff_out.trans (rightRel_apply.trans mem_subgroupOf))⟩`
  (`(..).symm` dot form FAILED: elaborates without expected type); untyped
  `obtain ⟨c, -, hc⟩ := exists_ne_zero_of_sum_ne_zero h_inner` (then `simp [IntermediateGroup.besselVector, h]`
  closes the ≠ side; keep `(g := F.levelUnit)`); `rw [lem, lem, dif_neg hy, dif_neg, mul_zero]` + `exact`
  (rw leaves the hypothesis side goal); `grw [EuclideanSpace.norm_eq, def, bvN]` for a sup bound;
  calc proofs merged into `rw [..]` + `grw [lintegral_mul_const_le, lintegral_mono h, ..]`;
  inlining a 1-line helper `bvU` as `extendedBesselChar_besselS_mul (mB hu) hu (by simp)` in simp/rw args.
- FAILED: `rw [← integral_indicator_const _ (measurable_mul_const ..)]` (preimage form): keep a typed
  `have h0 : MeasurableSet {u | u * y ∈ Z.val}`; `rw [Set.indicator_of_mem ⟨..⟩]` (needs
  `(show y ∈ S from ⟨..⟩)`); `simpa [Set.indicator] using bvI Z y 1` (type mismatch).
- Result: check 1 REJECTED 452289 (def docstring + `where`), check 2 REJECTED 454404 w/ copies,
  check 3 OK 455252 w/ ~6k of copies, check 4 = adopted passing copies, no copies: **OK 449843** (final, verified).
  File ~700 -> 351 lines.

## HELPER NAMES ALREADY TAKEN in namespace New.Floors (a clash only shows up when a DOWNSTREAM
## file imports both, so checks 1-2 can look fine while this file still has errors!)
- Levels: `PlaceData.zA..zH`; Correlations `wA wB`; QuadricVolumes `qA..qD`; QuadricPlancherel `yA yB`
  (Gauge); Depth `kO kU kB kI kF kS kT kW kH kM kC kP kL kD kQ kG kE`; BesselVector `mB bvN bvI bvA bvM
  bvC bvE bvL`; FiberMeasures `fmA..fmF`; OneFrame `oL oE oM oF oW`; FiniteDepth
  `IntegralPlace.IsLargeLatticeData.fdP fdU`. **Before naming helpers, pick a prefix from the FILE NAME**
  (e.g. `tf1..` for TopFloor) so it is unique. FiberMeasures check 3 failed only because `mB` clashed with
  BesselVector's `mB` ("environment already contains 'New.Floors.mB'", reported in TopFloor.lean).

## Learned on New/Spanning/Frames/FiberMeasures.lean (normFiberMeasure, lastVectorQuadric, flat charts)
- Fixed: `Place.IsDisintegration.continuous_integral`, `isDisintegration_normFiberMeasure`,
  `ae_vectorOfLastEntry_mem_lastVectorQuadric`, `continuous_lastEntrySphereIndex`,
  `isClosedEmbedding_vectorOfLastEntry`, `HyperbolicBasis.integral_floorQuadricMeasure_top`, defs
  `normFiberMeasure` (Classical.epsilon), `lastEntrySphereIndex`, `lastVectorQuadric`, `middleBasisMatrix`.
  `noncomputable section` kept (fixed defs have no `noncomputable` keyword).
- Section layout: the CommRing defs (middleBasisMatrix) go BEFORE the `variable [TopologicalSpace A]
  [MeasureSpace A] [P : Place A]` line (defs pick up all instance vars on A, which would change the
  signature); end that section before `variable [SemilocalField A]` (a CommRing var too would make 2 rings).
- Exported helper statements (`fmE : P.normFiberMeasure κ b = (volume.prod P.skewMeasure).map fun p ↦ B *ᵥ
  flatChart 1 b p` given `Bᴴ * B = planeSumGram 1`; `fmF` ae `star x ⬝ᵥ x = δ⁻¹ b`) are not fixed, so they are
  NOT visible downstream.
- VERIFIED golfs: `Classical.epsilon_spec (p := (P.IsDisintegration volume (1 : Matrix κ κ A) ·)) ⟨_, ..⟩` as
  a term (no `unfold`); `let ⟨_, hB⟩ := P.exists_hyperbolic_basis h_rank` / untyped `obtain` (no restated ∃);
  `rw [(h1.unique h2), quadricMeasure, Measure.map_map (by fun_prop) (by fun_prop)]` + `rfl`;
  `ae_map_iff (by fun_prop) (isClosed_eq (by fun_prop) continuous_const).measurableSet` in rw (no typed
  IsClosed have); `rw [star_mulVec_dotProduct, mulVec_mulVec, hB]` forward on `star (B *ᵥ v) ⬝ᵥ B *ᵥ v`;
  `rw [(form_vectorOfLastEntry hN).1, hx, ← hN]` + one simp (`.1` works through a `let J := ..; P ∧ Q`
  statement); `LeftInverse.isClosedEmbedding (f := fun e i ↦ (M.val *ᵥ e) (idx i)) (fun x ↦ by ext; simp
  [..]) (by fun_prop) (by fun_prop)`; merged 4-case `ext (i | ⟨⟩) (j | ⟨⟩) <;> (try by_cases hi : i = k₀)
  <;> (try by_cases hj : j = k₀) <;> simp [.., eq_comm, *]` (the `try` skips cases where i/j don't exist);
  `ext (a | (k | ⟨⟩) | a) <;> simp [union of the 4 simp sets]`; MeasurePreserving built inline as
  `⟨by fun_prop, by simp [.., smul_smul, ENNReal.mul_inv_cancel]⟩` and nested `.prod`/`.comp` chains with ONE
  typed have; `(by fun_prop : Measurable (E *ᵥ ·)).measurePreserving _` chains;
  `(congrArg (submatrix · σ.symm σ.symm) k1).trans (by simp [..])` in place of a `calc _ = .. := rfl`;
  `let σ := Equiv.sumAssoc ..`, `let E := G.submatrix id σ.symm` untyped; `let l := P.skewUnitMul (-N) (by
  simp ..)`; `rw [show F.floorQuadricMeasure 𝔰.top = F.floorQuadricMeasure 𝔰.top l by simp [l, splitGram,
  latticeMiddleGram]]` (default-arg index); `rw [← show P.modulus u = (P.modulus π)⁻¹ by rw [..]]`;
  inlining a 2-level helper chain as `suffices h_pres : <MP statement> by <rest>` then the helper body
  at the ORIGINAL indentation (no re-indent needed); `rw [← h_pres.map_eq, integral_map ..]` FIRST, then
  `simp (disch := fun_prop) only [fmE h_rank hB, integral_map]` (replaces `let G` + `have h` + rw/exact).
- FAILED: `let G := M * B.fromBlocks 0 0 1` ("typeclass instance problem is stuck": write
  `(1 : Matrix Unit Unit A)`); `by simpa [..] using f x` NEWLINE `(arg)` inside a term → parse error
  (keep the `using` term on ONE line); `simp (disch := fun_prop) only [.., integral_map]` BEFORE rewriting
  the floorQuadricMeasure side (simp also rewrote that side, so `← h_pres.map_eq` was not found later).
- Result: original 525 lines. Check 1 = 5 errors (parse + stuck instance), check 2 = 1 error (in a copy),
  check 3 = file OK but name clash downstream (`mB`), check 4 = renamed to fm* + adopted the verified
  `example` tail: **OK 442555** (final, verified). File 525 -> 221 lines.
- Trick that worked: test a new proof TAIL in an `example` that takes the earlier `have` (h_pres) as a
  HYPOTHESIS, instead of copying the whole theorem (cheap, and exactly the same context).

## Learned on New/Spanning/Frames/OneFrame.lean (closeMass, cutSquare, climbConst, one-frame bound)
- Helpers here: `oL` (sum over floors, generic c/μ), `oE` (‖pc (l+1) k g (n*y)‖ₑ invariance, n ∈ unipotentBelow l),
  `Gauge.oM` (closeMass_mul_mul), `Gauge.oF` (exists_factor_cutSquare_le, with cutSquare_le + exists_centre
  inlined), `Gauge.oW` (lintegral_weightedSquareIntegral_le, with lintegral_weightedSquare_le inlined).
  Trial copies were `Gauge.oZ1..3`. **Name `o*` is now taken in New.Floors.**
- **Trial copies as `example` cannot see `Gauge.`-namespace names** (`climbConst`, `cutSquare`, `floorsConst`
  were "Unknown identifier" in an example). Make copies `lemma Gauge.oZ1 ..` instead, then delete them.
- **An `example` copy can pass ONLY because the real lemma (already in the env, @[fun_prop]) helps.** Dropping
  `ite_false` in `measurable_weightedSquareSum` passed in a copy but failed in the real lemma. Don't copy-test
  a lemma that the copy's own proof can use.
- Merged the two namespace/variable blocks into one `namespace New.Floors` + one variable line
  (`{j l : ℕ} {K} {x g y : T.G} {k} {d} (Γ : Gauge F)`) + nested `namespace PlaceData` with a local `open Set`
  (opens inside a namespace end with it). PASSED. Fixed statements that rebind `{x}` `(Γ : Gauge F)` `{l}` are fine.
- Inlining non-fixed lemmas saved most: pivotL1Norm_sq_le into its `_of_floorMassLe_one` (write
  `(1 : T.G → ENNReal) (σ * g)` in the calc so that `h_mass g` matches; `by fun_prop` proves its measurability);
  a one-floor helper as `have h (a : Fin 𝔰.ϱ) (g : T.G) : .. := by ..` BEFORE `induction .. generalizing l g`;
  a lemma used once inside a calc step as `lintegral_mono fun y ↦ by <whole proof>` (the goal is a beta-redex,
  fine for calc/simpa/suffices); `refine oL hK hj fun {l} hjl hl ↦ ?_` then the inlined lemma body;
  `headDensity_sq_mul_eq_modulus` as `refine (?_ : _ = X).trans_le (..)` + `simp only [D, J]` (unfold the
  lets) + the old rw proof.
- FAILED: passing a hypothesis as a lambda `fun n₀ ⟨..⟩ ↦ ?_` when its TYPE pins implicit args of the
  callee (Parseval's h_centre fixed sizes `i j b`): "don't know how to synthesize implicit argument", and
  the abort kills the WHOLE induction alternative ("unsolved goals" reported at its `=>`). Keep the typed have.
- FAILED: named arg `(g := ..)` for `lintegral_floorMeasure_congr` (wrong name). VERIFIED instead: an ascription
  inside rw: `lintegral_floorMeasure_congr rfl (fun σ hσ ↦ by simp [..] : ∀ σ ∈ floorGroup l, _ = RHS σ)`
  (the `_` is filled by the rewrite; drops a ~150-char typed have).
- FAILED: `.mono fun x hx ↦ by simpa ..` for an `f =ᵐ 0` goal (the goal is `.. = 0 x`): keep the typed have.
- PITFALL: `rw [pow_succ]` can hit `10 ^ 4` (Nat literal offset unification `4 =?= ?n + 1`). Use
  `pow_succ _ i` (or keep the `let C`).
- Keep an explicit calc LHS when the first step is a TERM whose LHS pins a higher-order mvar
  (`lintegral_mconv_symm`); `_` is fine when the step proof is `by ..`.
- VERIFIED: `calc .. _ ≤ ∫⁻ τ, _ ∂μ := lintegral_mono fun τ ↦ ih (by lia) (τ * g)` (`_` under a binder);
  `(lintegral_mconv_symm (by fun_prop)).trans_le (lintegral_mono fun y ↦ by ..)` merging two calc steps;
  `by rw [h1, ascConv, mconv_assoc]` as a field of `⟨witness, inferInstance, by rw .., le_trans ?_ h2⟩`;
  `rw [.., ← lintegral_congr fun g ↦ lemma (Φ := fun y ↦ ..) hj (by fun_prop)]` (no typed have);
  `conv_rhs => rw [closeMass, lintegral_eq_of_dirac_mconv_eq h]` + `simp [closeMass, mul_assoc]`;
  `simp [cutSquare] at h` then `h.1`/`h.2` instead of a restated `obtain ⟨..⟩ : A ≠ 0 ∧ B ≠ 0`;
  folded `suffices h : ∫⁻ n, Γ.cutSquare .. ≤ ..` (simpa only [cutSquare, ..] unfolds both sides);
  `F.measureH_mem_and_invariant_and_le_one.2.2 g'` straight into `simpa [..] using`; dropping
  `have hm := Γ.measurable_cutSquare hK l` (fun_prop finds the @[fun_prop] lemma with hK in context);
  `have hf (x) (hx : x ∈ S)`, `have h4 (σ) (hσ : σ ∈ floorGroup ..)`; the last calc of the main theorem as
  `grw [H2, H3, H4]` + `calc _ = X := by ring` + `_ ≤ _ := by grw [..]; simp only [..]; exact le_of_eq (by ring)`.
- Not adopted (would be ~110 chars, unverified because of lets): merging a Cauchy–Schwarz calc into one grw
  plus a final rw whose closing rfl must unfold the let fvars E₁ E₂.
- Results: check 1 REJECTED 435792 (one simpa plus the h_centre lambda); check 2 copies only, main clean;
  check 3 one error (ite_false); check 4 final = check-3 main + fixes: **OK 435402** (verified; orig file
  51k bytes, 790 -> 436 lines).

## Learned on New/Spanning/Frames/FiniteDepth.lean (stableProducts ideal, gauge of two heads, positions)
- Fixed: `inv_two_pow_le_groupMeasure`, `exists_unit_mem_stableProducts`, `exists_mem_boxSet_hasMatrixSize_of_inner_ne_zero`,
  `exists_gauge_of_formMajorant_ne_zero`, `mem_positions_of_formMajorant_ne_zero`, `exists_volume_stableProducts_le`.
  Deleted unused non-fixed `exists_ideal_depth_eq`; inlined 6 single-use helpers (one as a nested
  `obtain ⟨c, hc⟩ : ∃ c : Aˣ, F.stableProducts a x y = {t | c⁻¹.val * t ∈ integers} := by <helper body>`).
- Helpers now taken: `fdP` (formMajorant ≠ 0 → ∃ y, ∃ σ ∈ floorGroup j, ∃ τ ∈ floorGroup j, two nonzero Bessel inner
  products; shared by gauge + positions lemmas), `fdU` (common multiple β of head products, finHeadWeight = √genIndex β ^ K).
- ONE `namespace New.Floors.IntegralPlace.IsLargeLatticeData` + opens (after it) + one variable line ending in
  `(Z : F.IntermediateGroup) [h : IsLargeLatticeData F]` PASSED; `QuotientGroup` open dropped OK; `range`/`mem_range`
  unqualified with both `Set` and `Finset` open worked (overload resolved by type).
- PITFALL: `obtain ⟨w, ⟨o, w', g, hw⟩, e⟩ := (_ : c ∈ F.stableProducts a x y)` gives e NOT beta-reduced (image set):
  `rw [e] at h` fails ("did not find pattern"); `exact e ▸ h` works.
- VERIFIED golfs: untyped `obtain ⟨y, -, hy⟩ := exists_ne_zero_of_ae ae_partialGroupMeasure_mem hx` for hx : formMajorant ≠ 0
  (drops a 250-char restated pivotL1Norm product); `fdP Z h_ne.choose_spec`; `hux.1.isIntMatrix` (unitaryLevel membership),
  `h1.2` (congruenceSubgroup membership), `(closePairs_eq.le hw).1`, `h.integral_data.2.2.1`;
  `rw [h.volume_le_and_boxSet_closePairs_positions_eq.2.2.2.2]` + `exact Set.mem_mul.2 ⟨_, ⟨s, w, mem, rfl⟩, _, hk, by simp [mul_assoc]⟩`;
  `constructor <;> exact ((isCut_besselVector Z).isNear_of_ne_zero fun e ↦ hz (by simp [e])).of_floorGroup_mul hρ le_rfl`;
  `by simpa [frameCorrelation] using h1` (frameCorrelation W r g y = ⟪W g, W (r * y)⟫);
  `let X := fromBlocks (M x⁻¹) 0 (..) (..)` untyped; `have k1 (w d) : X *ᵥ (w ⊕ᵥ d) ∈ ..` untyped;
  a `hi : ∀ l, wt l = wt i → l = i` arg inlined as `(by simp only [..]` NEWLINE `grind)`; `refine .. <;> rwa [add_sub_cancel]`;
  `Eq.le (by rw [..])`; `choose d d1 d2 d3 using fun i ↦ lem Z i x h`; dropping `change (2 / P.modulus α) ^ E ≤ _` before a calc;
  inlining a `Γ.ofSize a ⊆ Γ'.ofSize b` have as `(fun _ b hb ↦ by simpa ..)` arg; `apply lt_irrefl X` + calc;
  `have hX : X ≠ 0 ∧ X ≠ ∞ := by simp [X]`; `Γ.modulus_le _ _ (by simpa .. using h)`; no `clear_value` after a `let C`;
  `(hP hσ h1).1` in place of obtains; `hS (z) : z ∈ (h.gauge α a1 a2).ofSize 1 ↔ α.val * z ∈ integers := by simp` (no let Γ);
  `rw [inv_modulus_eq_sqrt_genIndex_sq β, .., ← mul_pow, ← pow_mul]` closing `= .. * (b * c) ^ 4` with b c let-bound (rfl sees
  through lets and 2*2=4); `convert mul_mem (..) hu using 1` + `simp only [α, ← Units.val_mul, div_eq_mul_inv, mul_assoc, mul_left_comm]`
  in place of `rw [← Units.val_mul, show α * u⁻¹ = .. by simp only ..]` + exact.
- FAILED: untyped `(w d)` binder when only `(w ⊕ᵥ d) l = 0` and `IsOrthogonalBelow a w` fix the type (kernel/instance errors);
  calc whose FIRST step (on the `calc` line) has a multi-line `by` block (parse error "expected ':='"; put the first step as
  `calc a` newline `_ ≤ b := by`); C2 via `simp only [C]; rw [← mul_prod_erase .., mul_assoc, mul_div_cancel_left]` (unsolved).
- Results: check 1 one error (rw [e]) 429669; check 2 OK 435302 (3 copies, all passed); check 3 one copy failed; check 4 main
  clean + 1 of 3 copies passed (434075 with ~6.7k of copies). Final = check-4 main with the passing copy's proof pasted verbatim,
  copies removed: est. ≈427.3k (not re-checked). File 549 -> 237 lines.

## Learned on New/Spanning/Frames/Gains.lean (separating frames, deep vectors, gains from char / heads)
- Context = OneFrame only. Fixed: formIntegrandL1Norm_sq_le_of_char/_of_heads, formMajorant_sq_le(+_of_floorMassLe,
  _of_hasDeepVector), formMajorant_zero_sq_le_of_hasDeepVector, measurable_deepModulus, formMajorant_zero_eq, def deepModulus.
- **Helpers now taken (prefix `gn`)**: `Gauge.gnW` (separation: from pointwise `f g ^ 2 ≤ K * fc * (wss k₁ x j g / dw) *
  (wss k₂ x j (w_p⁻¹ g) / dw ..)` get `(∫⁻ f ∂pgm 0 j)^2 ≤ K * Γ.weightedSquareProduct j p q W x`), `gnS` (pivot ≤ Σ deep
  pieces), `Gauge.gnP` (pivot² ≤ ε^s * fc * wss/dw from a deep vector), `Gauge.gnH` (Parseval on heisenbergMeasure i, two
  heads, generic Φ C), `PlaceData.gnI` (invDepthWeight of weylElem i p * (weylElem (i+1) p)⁻¹ * g), `Gauge.gnC` (separation
  with a pivot on a section).
- **BIGGEST WIN: look for round trips.** `lintegral_section_le` rewrote the integrand into sectionPoint integrals that the
  next lemma rewrote straight back. Calling the Parseval helper directly with `Φ := indicator` deleted 2 lemmas (~6k chars).
- Merging a generic helper (B, B' arbitrary) into its only specialised wrapper PASSED (~2.5k): `let B := F.weightedSquareSum ..`
  plus `have hB := k1.fixesLeft_weightedSquareSum_and_eq_zero x`; state the intermediate bounds directly with
  `F.weightedSquareIntegral j k x` (closed by `exact lemma` = defeq, or `simp [D, floorModulus, weightedSquareIntegral]`).
  One failure: a simp FixesLeft goal needed `B'` in the simp set (`let` is not unfolded by simp).
- VERIFIED: ring / kabstract / rw-rfl see through `let` fvars but NOT through ordinary defs (weightedSquareIntegral); fun_prop
  sees through `let Φ g := ..`.
- **FAILED twice**: `refine le_trans (lem .. fun n _ h ↦ ⟨Set.mem_of_indicator_ne_zero h, ..⟩) ?_` and its `?_` + `exact ⟨..⟩`
  form. The expected type `IsNear ..` unifies `?a ∈ ?s` as `?s ?a` (Set = α → Prop), giving `?s := IsNear (i+1)` → mismatch.
  Fix: `fun n _ h ↦ ?_`, then `· have := Set.mem_of_indicator_ne_zero h` + `exact ⟨this, ..⟩`. A term lambda inside
  `le_trans (..) ?_` is elaborated before the implicit Φ is known: use `?_` there.
- **RENAME PITFALLS**: replace_all `h_ne`→`h0` also hit `depth_ne_top` (dept**h_ne**_top). Check library names ending in `h`
  before renaming `h_xx`. `theorem `→`lemma` without a trailing space glued `lemmaGauge.` AGAIN (keep the space!).
- VERIFIED golfs: `simp [deepModulus] at hz` then `hz.1`/`hz.2` (indicator ≠ 0 ↦ `D ≤ depth ∧ ¬pc = 0`);
  `(ENNReal.inv_le_iff_le_mul (by simp [depth_ne_top]) (by simp [depth_ne_zero])).1 hz.1`; one long grw chain with
  `hi, add_assoc, Γ.lintegral_invDepthWeight_descConv_le hx (by lia), pow_le_pow_right₀ (one_le_pow₀ Γ.one_le_loss)
  (show i + 1 ≤ 𝔰.ϱ by lia), hI, hK.lintegral_weightedSquare_le_weightedSquareSum (by lia)` (by-blocks run after unification);
  `congrArg (HMul.hMul _) (rpow_inv_natCast_pow two_ne_zero B)`; `simp only [B]` + `grw [← hc]` (hc : X ≤ fc) +
  `exact le_of_eq (by ring)` in place of 2 calc steps; `rw [← hc]` (hc : a * (b / a) = b) BEFORE grw while `b` occurs only on
  the RHS (replaced 3 calc steps); `by_contra! H` + `(zero_le.trans_lt H).ne'`; `rwa [← Fin.ext he, depth_mul_left (..)] at hd`;
  `simp (disch := fun_prop) only [descConv, lintegral_mconv_symm, mul_assoc]` under a Finset.sum (replaced a typed
  `have` + `Finset.sum_congr`); untyped `obtain ⟨t, ht, hs, hs'⟩ := exists_hasMatrixSize_of_isNear hj hp (..) (..)`,
  `have hu := Γ.correlation_support ht hs c1 (g * x)`, `obtain ⟨τ, hτ, hτ'⟩ := exists_ne_zero_of_pivotL1Norm_ne_zero
  (right_ne_zero_of_mul h0)`; `h_deep (ρ * y) ⟨by simpa .., hR hρ fun h ↦ hτ' (by simp [h]), by simpa .. using ..⟩`
  (anonymous constructor whose expected type is known: OK); a sub-lemma inlined as `have hv : v ∈ .. := by ..` ending in
  `simpa [v] using hl` (unfold the let `v`); grw `[mul_pow, k.pivotL1Norm_sq_le_of_floorMassLe_one h_vol, ..,
  lintegral_partialCorrelation_sq_le hj, lintegral_partialCorrelation_sq_le hj, ← hc]` (same lemma twice for 2 matches).
- Results: check 1 one error (419614), check 2 two errors (one in the trial copy), check 3 OK 420251 with the copy;
  check 4 = copy adopted (helper merge): **OK 417453** (final, verified). File 1011 -> ~585 lines, 69k -> ~41k bytes.
  Workflow that worked: check 1 = full aggressive rewrite; 2 = fixes + renames + one trial copy; 3 = more golfs + fixed copy;
  4 = adopt the copy only.

## Learned on New/Spanning/Frames/Shells.lean (IsShell, shellNormalization, sum over shells)
- Fixed: def `shellNormalization`, structure `Gauge.IsShell` (fields one_le_height, height_ne_top, exists_cover,
  hasDeepVector -> use `hS.1 .. hS.4`), `IsShell.setLIntegral_le`, `lintegral_le_of_shells`. Deleted/inlined the 4
  non-fixed lemmas (subset_positions, inv_height_mul_height, setLIntegral_formMajorant_le, setLIntegral_le_inv_height)
  into ONE local `have hH {s t} (hS : Γ.IsShell j p q W s t) : .. ≤ t⁻¹ * B` inside the fixed sum lemma (a generic
  local have with untyped implicit binders beats `(i : ℕ)` + `have hS := hS i` + generalize). No helpers were added.
- Check 1 already passed (all aggressive golfs OK). Results: 414373 -> 414151 -> 414096 -> **414078** (all 4 checks OK,
  final verified). File 284 -> 104 lines. Check 4 VERIFIED: `have h0 := (one_pos.trans_le hS.1).ne'` (type inferred)
  shared by 2 uses; `(2 ^ i : ℝ≥0∞)⁻¹` in place of `((2 : ℝ≥0∞) ^ i)⁻¹`. Not tried: dropping `Place` from `open`.
- VERIFIED: `ENNReal.mul_le_iff_le_inv (hr₀ : r ≠ 0) (hr₁ : r ≠ ∞) : r * a ≤ b ↔ a ≤ r⁻¹ * b` exists. Use
  `rw [← ENNReal.mul_le_iff_le_inv h0 hS.2]` in place of `calc _ = t⁻¹ * t * X := by rw [hC, one_mul]`.
  A tiny `example` testing a lemma name costs ~100 chars in one check and is cheap insurance.
- VERIFIED grw chains: `grw [lintegral_mono_set h5, lintegral_iUnion_le, ← ENNReal.tsum_mul_left, ENNReal.tsum_le_tsum h4]`
  (`←` eq-rewrites inside grw work; the rewrite result is beta-reduced); `grw [← setLIntegral_eq_of_support_subset h_cover,
  ...]`; `grw [h2, pow_le_pow_right_of_le_one' (hg.trans he) hr, pow_add, ← hg, ← pow_le_pow_right₀ Γ.one_le_loss
  (show a + b ≤ c by lia), pow_add, ← h1]` + `exact Eq.le (by ring)` (rewrite the RHS DOWN with `←` of ≤-lemmas so no
  intermediate calc form has to be written); inline `← pow_le_pow_right₀ Γ.one_le_loss (show .. ≤ .. by lia)` in place
  of a typed `h_scale` have; the pay calc as one grw `[min_le_right _ τ, pow_le_pow_right₀ hS.1 (show ..), show 9 * 10 ^ 7
  * n ^ 4 = 800 * n ^ 2 * (112500 * n ^ 2) by ring, pow_mul, hτ, ← mul_pow, hC, one_pow]` (rw is pre-order left-to-right,
  so `pow_add`/`pow_mul` hit the first LHS occurrence).
- `lia` knows `𝔰.n ≥ 1` (it proves `1500000 n³ + 25000 n² + 2 ≤ 2*10^6 n³`, false at n = 0); positivity proves
  `10^8 * 𝔰.n^4 ≠ 0`. `ring` sees through a `let B` (no `simp only [B]` needed before `Eq.le (by ring)`).
- VERIFIED small ones: `obtain ⟨τ, hτ⟩ : ∃ τ : ℝ≥0∞, τ ^ k = t⁻¹ := ⟨_, rpow_inv_natCast_pow (by positivity) _⟩` (witness
  by unification); `refine ⟨_, le_rfl, ?_, ..⟩` / `⟨_, min_le_left _ τ, ?_, ?_⟩` for `∃ g ≤ c, ..`;
  `obtain h' | h' := min_choice c τ <;> rw [h']`; `h.le.trans_eq' (by ring)`; `fun x hx ↦ h_gain x hx.1` passed for a
  `∀ x ∈ S ∩ T, ..` hypothesis; `fun x hx ↦ by simpa [hx] using h2 hx` for `S ⊆ ⋃ Γ' : 𝒢, S ∩ Γ'.1.positionsOfSize`
  from `S ⊆ ⋃ Γ' ∈ 𝒢, ..`; term `let ⟨_, _, h, _⟩ := hS.3` / `let ⟨_, _, h⟩ := Set.mem_iUnion₂.1 (h hx)` / `h.1`;
  `obtain ⟨..⟩ : ∃ .. := by <proof>` + tail instead of `suffices`; `exact lem .. fun x hx ↦ (lem2 ..).trans_eq (by ring)`.
- `h ▸ e` abstracts h's RHS in the expected type FIRST: with `h : min 1 e = e` and `min 1 e` in the goal it abstracts the
  inner `e` and fails; use `rw` (or `h.symm ▸`).
- Bullets `·` recover from errors (closeUsingOrAdmit), as do nested `have/obtain .. := by` blocks; put risky lines in
  bullets/nested blocks or AFTER the safe lines of a tactic block.

## Learned on New/Spanning/Frames/FixedLines.lean (namespace New.Filling: chosen places, fibres, toFibers)
- Fixed: defs `chosenPlacesAndConj` (open scoped Classical in + `/-- c -/`), `evalFiber`, `toFibers`, abbrev
  `placeFiber`; lemmas `mem_chosenPlacesAndConj`, `volume_integers_diff_intUnits_le`,
  `IsFillingData.exists_intermediateGroup_places`. Everything else was free (only used inside the file).
- **Helpers here are `New.Filling.fxA fxV fxI fxK fxO fxP fxF fxQ fxC fxT fxS fxU fxL fxB fxN fxH fxZ`** (prefix `fx`).
- Layout that PASSED: global `variable {E 𝔰} [Field E] [CMType E]`; fixed defs + the 2 small fixed lemmas; then
  `section` + ONE variable line `[WeilData E] {S} [S.IsAdmissible] {T T₀} [fT] [P] {F} {ι} [DecidableEq ι] (blk)
  [∀ i, (placeFiber T blk i).StarStable] [Fintype ι] [P' : ∀ i, IntegralPlace ..] {F'}` for ALL helpers (extra
  auto-included instance args are harmless when every caller has them); `end`; the fixed final theorem AFTER `end`
  (it rebinds `[WeilData E] {S} ..` itself — inside the section it would get duplicate instance binders).
- **positivity USES hypotheses** like `hb : 1000 ≤ S.b` / `hb : 1 ≤ S.b` in the context (also as gcongr side-goal
  discharger). Inlining `hb` (`grw [← S.thousand_le_b]`) broke 3 positivity calls. Keep such `have hb`s.
- **calc parse rule**: when the FIRST step spans lines (`calc _ = X` newline `Y := by` newline tactics), its tactic
  lines must be indented PAST the column of the first `_` (else "unknown identifier simp"/"expected :="). Steps after
  the first only need their tactics to the right of their own `_`.
- Inlining `have hc : Continuous f := continuous_pi ..` into `(continuous_pi ..).measurableEmbedding fun x y hxy ↦ ..`
  FAILED: hxy then has the lambda form, so `rw [hxy]` finds nothing. Use `(show Continuous f from ..)`.
- FAILED: untyped `let y := (S.toPlaces T k).val` (Units/Matrix coercion needs the type); keep `let y : Matrix .. := ..`.
- FAILED (whnf timeout): inlining the generic helper term `⟨fun hp _ _ ↦ hp _, fun hp w ↦ hp (blk w) ⟨w, ..⟩⟩` where the
  predicate is `v (z w) ≤ 1` (valuation: unifier unfolds `v`). The same term was fine for `x w = y w`. Keep generic
  helpers with a predicate VARIABLE `{p : T → Prop}` when the predicate is heavy.
- VERIFIED: `_` for the gram matrix in `Z.val.relIndex (unitaryLevel integers 1 _)`, `F.massIntegral (unitaryLevel
  integers 1 _)`, `x ∈ unitaryLevel SemilocalField.O u _`, `by_cases hx : ∃ u ∈ besselU, u⁻¹ * x ∈ unitaryLevel integers
  a _`, `Q fun i ↦ unitaryLevel integers 1 _` (kept explicit inside `F.groupMeasure (..)`: Set coercion);
  `(1 : Matrix _ _ (LocProd T)) a b`; `obtain ⟨blk, hblk⟩ := Classical.skolem.1 (lem Sg)`; `choose P' F' h' using fun i ↦
  S.exists_isFillingData (placeFiber T blk i)` and `choose Z hZ hZ' using fun i ↦ fxO (h' i) Sg i d hT (by rintro w rfl
  j; simp [hblk])` (untyped, drops 2 restated ∃ types); `exact ⟨Z, .., fxK h h3 Z h6⟩` where the goal has
  `(some x).elim 1 f` (defeq); `refine ⟨⟨Q fun i ↦ Z i, ?_⟩, fun k hk i _ ↦ hZ i k hk, ?_⟩` (toFibers_toPlaces is rfl,
  so the rfl helper lemma could go); `rw [of_not_not fun h ↦ hx (lem h), eq_comm, ..]` for an `= 0` fact;
  `(map_comap_eq_self (le.trans h1.ge)).ge.trans (map_mono h4)`; grw chain `[main_bound .. (fun c hc hc' ↦ ..) h7,
  pow_add B⁻¹ (t + 1), k5, k4, k7, ← k6]` + `calc _ = .. := by ring` + `_ ≤ _ := by grw [fxA h1 k1]; exact Eq.le (by
  ring)` replaced a 5-step calc; `obtain ⟨h1, h2⟩ := S.lem hT` BEFORE `set B := ..` (set then rewrites them);
  `have h1 := (inj ⟨..⟩ _).ne hu` + `rw [.., index_comap_of_surjective _ fun g ↦ ⟨.., by simp⟩,
  index_stabilizer_GL_vector (by simpa using h1), ..]`; **inlining a single-use helper stated for a generic unit `a`
  into a `have` about `F.levelUnit`: `simp only [fxN blk h h']` + `generalize F.levelUnit = a` + the helper body
  verbatim** (~350 chars saved); comments `-- (a)` inside a fixed statement deleted; `theorem`->`lemma`.
- A timed-out lemma makes its dependents report "(kernel) unknown constant 'fxU'": cascades only, their
  elaboration was fine.
- Results: check 1 405679 (3 local errors), check 2 406496 (4 positivity errors + 1 failing example), check 3 406622
  (1 timeout + kernel cascade; file still had a dead copy), check 4 = check 3 with the timeout reverted and the
  dead copy deleted: **OK 405498** (final, verified). File 897 -> ~480 lines, original ~47k bytes -> ~29k.
  Workflow that worked: keep the old helper in the file (unused) while testing its inlined version, so a failed
  inline is a one-line revert and a passing one is a safe deletion in the last check.

## Learned on New/Spanning/Frames/RealPlaceGauge.lean (namespace New.Floors: RealPlaceSizes, complexData, gauge)
- Fixed: structure `RealPlaceSizes`, abbrev `dualColumnGaussian`, defs `RealPlaceSizes.complexData/gauge/haarRatio`,
  `lengthAt inducedLength realDepth`, the instance, thms `depth_eq exists_isCommonBound four_le
  haarRatio_ne_zero_and_groupMeasure_eq_smul stableProducts_eq realDepth_nonneg`. Helper NAMES pinned by verbatim
  fixed bodies: `norm_apply_le_one_of_sq_add_sq_lt_one`, `map_embedH_mconv_dirac`, `RealPlaceSizes.smul_mem_closePairs`
  (called as `hF.smul_mem_closePairs hρ h₁ h₂`), `exists_isDisintegration_le_sphereDensity` (external).
- **Helpers here are `New.Floors.rg*`** (rgH rgO rgS rgHM rgL rgJ rgM rgE rgF rgU rgP rgI rgV rgMP rgNU rgN rgD rgB
  rgX rgT rgA rgY rgZ rgR rgG rgSP; `RealPlaceSizes.` prefix on some). Helper `(hF : ..)` binders dropped by using
  the section `variable (hF : RealPlaceSizes 𝔰 ρ s b)` (auto-included when mentioned).
- FAILED (reverted): untyped `ProbabilityTheory.IdentDistrib` have (application mismatch) — keep it typed;
  `simpa .. using` a composite `MeasurePreserving` built inline (Fintype instance on `{i // i ∈ D}` differs, card_coe
  won't fire) — keep generic helper `rgMP` stated over `{ι} (Q : unitaryGroup ι ℂ) (D : Finset ι)`; inline
  `norm_sum_le _ _` calc for `‖(Q.valᴴ *ᵥ u) i‖` (type mismatch); untyped lambda binder `x` then `x.1/x.2` (invalid
  projection + isDefEq timeouts); Finset filter `{b | b.val < a}` without binder type (write `{b : Fin 𝔰.ϱ | ..}`);
  dropping typed `h_le/h_mem` in a grind-based proof.
- VERIFIED: inlining ~8 single-use helpers of a big theorem as `have`s with `generalize hr : <expr> = r at hu ⊢`;
  `?_` inside a calc step term (`setLIntegral_mono' measurableSet_Ioc fun r hr ↦ ?_`, goal comes after the calc);
  `(⟨measurable_mul, h_conv⟩ : MeasurePreserving (fun p : G × G ↦ p.1 * p.2) _ _).comp h_incl`;
  `refine lintegral_congr fun y ↦ (rgJ y.val).trans ?_` (defeq `y⁻¹.val` vs `(y.val)⁻¹` for a Subgroup) so the helper
  can be STATED in the caller's `y⁻¹.val` form and used directly in `simp only [.., rgM, ..]`;
  `have h_smul : T := (exists_eq_smul_haar ..).choose_spec` instead of a helper; rcases type ascriptions
  `obtain ⟨⟨ω₁, ω₂⟩, (h : ‖toLp 2 ω₁‖ ^ 2 + .. < 1), ..⟩ := hc` replace `change .. at`; `rw [h_adj, mulVec_mulVec,
  hO, ..]` sees through a `let w := O *ᵥ ..`; `rw [show ({b : Fin 𝔰.ϱ | ..} : Finset _).erase a = .. by grind]`.
- Also VERIFIED (check 4): calc whose final `_ < 1` is only DEFEQ to the goal `(a, b) ∈ hF.complexData.closePairs`
  (dropped an 85-char `change`); `let e := Equiv.ofBijective (f : A ⊕ B → C) ⟨inj, surj⟩` (no `have h_bij`); passing
  `(fun i ↦ by obtain i | (i | i) | i := i <;> simp)` as the `hq` arg (predicate `q` inferred from the expected type);
  inlining a typed `∀ᵐ g ∂μ.inv, ..` have into `ae_smul_measure ((ae_map_iff ..).2 ..) _`; untyped `have h4 := hF.four_le.trans hρ`.
- Results: check 1 rejected (392917, 6 decl errors), check 2 OK 393596, check 3 OK 393409, check 4 **OK 393148**
  (final). File 1338 -> ~800 lines. Workflow: put each check's edits in DIFFERENT declarations, so a failure can be
  reverted per declaration (errors are per decl; statements unchanged, so the rest stays verified).

## Learned on New/Spanning/Frames/RealShells.lean (IsCutBessel, positionBall, dyadicShell, shells at ℂ)
- context = RealPlaceGauge + Shells. Fixed: structure `IsCutBessel` (extends IsCutPair, RealPlaceSizes; field
  `irreducible`), defs `positionBall dyadicShell formConst`, thms `measurableSet_positionBall isCut_complexData
  mul_pow_four_le_s exists_gauge_isHead isShell_dyadicShell formConst_mul_setLIntegral_compl_positionBall_le
  lintegral_formMajorant_ne_top norm_floorForm_le`. Deleted unused `norm_leadingMinor_le_of_besselOrbitalIntegral_ne_zero`.
- **Helpers now taken: `New.Floors.rsE rsN` and `New.Floors.IsCutBessel.rsG rsV rsM rsW rsP rsZ rsH rsF rsO rsT rsL rsQ`**
  (prefix `rs`). rsG = `z ∈ (hF.gauge hL).ofSize i ↔ ‖z‖ ≤ L ^ i` (Iff.rfl), rsV = volumeExponent = s, rsL = the
  shell-sum bound (old formConst_mul_lintegral_le), rsH = HasDeepVector off positionBall, rsZ = floorForm = 0 when a head
  product is > ρ^(9n), rsF = FloorMassLe, rsO = 1 ≤ mass bound. Not visible downstream (not fixed).
- **REPLACE_ALL RENAME DISASTER**: renaming `one_le_t`, `n_le`, `h_le` hit `one_le_two`, `min_le_right`,
  `pow_seven_le_k`, `besselLength_le`. Before replace_all of a local name, check it isn't a SUBSTRING of any library
  name in the file (`*_le`, `one_le_*` are the worst). Rename locals to new short names only via unique patterns
  (`have one_le_t :` + its exact uses), or pick old names that cannot occur inside identifiers. Fixed by reverse
  replace_all of the mangled fragments (`o5wo`→`one_le_two`, `mip4`→`min_le`, `sevep4`→`seven_le`).
- FAILED (check 1): dropping `have one_le_t : 1 ≤ t` that only served as an ASSUMPTION for `grw [← exp]`'s side goal
  (`t ^ a ≤ t ^ b` needs `1 ≤ t`). Hypotheses that look unused may be consumed by grw/gcongr/positivity side goals.
- VERIFIED: merging 2 single-use helpers into their caller-of-caller (formMajorant=0 + floorForm=0 -> one rsZ;
  exists_sq_le_realDepth inlined into hasDeepVector as `obtain ⟨a, ha, h7⟩ : ∃ a, .. := by by_contra! h8; ..`);
  trial copy `rsX` of the fixed main theorem with a whole helper (rsB, ~330-char statement) inlined after
  `refine ofReal_le_ofReal ?_` (pass `(o5 : 1 ≤ t)` with `t` a let so the goal keeps `t`; re-add the helper's needed
  hyps as `have o2 := h1.trans hL`, typed `have q3 : L ^ .. ≤ ρ ^ .. * H := h9 R h6`); then the copy was swapped in by ONE
  Edit (old = whole old theorem + "\n\nlemma rsX [Nonempty I]", new = "lemma norm_floorForm_le [Nonempty I]").
- VERIFIED golfs: `rw [← ofReal_le_ofReal_iff (by unfold scaledVolumeRatio volU dampedPower; positivity), ..]` (by-block
  runs after unification); `hF.rsH (τ := t⁻¹) ..` named arg to pin an implicit that only a by-block arg would fix
  (needed inside `simpa using`, which has no expected type); `(τ := τ)` with τ : NNReal auto-coerces; `rsQ .. (show s ≤
  𝔰.k - 5 by rw [hF.k_eq]; lia) (Nat.sub_le ..)` (show pins implicits s m); `fun _ y ⟨hy, h3, h4⟩ ↦ (q7.elim (·.not_ge
  (..)) (·.not_ge (..))).elim`; `let ⟨_, hu⟩ := h.isNear_of_ne_zero hy` + bare `head_products_mem_ofSize ..` for a goal
  `‖..‖ ≤ ρ ^ ..` (defeq to `∈ (gauge).ofSize`, no `.1` of the Iff.rfl lemma); `enorm_eq_zero.1 (le_zero_iff.1
  ((enorm_floorForm_le ω).trans (by simp [h5])))`; `exact (rsM (rsM (h R ..) h') h'').trans_eq (by ring)` after
  `rw [rsW K hx, rsW K hy]` (no calc); refine with the explicit max witness + `by grind, by grind`; `hx.1 a c` / `hx.2 ..`
  on `x ∈ {x | IsLeast ..}`; inlining 4 typed haves as lambda/anonymous-constructor args of a call whose result is a
  typed `have k5 : Γ.HasMatrixSize (99 * 𝔰.n) .. :=`; `refine ((lintegral_mono fun x ↦ h2 (F x)).trans_eq
  (lintegral_const_mul _ h1)).trans ?_` in place of a 3-step calc starting at `pairingNormSq F`; `rcases i with _ | i`.
- Results: check 1 REJECTED 387040 (1 error: the one_le_t drop), check 2 OK 389427 (with ~3.5k copy), check 3 OK 386111,
  check 4 **OK 385978** (final, verified). Original file ~745 lines / ~42k bytes -> ~415 lines.
  Check 4 VERIFIED: `obtain ⟨h2, h1⟩ : 2 ≤ L ∧ 1 ≤ L := by grind [hF.four_le]`; dropping a `let V` (expression written
  once in the typed have, `V` removed from simpa); `grw [.., hF.toIsCutPair.lintegral_sq_inner_cut_le hF.irreducible v]`
  and `grw [.., hF.lintegral_sq_cut_le, ..]` directly (the typed `F`-form haves were unnecessary: the cut select reduces).

## Learned on New/Spanning/Frames/RealBandLimits.lean (normalizedCellIntegral Ξ, quotientPairing, local bounds)
- Fixed: ONLY defs `normalizedCellIntegral` (after `variable (F) in`, kept `/-- Ξ -/`), `quotientPairing`, and the final
  `exists_hasLocalBounds_of_isCutBessel`. Everything else was inlined into the final theorem's bullets or became a helper.
- **Helpers now taken: `New.Floors.rbS rbL rbB`, `New.Floors.IsCutBessel.rbI rbE rbQ rbF rbR rbA rbN`** (prefix `rb`).
  rbI = U(κ)-invariance of ⟪F(embedH k * x), F(embedH k * y)⟫; rbE = Gram of Ξ equals Gram of normalizedOrbitalIntegral σ
  (was `seal Finset.sum in`); rbQ = ‖qP F F x − qP W W x‖ₑ ≤ 2(ofReal(b⁻¹^(r³f))·card I); rbF = formIntegrandL1Norm 0 = λ²‖qP‖ₑ²;
  rbR = ρ ≤ b^(7n); rbA = r = s+5n+5; rbN = positionBall ⇒ ‖x‖ ≤ b^(700nr); rbS = Cauchy–Schwarz on 𝖴∖G₁; rbL = Minkowski
  in L² for ℝ≥0∞ functions; rbB = (2b^(-r³f))²·T^(9r²)b^(99r²) ≤ (b⁻¹^12)².
- **BIG WIN: when only the final theorem is fixed, inline every single-use lemma whose statement repeats the final
  theorem's hypotheses** (h_coeff, h_ball, deg_le...). Inlined ~10 lemmas (~5k chars): a calc step `_ ≤ X := by gcongr`
  followed by the helper body (gcongr leaves exactly the helper's statement as the goal); `add_le_add ?_ ?_` in a calc step,
  then `· body1` `· body2` after the calc; `(..).trans (ofReal_le_ofReal ?_)` in a calc step + body after the calc;
  a generic-φ descent lemma inlined after `simp only [Φ, J2]` with `refine lemma .. (φ := fun c ↦ wave (ξ * c))
  (by fun_prop [wave]) (fun _ ↦ (norm_wave _).le) ..`; term lemmas inlined into `exact (le_mul_of_one_le_left ..).trans
  (hF.norm_floorForm_le hi ξ_unit.unit (fun _ ↦ (norm_wave _).le) fun Γ hp ↦ ..)` (ω as a `let` fvar is fine: rfl/defeq see
  through it); `hν` from `(by simp)` merged into the inner `(by simp)` (IsUnit.unit_spec).
- **`section` + `variable (hF : IsCutBessel F rep ρ s b W f)` + `include hF` + `end` PASSED** for 7 helpers (drops the
  ~33-char binder from each; `hF.rbX` dot calls keep working, statements not mentioning hF still get it). Keep the
  fixed theorem (own `hF` binder) OUTSIDE the section. Put non-hF helpers before the section.
- `variable [Nonempty I]` placed after the fixed defs (a def would pick up the instance) lets helpers drop `[Nonempty I]`.
- VERIFIED: `𝔰.G₁` in place of `(𝔰.middleGram (1 : ℂ)).G` in binders and in `∫ y : 𝔰.G₁ × 𝔰.G₁, ..` (G₁ is reducible;
  `rw [h9]` still matched); untyped `let J i p q := if i ≤ 𝔰.ϱ then .. else ..`, `let C := positionBall ..`,
  `let μ := hF.complexData.groupMeasure`, `let c := ‖(hF.formConst : ℂ)‖ₑ`, `let Φ x := ..`, `let σ := cellChart 𝔰 𝔰.ϱ z`,
  `let Γ := hF.gauge (..)`, `let c y := ⟪F y, F (y * x)⟫_ℂ`; binders `have J1 {i} (hi : i ≤ 𝔰.ϱ) (p q)`, `have head (l)`,
  lemma binders `(p q x)`; dropping ascriptions in `obtain ⟨⟨r0, r1⟩, r2, -⟩ := hF.haarRatio_ne_zero_and_groupMeasure_eq_smul`
  (they were no-ops; KEEP `r2 : μ = ..` when μ is a `let`, since rw needs the fvar form); untyped `obtain ⟨k, k', rfl⟩ :=
  cartan_decomposition hσ hp h`; inlining floorMeasure/support/density haves as refine args
  (`((ite_eq_right (by simp)).trans (ite_eq_left rfl))`, `(by simp [cellDensity])`, `(..ae_measureH_mem_besselH.mono ..)`);
  `rw [cellDensity, ite_eq_right (lt_irrefl _), toReal_ofReal (by positivity), posPart_def]` straight on a goal (no typed
  have); `exact e.1 (le_trans (by simpa .. using lintegral_Lp_add_le hg hh one_le_two) (add_le_add (e.2 hα) (e.2 hβ)))`;
  `rw [← (identDistrib_orbitMeasure_mul_right (F := ..) x h2).lintegral_eq]` (no typed h_translate); a `where`-lemma
  (isBesselFunction_sub) inlined as `have h3 : IsBesselFunction rep fun y ↦ F y - W y := { field := .., f u hu y := by .. }`;
  `fun u hu y ↦ congrArg g (by` multi-line tactics `)` for a FixesLeft argument; `(e : _ < (L + 1) ^ 1)` ascription to
  pin an implicit bound (works as an ARGUMENT); untyped `have := Nat.mul_le_mul_left (r ^ 3) h` facts for `lia`;
  `obtain ⟨d, e⟩ := exists_add_of_le ..` + `simp only [E, hF.rbA, hF.k_eq, e]` instead of `obtain ⟨d, rfl⟩` (avoids subst
  through many lets); an inlined lemma body proving `rbP` (pcp_top_eq) inside the integral_eq have.
- Trial copies again cheap and decisive: check 1 had a full copy (standalone descent) + an `example` for an inlined
  sub-proof; both passed and were adopted in check 2. Tiny `example`s tested `include hF` and the untyped `let J` (~300
  chars, check 2) before applying them file-wide in check 3.
- Results: orig 758 lines. Check 1 OK 383022 (with ~4k of trial copies), check 2 OK 379308, check 3 OK 378495,
  check 4 **OK 378441** (final, verified; file ~405 lines). Check 4 VERIFIED: removing `seal Finset.sum in` before rbE
  (not needed), `have h2 (u : ..besselU) (y)`, `⟨i, by lia⟩` for a `Fin (ϱ+1)` index from `hi : i ≤ 𝔰.ϱ`, and untyped
  `(k)` for `embedH k` in a lemma binder. All 4 checks passed with no failure: every golf in this file worked.

## Learned on New/Spanning/Frames/TopCorrelation.lean (scaledOrbitalIntegral, unfoldedPairing, step extension)
- Context = BesselVector. Fixed: `exists_step_function_extension`, `sum_sum_mul_integral_nonneg`,
  `lintegral_ofReal_re_sum_sum_mul`, `besselOrbitalIntegral_congr`, defs `PlaceData.scaledOrbitalIntegral/unfoldedPairing`,
  `PlaceData.besselVector_mul_left/continuous_besselVector/continuous_unfoldedPairing`, and in
  `IntegralPlace.IsLargeLatticeData`: `exists_gauge_isHead`, `eventually_scaledOrbitalIntegral_mul_eq_self`,
  `exists_isCompact_scaledOrbitalIntegral_support`, `integrable_inner_scaledOrbitalIntegral`, `floorForm_top_eq_integral`.
- **Helpers now taken (prefix `tc`)**: `New.Floors.tcB` (`Z.besselVector x c = P.extendedBesselChar F.levelUnit (x * (c.out :
  T.G)⁻¹)`, rfl), `tcR` (right invariance under F.congruenceSubgroup), `tcU` (unfoldedPairing at `(a * s⁻¹) (s*y, s*y*x)`),
  `New.Floors.IntegralPlace.IsLargeLatticeData.tcI` (⟪sOI p l, sOI q l⟫ = headDensity p q * ∫ unfoldedPairing),
  `tcP` (unfoldedPairing (k*l) integrable on quotientMeasureFrom i × G × G). Not exported (not fixed).
- Inlined 9 free lemmas: `sum_sum_mul_integral` (run `simp (disch := fun_prop) only [← integral_const_mul,
  ← integral_finsetSum]` on the goal, then `exact integral_nonneg h`), both step-function helpers, the generic
  besselOrbitalIntegral_apply / exists_ne_zero helpers, identDistrib_unfoldedPairing (its body went into the caller's typed
  `have hL : IdentDistrib ..`), integral_prod_prod_prod_prod_symm (4 inline `integral_prod_symm _ hI.integral_prod_right..`
  rewrites), the frameGram/besselH helper (`simp only [φ, (frameGram_diag_mul (h hk) _).2, (frameGram_diag_mul (h hg) _).1]`),
  the modulus helper. File 761 lines / ~38k -> ~330 lines; subtree 370887 (check 1) -> 369403 (check 3).
- VERIFIED: `(ofReal_integral_eq_lintegral_ofReal h.re (.of_forall ..)).symm.trans (congrArg ENNReal.ofReal (integral_re h))`
  (RCLike.re vs Complex.re is defeq for `exact`); besselOrbitalIntegral coordinates by defeq: `ext ⟨i, j⟩; refine
  integral_congr_ae (.of_forall fun y ↦ ?_); by_cases hy : W y = 0 <;> simp [hy, h_eq]`; **`generalize weylElem 𝔰.ϱ p * l⁻¹ = γ
  at h0 ⊢` before `simp [hy, H]`** (else simp normalizes `(w * l⁻¹)⁻¹` first and the hypothesis H no longer matches);
  untyped `obtain ⟨_, ⟨u, rfl⟩, hu⟩ := (dense_of_ae P.ae_isUnit).inter_nhds_nonempty h0` (rcases sees through Set ∩/setOf), then
  apply `hu (y, w) ⟨..⟩ h` directly; holes in an obtain type `obtain ⟨hO, hK, -⟩ : IsOpen (L : Set _) ∧ IsCompact _ ∧ _ := lem`;
  `exact ⟨gauge (star α * α) (by simpa using hp.self_of_nhds 0 (Nat.zero_le _)) (by simp [mul_comm]), hp, hq⟩` (IsHead is
  defeq to the let predicate); `have hn := Γ.lemma ..` + `simp only [unfoldedPairing, inner_conj_symm] at hn ⊢` + `rw [.., hn]`
  instead of a typed have + simpa; `have hP := tcP Z p q le_rfl (one_mem _)` + `simp only [show .. by simp [descConv], mul_one]
  at hP`; `have hJ := (..).integral_prod_left` + `rw [show .. by ..] at hJ` (projections `(k, y).1` are fine for `exact`);
  final calc replaced by `rw [← integral_congr_ae hf, integral_const_mul, ← integral_prod _ hJ, hL.integral_eq, ..]`;
  `(Ne.ne_or_ne 0 hz).elim (lem .. hy) (lem .. hy)` for a 2-case obtain; partial applications whose implicit `y` is fixed only
  by the anonymous-constructor slot (`⟨Γ.hasMatrixSize_of_ne_zero hw hp hl' (fun e ↦ hz (by simp [Φ, .., e])) fun e ↦ ..,
  ..⟩`); `refine Eq.trans_le ?_ (mul_le_mul_of_nonneg_left h3 (by simp))` + the old calc step's simp (drops a restated RHS);
  `(show Continuous fun r : .. ↦ .. by fun_prop).continuousAt.eventually_mem (..)` as a term; untyped `let M₂ := ..prod ..`,
  `let S := {y : T.G | ..}`, `have hw := isCut_besselVector Z`, `let z := k * τ * ..`.
- **FAILED: `mul_le_mul_left'` = Unknown identifier in this Mathlib.** Use `mul_le_mul_of_nonneg_left h (by simp)` (works).
- RENAME PITFALL again: replace_all `y_mem`→`m1` turned `eventually_mem` into `eventuallm1`. Never replace_all an `x_mem`/
  `x_le`/`x_ne` local; `h_near` contains `h_ne`, `h_pairing` contains `h_pair` (rename the longer one first). Re-Read the file
  after a batch of renames before checking.
- Workflow: check 1 = full rewrite (passed outright), check 2 = renames + 3 trial copies (only a lemma-name error), check 3 =
  adopt copies + 9 golfs (all passed), check 4 = 4 small golfs in 4 different declarations (revertible per decl):
  **OK 369340 (final, verified)**. Check 4 VERIFIED: untyped `let θ := F.floorMeasure 𝔰.ϱ` (the `unfold η θ` still works),
  `let Φ (k : T.G) y := unfoldedPairing Z p q (k * l) y`, a membership `have m1` inlined into `⟨(y, y'), ⟨lem .., lem ..⟩, ..⟩`
  after a `set y'`, and `refine Eventually.curry_nhds (p := ..) ?_` + `exact (finite_le_nat 𝔰.ϱ).eventually_all.2 fun i _ ↦
  (show Continuous .. by fun_prop).continuousAt.eventually_mem (..)` (term form; HO unification of `?p i x` is fine).

## Learned on New/Spanning/Frames/TopFloor.lean (fiberPairing, headSumNormSq, lastEntryDensity)
- Context = FiberMeasures + TopCorrelation. Fixed: defs `PlaceData.fiberPairing` (open scoped Classical in + `/-- c -/`),
  `headSumNormSq`, `lastEntryDensity`; thms `PlaceData.headSumNormSq_eq_sum`, `orbitPoint_mem_lastVectorQuadric` (own
  binders), and in `IntegralPlace.IsLargeLatticeData`: `two_le_card`, `sum_headSumNormSq_le_fiberPairing`,
  `exists_step_function_eqOn_fiberPairing`, `integral_lastEntryDensity`, `continuous_lastEntryDensity`,
  `sum_lastEntryDensity_nonneg(_and_eq_inv_mul_lintegral)`.
- **Helpers now taken (prefix `tf`)**: `New.Floors.tfB` (l'*l⁻¹ ∈ besselH from equal orbitPoints), `tfM` (floorGroup ϱ maps
  lastVectorQuadric to itself), and in `New.Floors.IntegralPlace.IsLargeLatticeData`: `tfP` (= old fiberPairing_orbitPoint:
  fiberPairing Z p q (orbitPoint top l) = ∫ k, ⟪sOI p (k*l), sOI q (k*l)⟫ ∂measureH), `tfH` (headSumNormSq ≥ 0), `tfN`
  (∑∑ R * fiberPairing ≥ 0), `tfS` (sOI invariant under besselH ⊓ congruence on the left), `tfF` (floorForm top = ∫ over
  floorQuadricMeasure top), `tfI` (fiberPairing ∘ vectorOfLastEntry integrable). Not exported.
- **Split the `variable` line to keep an instance OUT of helpers**: helpers declared before `variable [P : IntegralPlace A] ..`
  do not get `P` auto-included, so they can be called from a fixed lemma with its own `{A} [SemilocalField A] ..` binders
  and no IntegralPlace instance (cheaper than `omit .. in`). Fixed defs placed after the second variable line PASSED.
  `variable {π} [IsHermitianUnit (latticeMiddleGram 𝔰 N).splitGram]` must come AFTER the def that binds that instance itself.
- FAILED: `· simp` for `μ K * ∑ θ : i (IsEmpty i), .. ≤ ..` (keep `rw [univ_eq_empty, sum_empty, mul_zero]` + `exact zero_le`);
  `refine exists_step_function_extension hI ((hC.inter_right (isClosed_of_entries_eq_one mem_floorGroup)).image ..)
  (fun x hx ↦ ?_) ..` ("don't know how to synthesize implicit C/s/t/p/H/l": give the compact set a typed `have hK`);
  `filter_upwards [P.ae_isUnit] with _ ⟨t, rfl⟩` (Application type mismatch; keep `⟨t, ht⟩` + `subst ht`);
  untyped `have := F.card_eq` + omega for two_le_card (keep the typed have); one-shot `simp [headSumNormSq, inner, mulVec,
  dotProduct, mul_sum, sum_comm (γ := ..), mul_comm, mul_left_comm]` for headSumNormSq_eq_sum (keep the 3-step calc).
- VERIFIED: `obtain ⟨hl₀, rfl⟩ := hl θ₀` (substitutes e := orbitPoint (l θ₀)) instead of a restated `∃ l₀`; untyped `let β θ :=
  l θ₀ * (l θ)⁻¹`; inlining a generic sum-of-indicators lemma into a calc step via `by_cases H : ∃ θ, g * β θ ∈ K` +
  `Fintype.sum_eq_single θ fun θ' h' ↦ indicator_of_notMem (fun h ↦ h' (h_sep θ' θ (by simpa [β, mul_assoc] using
  mul_mem (inv_mem h) hθ))) _` + `simp [I, headSumNormSq, hc θ g hg hθ]` (closes `≤` by le_refl); `h.choose_spec.1/.2` +
  `rw [fiberPairing, dif_pos h]` + `refine .trans ?_ ((⟨measurable_mul_const _, ..⟩ : MeasurePreserving (· * c) μ μ)
  .integral_comp (measurableEmbedding_mulRight _) fun k ↦ ..)` + `simp only [mul_assoc, inv_mul_cancel, mul_one]`;
  besselOrbitalIntegral coordinate substitution without a 250-char `change`: `unfold scaledOrbitalIntegral; congr 1; ext i;
  refine (integral_mul_left_eq_self _ k).symm.trans (integral_congr_ae (.of_forall fun y ↦ ?_)); simp [..]`; sums of
  densities WITHOUT the sum_lastEntryDensity_eq helper: `simp only [lastEntryDensity, ht, mul_left_comm (R _ _), ← mul_sum]`
  pulls the constant out of ∑∑; `rw [lintegral_ofReal_re_sum_sum_mul (fun a b ↦ tfI ..) fun x ↦ tfN Z hR ω _]` straight on
  the goal; untyped `obtain ⟨Φ, hS, hU, -, hE⟩ := exists_step_function_eqOn_fiberPairing Z p q` and
  `obtain ⟨si, se⟩ := F.integral_floorQuadricMeasure_top hN h.two_le_card (f := g) (.mul (by fun_prop) hc) hS.mul_left`
  with an untyped `let s t := ..` for the slice (`si.congr fe`, `rw [← integral_congr_ae fe, se, ..]` see through the let);
  `(Φ_eq _ (orbitPoint_mem_lastVectorQuadric hl)).trans (tfP Z p q hl)` as a simp lemma; term-mode tfM with
  `he.1 i hi`/`he.2` on `e ∈ lastVectorQuadric T` (projections unfold the def); untyped `obtain ⟨h3, h4⟩ := tfM hl hx`.
- Also VERIFIED (checks 3-4): inlining the single-use section lemma (exists_section_orbitPoint) as a typed
  `obtain ⟨σ, s1, s2⟩ : ∃ σ .., .. := by <body>` inside a bullet; `have hb := isClosedEmbedding_vectorOfLastEntry (𝔰 := 𝔰)
  (π := π) (t := p 𝔰.ϱ)` (named implicits instead of an 80-char type ascription; the unit auto-coerces); untyped
  `have hw := (isDisintegration_normFiberMeasure h.two_le_card).continuous_integral (..) (..)` (later `change` sees through
  `Φ ∘ v`); `(by fun_prop : Continuous fun z : .. ↦ ..)` inline; untyped `let g e := ..`, `let c a := sOI Z (ω a) l`,
  `let f (l : T.G) := ..`; a typed `have hT : ∫ Φ .. = ∫ fP ..` replaced by the simp arg `integral_congr_ae (g := fun x ↦
  fiberPairing Z p q (vectorOfLastEntry π t x)) ((ae_.. hN h.two_le_card t).mono fun _ ↦ hE _)` (giving `g` lets the
  unifier infer `f`); `unfold scaledOrbitalIntegral; congr 1; exact besselOrbitalIntegral_congr _ fun y _ ↦ by simp [..]`
  (exact fixes γ γ' before the by-block; replaces a typed `have h (y)` + rw).
- Renames: Φ_supp/Φ_unif/Φ_eq/Φ_cont → hS/hU/hE/hc, h_xxx → 2-letter names (checked substrings: avoided `h_ne`, `h_eq`
  replace_all; edited those occurrences one by one).
- Results: check 1 REJECTED 360777 (3 local errors), check 2 main clean (2 failing trial examples), check 3 OK 360150,
  check 4 **OK 359904** (final, verified). File 747 -> ~370 lines (~47k -> ~23k bytes).
