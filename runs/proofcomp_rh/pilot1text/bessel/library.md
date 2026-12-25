# Library

## Checker rules learned (from New/Spanning/Bessel/Average.lean)
- Named fixed `def:` AND named fixed `instance:` entries are compared VERBATIM (text). Even a
  harmless `_` for an explicit arg in a named instance body gets "changed". Comments and
  docstrings inside/before them CAN be deleted (not flagged). So you can only golf them by removing comments.
- `instance::` (anonymous) seems to map to ONE anonymous instance (probably the last one in the file):
  changing `instance : μ.IsHaarMeasure where` was flagged, but changing an earlier anonymous instance
  to `inferInstance` or deleting it was not. Only delete anonymous instances Mathlib can derive
  (check with `inferInstance` first). Keep the ones downstream needs (IsClosed, IsOpenPosMeasure).
- Helper lemmas referenced by name inside verbatim bodies must keep the name and a compatible signature.
- Unclosed `namespace`/`section` at EOF is fine: drop the trailing `end X` lines.
- Variable commands can be merged (`variable {𝔰} {ε ...} ...`); theorems only pick up variables they mention.
- One `open A B C D` line after `namespace New` works for both root and `New.*` namespaces.
- `rcx check` with failing test `example`s still reports errors per line. Use it to try
  several variants in one check (errors are localized).
- CORRECTION: the "[checks used: 1/6]" counter is BUGGY (counts entries with "json" in `ls .checks`, but
  entries are dirs 000…) so it ALWAYS prints 1/6, pass or fail. Count runs yourself; every run counts.
- SCORE IGNORES COMMENTS/DOCSTRINGS (deleting ~25k chars of docs changed subtree size by 0). Only code
  golf counts. Deleting docs is harmless (incl. structure-field docstrings, not flagged).
- Fixed THEOREM statements are compared TEXTUALLY: dropping a binder like `(y : 𝔰.G₁)` that duplicates a
  section variable (identical elaborated type) is flagged "statement changed". Keep binders+hyp names.
- If statement check fails, the build is NOT run (no errors shown): fix statements first.
- `omit [StarRing R] in` can be dropped (unused instance arg only warns). `conv_lhs => rw` → `rw` ok.
- Environment: Bash only allows simple commands (`./rcx check`, `ls -la`, `wc`); grep/cp/pipes are
  denied. Use Read on files. Keep the last passing text in your head (Edit-revert if a batch fails).

## Names (Lib.DiscreteSeries.Bessel / RealPlace / Filling), as used in New.Spanning.Bessel.Average
- `mem_partialUnitriangularGroup_of_mem_floorGroup (toBesselH_mem h) : embedH h ∈ besselS`
- `besselS_le_normalizer_besselU`, `mem_normalizer_iff` (Subgroup), `mem_besselU`, `mem_besselS`
  (`g ∈ besselS ↔ ∃ u ∈ besselU, ∃ h ∈ _, u * h = g`; give `embedH h` explicitly, `_` makes the final
  `simp` fail)
- `isClosed_of_entries_eq_one mem_besselU : IsClosed (besselU : Set _)`
- `measurePreserving_conj_bessel mem_besselU besselS_le_normalizer_besselU (hg : g ∈ besselS)`:
  MeasurePreserving of `u ↦ ⟨g*u*g⁻¹,_⟩` on `besselHaar` (`simp` unfolds it, no `let` needed)
- New.Spanning.Bessel.Average: `Shape.embedH_mem_besselS`, `Shape.embedH_conj_mem_besselU_iff h g`,
  `Shape.mem_besselGraph` (Iff.rfl), `Shape.mem_besselGraph_iff_mul_inv_mem`, `Shape.besselGraphChart`
  (@[simps!] homeomorph U×K ≃ₜ besselGraph), `besselGraph_fst_mem_besselS` (@[simp]).

## Tactics/patterns that worked
- `type_of% a` as a short type annotation (`let c (x : type_of% a) : type_of% a := ⟨..⟩`).
- Untyped binders when the type is inferable: `lemma foo (h) (g : 𝔰.G₁) : embedH h * g ... ` and `{s}`.
- `(hf.measurePreserving _).of_semiconj hga (fun q ↦ Subtype.ext (by simp [..])) (by fun_prop)).map_eq`
  works without type ascriptions on the semiconj or skew_product: `.map_eq` unification fills in the measures.
- `seal Finset.sum in` before a lemma could be dropped with no trouble.

## From New/Spanning/Bessel/Basic.lean (code saved ~4.2k of ~198.9k subtree; 7 runs)
- Lib lemmas: `exists_besselU_mul_toBesselH hs isUnit_one : ∃ u ∈ besselU, ∃ k, s = u * toBesselH 𝔰 1 k`
  (`embedH k` = `toBesselH 𝔰 1 k`); `frameVector_mul_of_mem_besselFixer (mem_besselFixer_of_mem_besselH
  (toBesselH_mem k))`; `frameVector_eq_sum a hu : frameVector y a = ∑ b, frameMatrix s b a • frameVector (s*y) b`;
  `frameMatrix_unitriangular hu a b (h : b ≤ a)`; `mem_partialUnitriangularGroup_of_mem_besselU hu : u ∈ besselS`;
  `U.norm_inv`, `U.one_le_norm _`, `mem_U.1 y.2`; `exists_mul_unipotentOf_dualCols_eq h1 h2`.
- This file's fixed API: `besselLength`, `orthoFrame y = gramSchmidt ℂ (frameVector y)`, `gramSchmidtMatrix`,
  `norm_orthoFrame_mem_Icc`, `besselLength_le_of_dual`, `realFrameGram_eq_inner γ y a b`, `frameDisc`, ...
- Worked: untyped `have h a b : …` (types from usage); `have h0 := one_pos.trans_le hM`; `set A := e`;
  `let v (a : Fin n) := c • f a` (no result type); `∃ k, …` / `∃ q, …` without binder types;
  `obtain ⟨q, hq⟩ : T := by refine lem ?_ ?_ <;> ext a b <;> simp only […]` then `exacts [t1, t2]`;
  `grw [← h_len x (by lia), ← norm_inner_J₁_le, hp]` instead of a 3-step calc (← rewrites RHS of ≤);
  `le_of_mul_le_mul_left (by simpa … using …) (norm_pos_iff.2 h)`; simp terms with mvars like
  `simpa [(mem_besselU0_iff.mp (one_mem _)).2]`; tactic calc `_ ≤ X := le_mul_of_one_le_right (by positivity)
  (by linarith)` / `_ = _ := by ring`; positivity uses hyps like `2 ≤ b`; `h.trans (dotProduct_comm ..)`;
  factor a duplicated obtain+have into a helper returning `∃ u ∈ S, ∃ k, s = … ∧ P`.
- FAILED: `refine Fintype.linearIndependent_iffₛ.1 hli _ _ ?_ a` (Type mismatch; HO unification of the two
  `_` fails). Keep explicit `(C · b) (g · b)` with a `set C := … with hC`.
- Use file-specific helper names (e.g. `zb1`…) to avoid clashes with helpers in other files.

## From New/Spanning/Bessel/LargeFunction.lean (subtree 191.9k→189.96k; 5 runs, 2 failed builds early)
- Prefix used here: `zl0`…`zlf` (non-fixed helpers in `New.DiscreteSeries`). Next files: pick a new prefix.
- BIGGEST CHEAP WIN: rename every non-fixed lemma to a 3-char name and shorten local hyp names
  (`h_frame`→`hF`, …) with Edit `replace_all` (~1.6k chars here). Do NOT rename binders appearing in
  fixed statements (rename them only inside non-fixed lemmas). CAREFUL: replacing `"h_form "` (with
  trailing space) ate the space → `hQa b`; replace the bare identifier, then check substrings
  (`enorm_besselIntegrand` ⊂ `lintegral_enorm_besselIntegrand_le`: replace the longer one first).
- Coercions: G₁, U(1), USign elements are subgroup-of-GL: `(g : Matrix 𝔰.BesselIndex 𝔰.BesselIndex ℂ)`
  ≡ `g.1.1`, `(s.val.fst : Matrix ..)` ≡ `s.1.1.1.1`, `(s.val.snd : Matrix 𝔰.κ 𝔰.κ ℂ)` ≡ `s.1.2.1.1`,
  `.val`/`.fst`/`.snd` ≡ `.1`/`.1`/`.2` (same Expr; rw/simp still match fixed-statement terms).
- `obtain ⟨⟨⟨u, hu⟩, h⟩, rfl⟩ := 𝔰.besselGraphChart.surjective s` to split s ∈ R as h·u.
- Inlining a single-use ∃-lemma: after the `rw` chain, `congr 1` to drop a common left factor `A⁻¹ * _`
  and finish with the lemma's `simp`. Worked.
- `refine .trans ?_ (lemma (f := fun g ↦ …) (by fun_prop)).symm` replaces `have h : <long eq> := …; rw [h]`.
- FAILED: `(measure_mono fun s hs ↦ ⟨…⟩).trans h` — the dot-notation receiver is elaborated
  without postponing → "⟨...⟩ expected type could not be determined". Fix: `fun s hs ↦ ?_` in a
  `refine`, then `refine ⟨…, ?_⟩` afterwards.
- FAILED: `have := continuous_besselIntegrand x h_cont` (implicit `l v` not inferable): keep the type.
- Worked: dropping a long `obtain ⟨..⟩ : ∃ x, … := lemma …` annotation when args fix all mvars;
  `have := (lem (ε := ε) x).continuous` feeding an autoParam/fun_prop; `(by grind : T)` inside `mod_cast`;
  `Pi.one_apply _`→`rfl`; inlining `IsMulRightInvariant`/`IsFiniteMeasureOnCompacts` `have`s was
  unnecessary (global instances found) → deleted.
- Lib names seen (LargeFunction): `lintegral_orbitMeasure_lintegral (f := …) hf`, `measure_ball_ne_top_of_isProperMap`,
  `measure_sublevel_ne_zero _`, `lintegral_decay_le μ (j := j) hproper (h0) pt`, `norm_dsCoeff_le_pow`,
  `isIdempotentKernel_dsCoeffInFrame h_gap`, `formalDegree_pos`, `IsPosition.period_lower_bound_of_surjective`,
  `witt`, `mem_besselS_iff_frameImage`, `exists_besselU_mul_toBesselH h isUnit_one`, `frameMatrix_unitriangular`.

## From New/Spanning/Bessel/CutTailBound.lean (subtree 186076 first pass → 185293; 6 runs, 1 failed)
- Prefix `zt0`…`zt9` (namespace `New`). Fixed: `besselCutoff`, `besselCut` (defs), `formalDegree_mul_volume_ball_le`,
  `IsBesselFunction.besselCut`, `exists_isCutPair_besselAverage`. Non-fixed helpers kept: `zt0`
  (`‖(frameEquiv g).1.1‖ = ‖g.1.1‖`), `zt1`/`zt2` (decay integral bounds), `zt4` (= old
  `IsBesselFunction.smul_of_invariant`, a•Y Bessel if `a` besselS-invariant), `zt5` (`∃ c:ℝ, ‖c‖ₑ^2*q = k`),
  `zt6` (`besselCut_apply`, rfl), `zt7` (`‖cut y‖ₑ ≤ ‖F y‖ₑ ∧ ‖cut y - F y‖ₑ ≤ ‖F y‖ₑ`), `zt9`.
- BIG WINS: inline single-use lemmas with long statements into the one call site. Whole lemmas
  (`exists_isDecayMajorant_besselAverage`, ~800-char statement) became a `have hw : IsDecayMajorant … := {…}`
  inside the fixed theorem; a single-use lemma used inside a structure FIELD can be inlined as
  `field := by …` (field's goal shape is unknown but `show <concrete form>` / term-mode steps unify by defeq,
  e.g. `FullOrCut.select F G .cut y` ≡ `G y`). To keep abstract names while inlining:
  `obtain ⟨w, a, hw⟩ : ∃ w a, P w a := ⟨_, _, hw⟩`.
- Shared hypotheses of 2 adjacent helpers: `section` + `variable (hg …) {b : ℝ} (hb …)` + `include hg hb …`
  … `end` (must `end` before any fixed theorem, or `include` adds args to it!). Saved ~50 chars.
- `.ofReal` (dotted) works where the expected type is known: `∫⁻` integrands, binop with an ENNReal leaf,
  calc steps after the first (prev RHS type annotates `_`). FAILED: first calc step `_ ≤ .ofReal a * .ofReal b`
  (no typed leaf) → "failed to synthesize Trans instance" on the NEXT step. Use `ENNReal.ofReal` there.
- `by` blocks inside `rw [lem (by tac)]`/`grw [...]` run AFTER the rewrite unifies, so mvars get fixed by the
  match. Outside rw (e.g. `exact`), `pow_le_pow_right₀ (by linarith) (by lia : n ≤ m)` needs the ascription.
- `grw`/`kabstract`/`ring`/`simpa`'s final exact all see through `let`/`set` variables (zeta-delta); `simp`
  needs `simp [Φ]` to unfold a let. `set W := e` AFTER `have h := lem …` rewrites `e`→`W` in h (do haves first).
- Worked: `contrapose! hy` (no `with`), `hR ▸ term` for `Continuous W` from `convolve W k = W`,
  `let F : C(_, _) := .mk fun y ↦ c • W y`, `(ε := ε)` droppable where `UnitarySignFrame` outParam fixes ε,
  untyped `{x v} (y)` binders, `(hL : ∀ a, |l a| ≤ L)`, `have h (g) (hg : g ∈ {g : 𝔰.G₁ | …})`,
  `simpa [F, convolve, smul_comm _ c, integral_smul] using congrArg (c • ·) (congrFun hR y)`.
- Lib names: `integral_tail_le hL M hM`, `measurePreserving_frameEquiv.lintegral_comp (f := …) (by fun_prop)`
  (keep `(f := …)`), `norm_dsCoeffInFrame_le h_gap hj g`, `enorm_besselAverage_le x hv`,
  `lintegral_decay_le_besselBallVolume x y`, `lintegral_unfold_besselGraphMeasure (x := x⁻¹) φ hφ`,
  `besselLength_besselS_mul hs`, `besselLength_le_norm_inv_mul_mul_besselLength x`, `le_scaledBesselLength hb h`,
  `one_le_scaledBesselLength ..`, `lintegral_enorm_sq hI hW.memLp_top`, `hW.continuous_convolve k.integrable`,
  `mul_le_mul_right (h : b ≤ c) a : a * b ≤ a * c` (ENNReal, this Mathlib), `ENNReal.mul_le_mul_iff_right (a := X) h0 htop`.

## From New/Spanning/Bessel/SchurBound.lean (subtree 180925 after check 3; file ~13.3k→~7.5k code chars)
- Fixed: only `IsBesselFunction.hasSchurBound_of_convolve_eq` and `…lintegral_enorm_sq_integral_inner_translate`.
  ALL 8 helper lemmas (incl. 1000-char-statement `exists_derivative_kernels`, an induction lemma) were inlined
  into the fixed theorem as `let`/`have` (induction inside `have key (w : List _) : … := by induction w with …`).
  Biggest single win of all files so far. Check 1 of the merged version had only ONE error.
- `RealPlace.HasSchurBound F rep B C` is built as `⟨fun w ↦ ⟨convolve F (X w), cont⟩, (F = V []), fun w ↦
  ⟨IsBesselFunction .., fun γ Z t hZ ↦ deriv, fun hw φ hφ ↦ L²-bound⟩⟩` (V w : C(G₁,E)). In subgoals mentioning
  `⇑(V w)`, `simp only [h, ContinuousMap.coe_mk]` works (rewrites inside the mk); `rw` would hit beta-redexes.
  Terms are checked by defeq, so pass terms when possible.
- IsBesselFunction is a structure ⟨toIsBoundedMeasurable, map_unipotent_mul, map_unitary_mul⟩; dot-notation
  `hF.convolve_assoc`/`hF.continuous_convolve`/`hF.convolve_right` resolve through the parent IsBoundedMeasurable.
- Lib lemmas like `hF.integral_inner_translate rfl (by simp) hF.map_unipotent_mul F_int hk (by simp
  [HCParam.dsCoeffInFrame]) F_conv z g` and `hF.lintegral_sq_convolve_convolve_le … F_conv hd hc hφ` have an
  implicit (degree d) fixed ONLY by the expected type: dropping the ascription → the `by simp` arg fails
  ("unsolved goals"). A PARTIAL ascription suffices: `(… : _ = _ / (l.formalDegree : ℂ) * _)` and the calc step
  `_ ≤ ENNReal.ofReal (_ / l.formalDegree) * _ * _ := lemma …` (use `ENNReal.ofReal`, not `.ofReal`, if the
  previous calc step was `_ = _`).
- `calc _ = _ := by simp only [convolve.eq_1 …, inv_inv] <;> rfl` then `_ ≤ … := lemma` WORKS: tactic blocks of
  calc steps run after later steps' terms fix the `_`.
- PITFALL: `simp [X, he]` with `X` a let whose body contains `(smear l.dsCoeffSmooth.val) (b w) …` failed:
  default simp first rewrites inside (e.g. `.val`), so `he : (smear …) (b w) = ↑x` no longer matches. Fix:
  `simp only [X, he]` first, then the full `simp`. (Original code hid it behind an opaque `let S := smear …`.)
- `smear f` has an autoParam continuity arg: write `(smear l.dsCoeffSmooth.val) β` with the parentheses.
  `IsBoundedMeasurable.of_continuous ⟨C, bound⟩` has an autoParam continuity arg too.
- `h ▸ term` worked for `Integrable (X w)` from `hX w : convolve k f = X w` and for
  `Continuous (F ∘ π.invFun)` from `F_conv ▸ (hF.continuous_convolve hk.integrable).comp π.continuous_invFun`.
- `rw [F_conv]` where the goal has a `let k := fun g ↦ …` fvar and F_conv has the lambda: works (kabstract defeq).
- `have key (w : List _)`: `w.length` needs the head type known; `List _` suffices, element type fixed later.
- FINAL: subtree 180739 (6 checks: 1 fail, 1 fail, OK, fail, OK, OK). Later golfs that WORKED: dropping
  `(J := 𝔰.J₁)` from `← integral_comp_frameEquiv` (in rw and simp); `let M := A * Matrix.single i j (1:ℂ) * B`
  without type; inlining a norm `have` as `rw [show ‖M‖ = 1 by simp only [M]; rw […]; simp […], …]`
  (`simp only [M]` unfolds a let so `rw` can see inside); `IsBoundedMeasurable.of_continuous ⟨_, bound⟩` with
  the autoParam continuity; `simp only [convolve, inv_inv] <;> rfl` instead of `convolve.eq_1 (…)`;
  `simp only [hFX]` alone (no `ContinuousMap.coe_mk`) before `.congr_deriv (hasDerivAt_smear …)`;
  `mul_le_of_le_one_right (norm_nonneg _) h1 : a * b ≤ a`.
- FAILED golfs: dropping `show ‖h_gap.toL2 x‖ ^ 2 = _` before a simpa (DsModule norm only defeq);
  dropping `(… : ℂ)` / `(… : USign ε)` ascriptions in a calc first term used by `simp only` (broke it).
- Workflow that paid off: save each passing version to a file outside `src/` (e.g. `best_checkN.lean`) via
  Write; batch 3-5 independent experiments per check (errors in nested `by` blocks are local, the rest of
  the proof is still checked); revert only the failing ones.

## From New/Spanning/Bessel/FillingData.lean (subtree → 176662; checks: fail, fail, OK 176788, OK, OK, fail→reverted)
- `cp` is DENIED too: track post-check edits yourself so you can Edit-revert exactly to the last passing text.
  Experiments in the LAST check are free only if you can restore the verified text byte for byte.
- Fixed: `card_X₀`, `filling` (verbatim def; its body calls `D.exists_besselSystem v` and
  `D.natCast_levelPrime_dvd_iff i r`, so those names and argument shapes are pinned), the anonymous `HasLogLower`
  instance, `unitarySignFrameY`, `isDiscreteSeriesBessel_filling_besselSystem`, `levelX_zero_eq_comap`. Prefix `zf0` (the Schur
  rep lemma, kept generic), `zf1` (exponent inequality).
- BIG WIN (compiled on the 1st try): all ~10 single-use helpers inlined into `exists_besselSystem`. Patterns:
  * Named arg whose type fixes implicit params of the callee: keep the statement as an ascription,
    `(hb := (by tac : T))`, or `(h_rank := (hS ▸ D.le_of_hasLogBound : T))` with `hS : D.shape.k = D.k`
    (▸ rewrites the expected type, then the instance lemma fires).
  * Keep ONE arg as a term carrying the statement (`D.zf1` fixes the implicit `m`), so other args can be `by`
    blocks (`(by rw [pow_mul]; exact lem …)` for the volume bound): `by` args run after all term args.
  * Use positional args instead of `(hb_large := …) (hr := …)` when context.lean shows the signature order.
  * Drop `obtain ⟨…⟩ : ∃ …long… := lem …` ascriptions when the arguments determine everything.
  * Structure instance: `Index := _, besselFn := _, deg := _, rep := _` are filled in by later fields
    (`isCutPair := ht`, `deg_pos := …`). Field proofs inline: `hasSchurBound := fun P hP ↦ by rw [← hN]; exact …`.
  * Untyped `have hN := ht.lintegral_sq_full_eq` / `have hF := ht.isBesselFunction .full` work
    (`FullOrCut.select F G .full` ≡ F by defeq for `exact`).
  * Put grind/omega helpers at the top of a big proof (small context), as in the original small lemma.
- Worked: `type_of% B.val` / `type_of% (rep 1).val` as types; `unitaryGroup _ ℂ`; `(g : U 1)` and
  `let rep : U 1 →* unitaryGroup _ ℂ := .mk' (fun g ↦ ⟨_, hU g⟩) (by simp …)`; in statements
  `∀ M, (∀ h, Commute M (rep h).val) → M ∈ Set.range (scalar _)`, `∃ v, ∀ k, inner ℂ v (… v) = …`, `∀ h,`;
  `.subtype_mk (by simp only [hφ]; fun_prop) hU` as an anonymous-constructor component; `have h : LHS = _ := lem _`;
  `calc _ = …` as the first step (term-mode and tactic-mode); `_ = _ := by rw [hX]` as the last step; `set x := e` + `simp [x, …]`;
  `obtain ⟨u, hu⟩ : ∃ u : Unit → _ → ℤ, …`; untyped `have hA (i) : …`, `hq (p)`, `hY (y) (j)`, `h' (g)`;
  removing `section`/`end` (part-1 opens leaking into the verbatim def was fine); dropping `open CStarRing`.
- FAILED: `by simpa using (h …).2` to clear `star (star w)` → deterministic TIMEOUT (kills the whole decl →
  "kernel unknown constant" downstream); `star_star w ▸ (h …).2` worked. `tauto` on `(A ∧ B) ∧ C ↔ C ∧ B`
  where `C.1 : A` only by defeq (membership). `(by simpa using f⏎ args : T)`: continuation lines inside a `by`
  must be indented past the tactic's column (otherwise a parse error). `let _ := D.unitarySignFrameY.toSignFrame` (no type)
  breaks `simp [← integral_comp_frameEquiv (J := …)]`: keep `let frame : SignFrame D.shape.J₁ ε := …`.
- Kept untested: `seal Finset.univ in`, `(hu := (hu.hasGap () _ : … .HasLargeGap (D.r ^ 7)))`, `open Norms.L2Operator`
  (probably supplies the scoped matrix C*-algebra instance needed by `CStarAlgebra.isStrictlyPositive_iff_eq_star_mul_self`).
- Lib names: `exists_isCutPair_besselAverage`, `besselBallVolume_le_of_period x hc hg (by positivity) he hp`,
  `(hs v).exists_stationary_point`, `Floors.exists_hasLocalBounds_of_isCutBessel ⟨ht, hR, hI⟩ …`,
  `formalDegree_pos hg`, `isIdempotentKernel_dsCoeffInFrame hg`, `integrable_besselIntegrand x hc hn hg y`,
  `Orbital.harish_chandra_degree_and_orbital (hg.mono D.nat_le_of_hasLogBound)).1`.

## From New/Spanning/Bessel/GramSection.lean (subtree 170414; checks: REJECT, OK 170787, OK 170639, OK 170454, OK 170414)
- CHECKER: `open scoped Classical in` + docstring + fixed `def gramSection`: deleting the docstring BETWEEN them
  gave "missing target def:gramSection". Keep docstrings right after `open … in` before fixed defs (they're free).
- Fixed API here: `invCorner`, `Shape.openCell` (={Z | det Z ≠ 0 ∧ ‖invCorner Z‖ < 1}), `oneSubNormSqInvCorner`,
  `IsBoundedInCell Z P` (fields = `.1` mem_openCell, `.2` ‖Z⁻¹‖≤P, `.3` ‖Z‖≤P, `.4` (√ν)⁻¹≤P), `diagLast`,
  `sectionCoeff/Frame/Matrix`, `gramSection`, `mem_openCell` (Iff.rfl), `mem_openCell_iff` (↔ 0 < gramDiscReal),
  `gramDiscReal_eq_norm_det_sq_mul`, `isOpen_openCell`, `oneSubNormSqInvCorner_pos`, `sqrt_eq_sqrt_…` (@[simp]),
  `differentiableAt_sectionMatrix`, `IsBoundedInCell.{of_mem_ball, gramDiscReal_div_two_le, norm_sectionMatrix_le}`,
  `sectionMatrix_mul_frameCols`, `coe_gramSection`, `gramSection_eventuallyEq`, `measurable_gramSection`,
  `realFrameGram_gramSection`, `exists_eq_mul_gramSection_mul`. `sectionMatrix_isometry` is pinned (used in the def).
  Prefix used: `zg*`.
- `hZ.1`/`hZ.2` on `hZ : Z ∈ 𝔰.openCell` (set-builder def with ∧) works: replaced every `(mem_openCell.1 hZ).2`.
  Chains like `hZ.1.1.isUnit`, `hZ.1.2` (structure field, then set membership) work.
- WIN: a hand-written Gram-of-framePair lemma (~900 chars) replaced by context's `gram_framePair 1 (star_one ℂ)`:
  `witt ⟨I, by simp⟩ isHermitian isUnit (hL hγ) (hL hS) (by rw [realFrameGram] at hγ hS; simp only
  [gram_framePair 1 (star_one ℂ), hγ, hS])`. (𝔰.J₁ matches `(𝔰.middleGram 1).splitGram` under rw/simp.)
- WIN: inlined 8 single-use lemmas (bounds, Schwarz step, frame Gram lemmas) as `have`s; a local
  `have zgC {A B} (hA : …) (hB : …) : … := by …` replaces a lemma and can use the outer `hP : 8 ≤ P` for positivity.
- The value bound came for free from the bound used for the derivative: `choose h1 h3 using h` then
  `h3 (Z, Zᴴ) (mem_ball_self hr)` (`uncurry f (a, b)` ≡ `f a b` by defeq).
- `have hr : 0 < (T ^ 6)⁻¹ := by positivity; set r := (T ^ 6)⁻¹` kept `r` opaque to simp, so the original generic
  simpa steps still worked. `set s := e` then `grw [h4]`/`rw [zgS]` with `s` in the lemma and raw `e` in the goal
  worked (kabstract sees through let).
- grw rewrites ALL defeq occurrences of the instantiated pattern (pre-order, left to right). One `zgN` rewrote two
  `‖diagLast 0‖` coming from different lemmas (norm_sub_le vs norm_mul₃_le). After a grw chain whose RHS
  isn't the literal output, finish with `norm_num <;> linarith [sq_nonneg P]`, or with
  `obtain ⟨t, ht, rfl⟩ := exists_nonneg_add_of_le hP; rw [← sub_nonneg]; ring_nf; positivity`.
- nlinarith worked: `(2*T)^12 ≤ T^18` from `[pow_le_pow_left₀ (by norm_num) hT 6, pow_pos (by positivity : 0 < T) 12]`;
  `2*T^18*T^6 ≤ T^25` from `[pow_pos (by positivity : 0 < T) 24]` (hT : 4 ≤ T). Positivity uses `4 ≤ T` hyps.
- Worked: `(Set.ext fun _ ↦ mem_openCell_iff : _ = gramDiscReal ⁻¹' Set.Ioi 0) ▸ isOpen_Ioi.preimage hcont`;
  `simp [show A = B from rfl, show C = D by simp […], …]` instead of `have`s; `obtain ⟨_, _⟩ : IsUnit Z ∧ IsUnit W
  := by simp […]` (anonymous hyps still used by `fun_prop (disch := assumption)`); `(by simpa … using hp : A ∧ B).imp
  f f`; `grw [show Z = M * Y by simp […], det_mul, …]` (Eq step inside grw); dropping `let ι : Type := Fin _ ⊕ Fin _`
  and the `Matrix ι ι ℂ` let annotations in a heavy simp+grind proof; `calc _ ≤ …` first steps;
  `∃ q k, g * unipotentOf q = embedH k` (untyped binders) as obtain annotation.
- FAILED: `.subtype_mk (measurable_comap_iff.2 (h.measurable_piecewise continuousOn_const _))` without the
  `Measurable fun Z ↦ if … then … else 1` annotation (app type mismatch). Keep the annotated have (untyped `fun Z ↦` ok).
- Lib names: `norm_sub_le_of_holomorphic_bdd (fun p hp ↦ (h1 p hp).differentiableWithinAt) h3 hmem`,
  `norm_fderiv_le_of_lip' ℝ (C := c) (by positivity) hlip`, `norm_inclMatrix_le_one`, `l2_opNorm_mul`,
  `l2_opNorm_conjTranspose`, `norm_apply_le_l2_opNorm (A := M) i j`, `exists_embedH_eq_of_fix_frameCols h`,
  `HasLeftInv.of_isUnit_gram (J := 𝔰.J₁)`, `det_gram_framePair 1 (star_one ℂ)`, `mul_inclMatrix`, `fromCols_ext_iff`,
  `actOnCols`, `mul_mul_eq_of_mul_eq hC`, `inv_fromBlocks_zero₂₁_of_isUnit_iff`.
- Env: `ls` printed nothing; `&&` compound Bash denied. Read/Edit only, plus `./rcx check`.

## From New/Spanning/Bessel/MeanValue.lean (subtree 165561 rej → 164685; checks: REJ, REJ, OK 165300, OK 164937, OK 164772, OK 164685)
- Prefix `zm*`. Fixed: `lintegral_fixerHaar`, `lintegral_fixerHaar_eq_inv`, `splitLast`, `joinCol_castSucc/last`,
  `dualFrameOfGram`, `continuous_dualFrameOfGram`, `sphereMass`, `measurable_sphereMass`, `gramSectionMeasure`,
  anon `SFinite` instance (kept verbatim), `lintegral_gramSection_le`. `leGramFibre_gramSectionMeasure` was NOT
  fixed (now `zmF`). Kept `seal Finset.sum in` before zmF (untested whether it's droppable; timeouts are a real risk here).
- !! HEARTBEATS ARE PER DECLARATION (limit 4000000 here). Inlining a heavy lemma (polar-coords calc with
  several `fun_prop`s) into another heavy proof gave "(deterministic) timeout at whnf" plus "(kernel) unknown
  constant" downstream. Keep heavy measure-theory calcs as separate lemmas; inline only light ones.
- !! Untyped binders whose implicit `𝔰` is fixed only later by an `HMul` (e.g. `∫⁻ q, L ((unipotentOf q).1.1 * C t)`
  in a TERM-mode calc step) leave the HMul instance to be filled by unification with the proof term, so it can
  differ syntactically from the TC-synthesized one in a `have` → later `rw [lintegral_congr (hL t)]` "did not find
  pattern". Fix: type such binders (`q : 𝔰.UnipotentParams`). Same failure: `have hc Z : … gramDiscReal Z …`
  ("failed to infer binder type") when nothing else pins `𝔰`: type it.
- Untyped binders that WORKED: `(b)` for a matrix column index, `(T)`/`(Z)` when `dualFrameOfGram T`/`sectionCoeff Z Zᴴ`
  pins the type, `{k r}` when `sphereMass k r` pins (even with `(hr : 0 < r)` before), `{K : _ → ℝ≥0∞}` (domain
  fixed by `K (A * B + C * p)` with known A,B,C,p), `∫⁻ s, … ∂fixerHaar 𝔰` (measure fixes s), `∫⁻ t, … hermOfReal t 𝔰.top …`,
  `∫⁻ v, K (… + M *ᵥ v)` (mulVec is a function, pins v), `let F a x := K (… (a + q.1 *ᵥ x) …)`, `let L Y := ∫⁻ v, K (joinCol e (Y, …))`,
  `let D t (p : A × B) := …`, `have hA h a x : …`. NEEDED types: binders used only via `.1`/`.2` (projections), and
  `p` in `M * p` when M is non-square (stuck HMul → default instance fails).
- `type_of%` WORKED as binder type: `let t₀ := gramCoords J Y` then `let G (t : type_of% t₀) …`; move an
  `obtain ⟨φ, hv, ha⟩ := …` to the top and use `(p : type_of% (φ 0))`, `(t : type_of% (φ 0).1)`, `∫⁻ p : type_of% (φ 0), …`.
- Inlined a single-use lemma into a `refine setLIntegral_congr_fun … fun Z hZ ↦ ?_` goal: first `simp (disch := fun_prop)
  only [lets…, lintegral_const_mul]` to bring the goal to the old lemma's RHS form, then `symm`, then the lemma's calc
  verbatim (`hZ` → `hZ.1`). Worked on the first try.
- Merged 2 calc steps by rewriting the RHS first: `rw [lintegral_mconv hf, ← lintegral_const_mul _ (by fun_prop)]`
  (kabstract is PRE-ORDER, LHS before RHS, skips subterms with loose bvars, so know which side matches first!).
- `ext (a | (i | i) | a) b <;> [rw [A]; rw [B]; rw [C]; rw [D]] <;> induction b using lastCases <;> simp [union]`
  replaced 4 bullets; 4 case-split `simp`s merged into one `<;> simp [union of lemmas]` too. Both worked.
- `simp [conj_eq_iff_re.1 (hC _ _)]` (term with mvars as a simp lemma) replaced a `have hR`. `(X).comp_of_eq (f := fun t ↦ …)
  (by fun_prop) h` inline inside `ENNReal.Tendsto.const_mul (…) (.inr (by finiteness))` replaced a typed `have`.
- `continuous_ofReal` is AMBIGUOUS with `open ENNReal Complex` unless the expected type disambiguates; write
  `ENNReal.continuous_ofReal` in term chains. `measurable_subtype_coe` → `(by fun_prop)` fine. `congr 1` to strip a
  common right factor `_ * Z` before `ext` worked (replaced a `suffices`).
- Lib names: `Floors.lintegral_mconv_symm`, `measurePreserving_conj_bessel mem_besselU0_iff_apply besselS_le_normalizer_besselU0`,
  `mem_besselS_of_mem_besselFixer (mem_besselFixer_of_mem_besselH (toBesselH_mem h))`, `lintegral_eq_unipotent_coords`,
  `exists_measurePreserving_hermCorner (splitLast ϱ)`, `measurePreserving_joinCol`, `Floors.measurePreserving_sumElim`,
  `Floors.lintegral_eq_polar k₀`, `lintegral_eq_det_mul_comp_mul_mul (P := 1)`, `lintegral_eq_det_mul_comp_congruence hZ (G := …)`,
  `gramCoords_U_mul`, `gramCoords_eq_iff`, `gram_mul`, `hermOfReal_gramCoords`, `measurePreserving_mul_mul_add_mul
  conjTranspose_frameCols_mul_self conjTranspose_freeCols_mul_self frameCols_gram_freeCols card_frame_add_card_free`
  (no type ascription needed when `.lintegral_comp hK` fixes 𝔰), `LeFibreMeasure.of_coordinates (ψ := ..) (w := ..)`,
  `mconv_fixerHaar_le`, `volU_pos`, `openCellConst`.

## From New/Spanning/Bessel/OpenCellPairing.lean (subtree 161891 test-run → 161348; checks: REJ(test ex), REJ(test ex), REJ, OK, OK)
- Fixed: defs `piKernel`, `pairKernel` (declared AFTER `variable [DecidableEq ι]` → keep that order, the def picks up
  the instance arg), `adjointIsometry`; thms `one_le_b`, `enorm_integral_pairKernel_cut_le`.
- BIG WIN, no heartbeat trouble (default limit): ALL 5 helpers (incl. a 900-char-statement `exists_isCompact…` with a
  heavy simp/fun_prop calc, and a 1000-char `hasCompactSupport…`) merged into the fixed theorem; it compiled on the 1st try.
  Pattern: instead of calling lemma(γ := γ⁻¹, φ := conj ∘ φ), `choose A ν m t h using fun v ↦ (X v).exists_isOpenCellBound
  (γ := γ⁻¹ v) (hD v ▸ h_disc v) …` directly with the specialized data.
- Worked: `have := fun v ↦ (h v).isProbabilityMeasure` (untyped ∀-class `have`s act as local instances, fun_prop uses
  the `∀ v, Measurable (t v)` one); `let F σ z := conj (φ z) • piKernel X σ γ⁻¹ z` (untyped let binders);
  `let s := fun v ↦ t v (x v)`; `let B := Set.univ.pi A` + `simp [B, ← restrict_pi_pi, …]`; `have hA := isCompact_univ_pi …`;
  `have hK σ y : …`/`have hD v : …`/`have h0 z (hz : z ∉ B) : …` untyped; `hD v ▸ h_disc v` (rewrites expected type);
  `refine hz fun v _ ↦ not_not.1 hx v (z v) (fun a ↦ ?_) ?_` (fun binders see through Set.pi/frameBox membership,
  `not_not.1 hx` on `hx : x ∉ {x | P x}ᶜ` from `exists_notMem_null_le_lintegral` applied as a function);
  `.comp_left (.intro (hA.image (continuous_const_mul s)) fun z hz ↦ ?_) (map_zero T)` for HasCompactSupport;
  `hz ⟨_, e, mul_inv_cancel_left s z⟩`; `rw [← _root_.sub_sub_cancel a b, ← integral_sub ha hb]` then
  `refine enorm_sub_le.trans (add_le_add ?_ ?_)`; calc step `_ ≤ _ := by rw [← ofReal_pow (Real.sqrt_nonneg _),
  Real.sq_sqrt …]; exact …` (saves stating the RHS); `(lintegral_mono …).trans_eq (by simp …)` inside a term chain
  (the by-goal's mvars are fixed by the terms first); `one_le_b`: `have := X.eight_mul_rank_le; simp at this; linarith`;
  `(by fun_prop [piKernel] : Continuous fun z ↦ piKernel X σ γ⁻¹ (s * z))` (composition with `s * ·` ok);
  `Measurable fun z ↦ conj (φ z)` by `fun_prop`.
- FAILED: `h.star` for `Measurable φ → Measurable (conj ∘ φ)` (no `Measurable.star` dot resolution: "Function.star");
  `fun_prop` for `AEStronglyMeasurable (fun z ↦ conj (φ (s * z))) μ` (use `(by fun_prop : Measurable …).aestronglyMeasurable`);
  `(by norm_num <;> omega : (1:ℝ) ≤ 𝔰.r)`.
- PITFALL avoided: `by simp [e]` with `e : W (γ⁻¹ v * (s * z) v) = 0` fails since simp first normalizes `γ⁻¹ v`→`(γ v)⁻¹`
  and `(s*z) v`→`s v * z v` in the goal; use `by rw [e]; simp`. A simp lemma `lem (hs v)` with `s` a `let` must be
  stated with `s v` (simp doesn't zeta-delta), so keep `have hs v : s v ∈ besselFixer` typed.
- Lib names: `exists_notMem_null_le_lintegral hf.aemeasurable (ae_pi_le_pi (Filter.eventually_pi fun v ↦ …))`,
  `IsL2Contraction.pi (by fun_prop) (fun v _ _ ↦ ContinuousOn.integrableOn_compact hK (by fun_prop)) (fun v ↦ hL v) φ 1 hm hl`,
  `Filling.frameGram_inv`, `euclidean_enorm_sq_eq_sum`, `eval_integral_piLp h.eval_piLp`, `Equiv.arrowProdEquivProdArrow`,
  `LinearIsometry.integral_comp_comm/enorm_map`, `RCLike.enorm_conj`, `X.isCutPair.inCut_of_ne_zero y hW`,
  `frameVector_mul_of_mem_besselFixer`, `setIntegral_eq_integral_of_forall_compl_eq_zero`, `integral_mul_left_eq_self f g`.

## From New/Spanning/Bessel/Orthonormality.lean (subtree 158326 → 158086; checks: REJ, OK, OK, OK, REJ, OK)
- Fixed: only `BesselSystem.orthonormal`, `IsCutPair.lintegral_sq_inner_cut_le`. All 4 helpers merged into ONE generic
  `New.zo0` (Bessel fn W, `Integrable W μ`, irreducible ⇒ `∫ W i * conj (W j) = if i = j then ↑((∫‖W‖²)/card I) else 0`);
  integrable_cut / exists_integral_cut inlined into the cut theorem. Prefix `zo*`.
- WIN: `local notation "μ" => New.besselQuotMeasure` (use the FULL name in the RHS; at top level `New.` isn't open).
  Caveat: μ becomes a token, so a named arg `(μ := …)` can't be written. `(hB .cut).memLp_top` has a FREE implicit
  measure: `have hL := …` fails ("failed to infer have type"), so write `have hL : MemLp (W .cut) ⊤ μ := …`.
  It's fine as an argument when another argument fixes μ (`lintegral_enorm_sq hI (hB .full).memLp_top`).
- Destructure structures with rcases padding: `obtain ⟨hB, hI, hf⟩ := B.isCutPair` (missing fields → `_`),
  `obtain ⟨hB, -, -, hc, -, -, -, A, a, hA⟩ := hW` (extra patterns split the LAST field's ∃s).
- `simp [lintegral_enorm_sq hI hL] at hc` turns `∫⁻‖W‖ₑ^2 ≤ card` into `∫‖W‖^2 ≤ ↑card` (no need to state it); then
  `simp [zo0 …, hf]` uses it. `obtain ⟨c, hc⟩ := hr M fun s ↦ by …` works directly on `M ∈ Set.range f`.
- `set c := e` AFTER `have h := zo0 …` and `have h1 := div_le_one_of_le₀ hc (Nat.cast_nonneg _)` swaps e→c in h, h1,
  so `simp [h, …, mul_comm (c : ℂ)]` keeps c opaque. (grw can't use a raw-`e` lemma on a goal holding the let-var `c`.)
- Worked: untyped `{rep}` (pinned by `IsBesselFunction rep W`), `(i j)`/`hP (k l)`/`hv (y)` (EuclideanSpace coercion
  `W y k` pins k : I), `let M := of fun k l ↦ …` (no type), `show M i j = _; simp [← h, ← hc, diagonal_apply]`
  (M let-var; `← hc : M → scalar I c`), `.symm.trans (by simp …)` for `M.trace = …` (unifier unfolds trace/of),
  `calc _ = …` with `simp [R, …]` (R a let-var), a calc step `_ = M p q := .trans (integral_congr_ae (ae_of_all _
  fun y ↦ by simp …)) (identDistrib_orbitMeasure_comp mp1 (measurePreserving_mul_left _ (embedH s)) … ).integral_eq`
  (the `(F := …)` was inferable from `M p q` by unification; keep the group element explicit), `refine ⟨by fun_prop, …⟩`
  for AEStronglyMeasurable of a `C(_, _)` coe, `le_mul_of_one_le_left' (by simp [one_le_pow₀, one_le_scaledBesselLength])`,
  two sequential tactics instead of a calc with a stated middle (`simp only […]; simp […]`), `simp (disch := fun_prop)
  [R, mul_apply, Finset.sum_mul, M, integral_finsetSum, integral_mul_const, integral_const_mul]` (one full simp),
  `simp only [RCLike.inner_apply, map_mul, conj_conj, mul_comm, mul_assoc, mul_left_comm]` (AC-closes summands under ∑∑),
  `exacts [t1, t2]` after `obtain rfl | ha := eq_or_ne a 0`, dropping `open Subgroup`.
- FAILED: folding `hv` (‖⟪v,W⟫‖² expansion) into the integral `simp only` via `mul_mul_mul_comm (conj (v _)) (W .cut _ _)`
  → unsolved goals. My guess (unconfirmed) is that `RCLike.inner_apply` gives `y * conj x`, not `conj x * y`.
  Keep `hv` as a separate pointwise have proved by rw + AC simp.

## From New/Spanning/Bessel/SobolevBound.lean (subtree → 150051; checks: REJ 10err, REJ 7, REJ 1, REJ 1, OK 150285, OK 150051)
- Fixed: `lintegral_mul_le_of_frameMatrix_le`, abbrevs `FrameCoord`/`EntryIndex`/`ConvolutionDerivIndex`, defs
  `fixerMeasure`/`fixerBall`/`HasDerivWords`/`convolutionWeight`, anon SFinite instance, `mem_fixerBall`,
  `lintegral_gramSection_integral_le`. Prefix `zs*`: zs0 = generic unfolding bound over Q (old
  lintegral_lintegral_gramSection_le), zs1 = Sobolev bound for HasDerivWords V Λ (550 n²), zs2 = log-derivative of
  `gramSection (p s) * k` (‖A‖ ≤ P^85), zs3 = `Measurable (convolutionWeight R φ i) ∧ ∀ y, ‖… y‖ ≤ ‖φ y‖`.
  Inlined: volume lemma, real coordinates (2 lemmas), sobolev const, frame-matrix bound, hasDerivWords_integral,
  convolutionWeight_nil/cons. Kept zs1 separate (merging into the main thm ≈ −600 more chars, not attempted).
- !! NEVER name a binder `I` (e.g. `{I L : Type}`) in a proof that uses `Complex.I` → "failed to synthesize HAdd".
- !! `𝔰.middleGram 1` FAILS (argument type not fixed to ℂ): always write `(𝔰.middleGram (1 : ℂ))`.
- !! `fun_prop` uses hypotheses SYNTACTICALLY: a conjunction `hψ i : Measurable (ψ i) ∧ …` is invisible; add
  `have ψm (i) : Measurable (ψ i) := (hψ i).1`. Also `simp (disch := fun_prop) [integral_finsetSum, …]` needed an
  explicit `have hTi (i) (g) : Integrable (T i g)` in context (inlining it into one call site broke the discharge).
  fun_prop DOES zeta-unfold `let` fvars (error message showed the let body).
- !! grw/rw (kabstract) can't rewrite a subterm that mentions an outer bound var (inner `∫⁻ ω in B, F x ω` under
  `∫⁻ x`). Use term mode: `(lintegral_mono fun x ↦ setLIntegral_le_lintegral _ _).trans ?_`, and
  `(lintegral_mono_set hS.subset_preimage).trans ?_` (defeq set matching) instead of `grw [← subset]`.
- `refine (lemma …).symm.trans_le ?_` with the lemma as a dot receiver → "typeclass instance problem is stuck" when the
  expected type is what pins implicits (lintegral_orbitMeasure_lintegral). Keep it as a calc step with a stated RHS.
- A `(by fun_prop)` argument whose goal mvar is only fixed by NON-pattern unification later (zs0's `w` from
  `w (gramSection Z * …) =?= ‖V w (…)‖ₑ ^ 2`) fails with `Measurable ?m`. Pass `(w := fun g ↦ ‖V w g‖ₑ ^ 2)`.
- Sets coming from `measurableSet_le (by fun_prop) measurable_const` stay in `{a | …}` form in later goals (not
  `fixerBall _`), so syntactic patterns on them fail; ascribe `(… : MeasurableSet (𝔰.fixerBall _))` if needed.
- Worked: `rw [← add_zero Z, ← map_zero e]` to turn the goal into `f [] 0 ω` form (instead of a calc step);
  `obtain ⟨V, rfl, hV⟩ := hF_schur` (HasSchurBound = ∃ V, F = V [] ∧ ∀ w, Bessel ∧ deriv ∧ Schur; use `(hV _).1`,
  `(hV _).2.1`, `(hV _).2.2`; `(hV w).1.bounded`/`.integrable_smul`/`.enorm_integral_besselS_mul` via parent);
  `MapsTo (fun x ↦ Z + e x) (Icc 0 fun _ ↦ c) (ball Z r) := fun x hx ↦ …` then `hS ht₀`, `hS.subset_preimage`;
  inlining a hypothesis proof as a lambda arg of a structure-like lemma (`ae_restrict_of_forall_mem _ fun ω hω w j x
  t₀ ht₀ ↦ by …`, `fun w hw ↦ by …`) — goal comes from the lemma, saving whole `have` statements;
  `choose! X hX using fun t (ht : …) ↦ zs2 …`; `have hp t := (…).const_add Z` (untyped binder);
  `((G₁-elt) : Matrix …)` ≡ `x.1.1` in statements/haves (`‖k.1.1‖`, `(γ s * y).1.1`, `let Y := y⁻¹.1.1 * X t * y.1.1`);
  `simp only [convolutionWeight, …]` unfolds the cons equation lemma (and `ψ` let); `let T (i : List _) (g y : 𝔰.G₁)`;
  `have hψ (i) := zs3 (by positivity) hφ hφ_supp i`; `have hP0 : (P : ℂ) ≠ 0 := by norm_cast; positivity` for `field`.
- Lib names: `sobolev_trace_cube f (by fun_prop) (by positivity) (inv_le_one_of_one_le₀ …) (ae_restrict_of_forall_mem …)
  fun w hw ↦ …`, `HasGaussianIntegral.measurePreserving e.toLinearEquiv`, `basisOneI.smulTower (A := 𝔰.FrameMatrix)
  (stdBasis ℂ _ _)`, `l2_opNorm_le_of_apply`, `dist_le_of_mem_pi_Icc`, `hasDerivAt_update`, `norm_embedH_mul`,
  `isUnimodularHaar_besselHaar₀.out`, `realFrameGram_eq_frameMatrix_mul y hs`, `realFrameGram_mul_of_mem_besselFixer`,
  `mul_embedH_mem_besselFixer`, `lintegral_orbitMeasure_lintegral`, `liftUnitriangular_mem_besselU`, `mem_besselU0_iff`,
  `hasDerivAt_integral_of_dominated_loc_of_deriv_le (s := N)`, `h_cell.norm_sectionMatrix_le`, `coe_gramSection hΩ`.

## From New/Spanning/Bessel/OpenCellBound.lean (subtree 142613 → 141923; checks: OK, OK, REJ(timeout), OK)
- Fixed: `New.BesselSystem.exists_isOpenCellBound`, abbrev `New.Shape.FixerFactors`, `New.RealPlace.euclidean_enorm_sq_eq_sum`
  (stays inside `namespace New.RealPlace`), structures `IsOpenCellBound` and `IsKernelBound` (IsKernelBound is now unused here
  but fixed, so keep it). Prefix `zq*`: zq0 (`‖A‖ ≤ M^4 ∧ ‖A.det‖ ≤ (M^4)^l` for entries ≤ M², l ≤ M), zq1 (ν² ≤ 1),
  zq2 (= isBoundedInCell_of_inv_le_gramDiscReal), zq4 (‖v⁻¹z‖ ≤ R^5, 3 lemmas merged), zq6 (generic L²-contraction
  from column bounds, sum_enorm merged in), zq7 (power bookkeeping), zq8 (toReal cancellation).
- 19 helpers became 7. The first big rewrite compiled with no errors: kernel bound + isL2Contraction_gramSection +
  lintegral_indicator + gramDiscReal_div_two + le_pow_div + exists_mul_eq were all inlined into the fixed main theorem.
- !! HEARTBEAT LIMIT here is 4,000,000 per declaration (as shown in the error). Inlining ALSO zq6 (simp-heavy: AC simpa,
  sums) into the already-merged main → "(deterministic) timeout" at the first simp, then whnf timeout on the whole decl.
  Rule: once a fixed theorem has absorbed ~10 helpers, keep the simp-heavy generic ones separate.
- `generalize (v * embedH h)⁻¹ * z = z at hb hl ⊢` let a merged lemma reuse the proof written for a plain `z`.
- A lemma with eq-hyps `(h₀ : M₀ = M ^ (9*n)) (hP : P = …)` can be called as `zq7 h1 rfl rfl` (no `with hM₀` needed).
- `unfold pairingBoundSq` and then `grw [mul_assoc X.deg, ← hc, ← zq7 h1 rfl rfl]` worked: kabstract matched `M`/`Z`
  (`set` vars) against the unfolded raw expressions. `let μ := ENNReal.ofReal c • volume.prod …` is defeq to `fixerMeasure`.
- Inline a typed helper `have` as `grw [show ‖Z.det‖⁻¹ ≤ M by grw [← hi, zq1, Real.sqrt_one, mul_one], …]`.
- `rw [le_div_iff₀ (by norm_num)]` (the `by` runs after matching) avoids a possibly ambiguous `two_pos` under `open ENNReal`;
  then `grw [h2, ← pow_succ]` with `h2 : 2 ≤ M` rewrites the LHS of `≤` (grw also works on the LHS, in the sound direction).
- Shift map as `let t (x : 𝔰.FixerFactors) := … x.1⁻¹ … (x.2⁻¹ : besselU0)` (projections, not `fun (h, v) ↦`): `simp [t, he,
  mul_assoc]`, `by fun_prop` and `mul_mem …` all worked. `simp only [hsh]` rewrote `γ * t x` under the kernel's binders.
- `set ψ := A.indicator φ` then `simp only [← integral_indicator hm, Set.indicator_mul_left]` and `rw [sum_congr rfl fun i _ ↦
  hr i]` with hr stated using ψ worked (kabstract unfolds the set var); simp needed `ψ` added where Set.indicator must unfold.
- A lambda arg whose expected type contains an implicit only fixed by a later arg needs it named: `(R := P ^ 20 * P ^ 20)`.
- Dropping `open … Subgroup IdemSemiring` and part-1 `Complex Metric` was fine.
- Lib names: `exists_tube (𝔰 := 𝔰) (T := _) _` (`.norm_le`, `.mul_mem v hv w hw`, `.lintegral_indicator_le`, `.measure_ne_zero/top`,
  `.isCompact`, `.measurableSet`), `exists_eq_mul_gramSection_mul (Z := realFrameGram γ) h rfl`, `norm_add_one_le_of_mem_frameBox`,
  `exists_norm_le_of_besselLength_le`, `norm_realFrameGram_le_mul γ y a c`, `X.hasSchurBound P hBP`, `X.isCutPair.lintegral_sq_full_eq`,
  `Filling.frameDisc_frameGram_inv_mul_mul_of_mem_besselU hw (one_mem _)`, `IsBoundedInCell.{norm_inv_le, of_mem_ball, gramDiscReal_div_two_le}`.
