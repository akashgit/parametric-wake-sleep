# Library

## Process (Lean v4.35 + Mathlib, `rcx check`, 4 checks)
- Bash: only `wc -c f`, `rcx check`; cat/cp/ls/grep DENIED (no backups!). Use Read/Write/Edit;
  orig.lean = original. context.lean = statements of imported New files (may be truncated).
- Errors print one line each. A failing `have/obtain .. := by` is sorried, rest checked. A failing
  tactic in the MAIN block aborts the rest (unchecked code after it!). PARSE error kills the decl.
- Plan: check1 = full rewrite (drop docs/comments/sections/`end`s; delete/inline single-use
  non-fixed lemmas; short names fp1..); check2 = fixes; check3/4 = notation rounds (pure text,
  revertable). Write big files in chunks (Write + Edit replacing a `--CHUNK2` marker; ~120 lines
  per chunk or output limit hits). Typical ~48% of orig (TopCorrelation 52293->25551, TopFloor
  50682->24691, 5 errors at check1).
- Fixed decls: docstrings droppable; keep header binders + statement text EXACTLY; `def` bodies
  VERBATIM. `open scoped Classical in` + fixed def -> KEEP docstring. Keep `variable` lines as is.
  Two sections with different variable lines can be merged: keep line 1, add `variable {N : A}`
  before the 2nd def (same included-variable order -> fixed types unchanged). OK.
- Section `[P : IntegralPlace A]` is auto-included in any helper mentioning A; helper then unusable
  in a fixed lemma without P -> `omit P in lemma ..` (works).

## replace_all + notation workflow (verified 7 files)
- `set_option hygiene false` then `local notation "𝕊" => scaledOrbitalIntegral Z` etc. Free names
  resolve at use site (even binders). Use `(𝕂).foo`, NEVER `𝕂.foo`. Simp-list idents stay names.
  Dies at `end Namespace`. Avoid ℍ ℙ 𝔼 ℚ. Double-struck chars are letter-like: `𝕊p` = ONE ident.
- Arrow-type notation works: `"𝕓" => 𝔰.BesselIndex → A` (`(x : 𝕓)`, `∃ u : 𝕓,`, `(𝕓) → ℂ`).
- Recipe: (1) NEVER put a trailing space in old_string (I broke this twice): replace
  "scaledOrbitalIntegral Z" not "...Z ". (2) Protect superstrings first via TMP placeholder
  (`integrable_inner_scaledOrbitalIntegral Z`, `measurePreserving_orbitPoint 𝔰.top`: use
  " orbitPoint 𝔰.top" and "(orbitPoint 𝔰.top"). (3) Insert the notation block AFTER the
  replace_alls. (4) Restore every fixed stmt/def body by Edit. Gains ~5% per round.
- 0-ary notation is maxPrec: `𝕏 x i`, `(𝕃 i).G`, `𝕪⁻¹`, `∂𝕄 (b)`, `MeasurePreserving (𝕠)` OK.

## Tactic lessons (verified)
- `have (a) : ..` FAILS (unknown ident a): write `have hr (a : T) : ..`.
- `filter_upwards [..] with _ ⟨t, rfl⟩` FAILS; use `⟨t, ht⟩` then `subst ht`.
- refine with `?_` lambdas leaves implicits of OTHER args undetermined (e.g. `hC.inter_right
  (isClosed_of_entries_eq_one mem_floorGroup)`): give it a typed have first.
- Empty Fintype sum: `simp` failed; `rw [univ_eq_empty, sum_empty, mul_zero]; exact zero_le`.
- `rw [lem (by tac)]`: by-blocks run AFTER unification. In `refine/exact lem a (by tac) b` OK; NOT
  in `simpa using lem a (by tac)` -> keep that arg as a typed have.
- kabstract ignores `let` values: `rw [← foo]` on a let-measure fails -> `simp only [M, ← foo]`.
  Matching of a let fvar against its body works in `exact`/calc defeq, not in rw patterns.
- Replacing `obtain ⟨σ, ..⟩ := exists_section ..` by `let σ x := ..` + `simpa [σ] using` worked.
- `simp [h0]` on `(w*l⁻¹)⁻¹` instance: simp rewrites inside first -> `simp only [h0]` then `simp`.
- OK: `obtain ⟨a, b, -⟩ : T1 ∧ T2 ∧ _ := lem`; rcases on set-builder membership; `hl.2` on
  `l ∈ C ∩ ↑S`; `k.1.1` for `(k : GL n A).val`; term `calc _ = X := by tac`; `show T by tac`
  as a function (`(show Tendsto σ .. by ..) hev`); `rw [show a = b by tac1; tac2, lem2]`.
- After `ext c` on EuclideanSpace: `show P.extendedBesselChar _ (k * x * _) = ..` unfolds coords.
- Structure instance `{ f := .., g := fun u hu y ↦ by .. }` as a have term replaces a `where` lemma.
- Several `have :` -> `this` is the LATEST; name the one you reference.
- rw/grw: PRE-ORDER, LHS before RHS. grw does NOT rewrite under ∫⁻ binders: `grw [lintegral_mono
  fun x ↦ @h x]`. positivity/gcongr use hyps in ctx. `ring` handles symbolic ℕ exponents; `lia`
  knows ℕ. grind fails in big ctx: `clear` first. `simp` rewrites explicit `(h.gauge α ..).loss`:
  `set Γ := ..`, pass `(Γ := Γ)`. In nested `by`, continuation lines indent past tactic column.
- `∑∑ R a b * (c * X a b)` -> `simp only [ht, mul_left_comm (R _ _), ← mul_sum]` gives `c * ∑∑ ..`.

## Mathlib facts
- DO NOT EXIST: `mul_le_mul_left'`, `ENNReal.ne_top_of_mul_ne_top_right`. `le_add_self : a ≤ b + a`.
  Keep `ENNReal.` prefix; `_root_.one_lt_two` with `open ENNReal`.
- `pow_le_pow_right₀`, `ENNReal.inv_mul_cancel`, `ENNReal.mul_le_mul_iff_right`, `lintegral_iUnion_le`,
  `lintegral_indicator hs`, `setLIntegral_mono' hs h`, `lintegral_Lp_add_le`, `sq_lintegral_le`,
  `ENNReal.tsum_geometric`, `integral_re h` (use via exact/congrArg, not rw),
  `MeasurePreserving.integral_comp h (measurableEmbedding_mulRight _) g`, `integral_mul_left_eq_self`.

## Lib/API facts (New.Floors)
- Gauge: Γ.loss, one_le_loss, two_le_loss, loss_ne_top. IsNear j g := ∃ ξ ∈ R^(j), ξ*g ∈ F.boxSet.
- Γ.hasMatrixSize_of_ne_zero (isCut_besselVector Z) hHead hλ (W y ≠ 0) (W ((𝕨 r*λ)⁻¹*y) ≠ 0).
- TopCorrelation: scaledOrbitalIntegral Z p l, exists_gauge_isHead, floorForm_top_eq_integral,
  integrable_inner_scaledOrbitalIntegral Z p q hl, eventually_scaledOrbitalIntegral_mul_eq_self,
  exists_isCompact_scaledOrbitalIntegral_support, exists_step_function_extension,
  sum_sum_mul_integral_nonneg, lintegral_ofReal_re_sum_sum_mul, besselVector_mul_left Z hk.
- TopFloor (fixed): fiberPairing Z p q e, headSumNormSq Z R ω l, lastEntryDensity π Z p q,
  exists_step_function_eqOn_fiberPairing, integral/continuous_lastEntryDensity,
  sum_lastEntryDensity_nonneg, sum_headSumNormSq_le_fiberPairing, orbitPoint_mem_lastVectorQuadric.
  Helpers: fp2 Z p q hl : fiberPairing at orbitPoint 𝔰.top l = ∫ k, ⟪SOI p (k*l), SOI q (k*l)⟫
  ∂F.measureH; IsLargeLatticeData.fp4 Z hR ω e : 0 ≤ ∑∑ R a b * fiberPairing ..;
  .fp8 Z p q hN t : Integrable fiberPairing∘vectorOfLastEntry on normFiberMeasure.
- RealShells/RealBandLimits/FiniteDepth/FiniteShells: IsCutBessel, formConst, norm_floorForm_le,
  normalizedCellIntegral, exists_hasLocalBounds_of_isCutBessel, enorm_floorForm_le, modulus_le_half.
- Size: mul_mem_ofSize (i+j), HasMatrixSize.sub (i+1), mulVec/mul: i+j+1, inv: i+4.
- Short names taken in New.Floors: z1,e0-e2,nF,aN,fC,gM,vE,mA,q1,q2,phe,oL0,gP,gZ,cg1-8,rg2-8,oK,
  mP,sI,vP,vB,iV,vL,nT,rd1-5,y1-8,bq1-3,bA,tc3,iP4,fp1-3,fp5,fp6,hs0; Gauge.{eU,oP,mI,dq1,fH,hM1,
  fC,sO,dS,wS0,cM0,gS,gW,gC..gL}, IntegralPlace.{l0,l3,l4,l6,l7,l8}, IsLargeLatticeData.{Lz,..,lS,
  tc1,tc2,fp4,fp7,fp8}, RealPlaceSizes.rd6, IsCutBessel.{mG,vX,cb1,cb2,cb5..cb9}.
