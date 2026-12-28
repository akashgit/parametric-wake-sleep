# Library

## Workflow / checker rules
- Bash: only `rcx check` runs (ls/cat/grep denied); use Read/Write/Edit (orig.lean = backup).
  Prints `OK | subtree size N` or REJECTED + error lines (line:col). Errors stay local per decl /
  nested `have := by`; a failed `refine` hides errors in its bullets (they are never checked).
- Plan (worked 5 files): check1 full rewrite reusing original tactics, check2 fix errors -> OK,
  check3 rename locals to 2-char names + drop inferable binder types, check4 low-risk trims.
  Big files: Write part 1 ending `-- PART2`, then Edit the marker. Undo = redo exact edits.
- Edit STRIPS TRAILING SPACES. replace_all: token must not be a substring of a lemma name:
  `y_mem`<`eventually_mem`, `mul_right`<`smul_right`, `h_ne`<`h_near` (rename longer first),
  `s_eq`<`isClosed_of_entries_eq_one`, `s_int`<`continuous_integral`. Avoid `x_eq/x_int/x_mem`
  style tokens; Read the WHOLE file after renaming.
- HELPER NAMES GLOBALLY UNIQUE. Taken: `z*`,`y*`,`o*`,`oF*`,`wQa`,`vRa`..`vRl`,`uSa`..`uSm`,
  `tP*`,`sQb`..`sQg`,`rN*`,`qMa`..`qMe`,`pKa`..`pKh`. Next fresh: `nJ*`. Local `have`s free.
- Score = non-whitespace. Delete all docs/comments (also in fixed def bodies).
- Fixed stmts: keep name, binders, binder NAMES, `:=`, attrs, text. fixed `def:` body VERBATIM;
  keep `noncomputable section`; trailing `end`s can go. `open scoped Classical in` before a fixed
  def: keep `/-- -/` between. NO new defs/abbrevs (REJECTED). Unused non-fixed lemmas -> inline.
- Section `variable`s: instance vars (`[P : IntegralPlace A]`) are auto-included once A is; if a
  fixed caller redeclares `{A}` without P, the helper needs its own binders.
- Two sections with different variable blocks MERGED OK: append extra vars (`{N : A}`) to block 1,
  place the fixed def before the later `variable {π} [inst]` line (included-var order unchanged).

## Safe wins (biggest first)
- Single-use lemmas -> inline as nested `have X : stmt := by ..` or directly in the `refine` bullet.
  ∀-binder `have` if used at 2 instances. n-fold Fubini -> `rw [integral_prod_symm _ h, ..]`.
- `where`-structure lemma -> `have hS : P := { f1 := .., f2 x y := by .. }`. Merge lemmas into `A ∧ B`.
- Untyped: `have cs (x y) (hx : x ∈ Q)`, `let β θ := l θ₀ * (l θ)⁻¹`, `let I g := ..`, `let c a := ..`,
  `have hkl := mul_mem (floorGroup_anti 𝔰.ϱ.le_succ hk) hl`, `obtain ⟨..⟩ := lem ..` (also for
  `let`-statement lemmas: `obtain ⟨fi, hf⟩ := lem; rw [eq] at fi hf`). NOT if binder is projected
  (`x.val`, `z.1`) / `l⁻¹.val` / only in `nhds r`.
- Bare `calc` + `_ = x := by ..` (LHS unified with goal before by-blocks run): drops first term.
- `show _ * _ = lastEntryDensity π Z z.1 z.2` instead of a long `change`.
- `suffices H : _ =ᵐ[volume] f from ⟨si.congr H, by rw [← integral_congr_ae H, se, ..]⟩`.
- `obtain ⟨hl₀, rfl⟩ := hl θ₀` instead of a typed `∃ l₀ ∈ .., .. := ⟨l θ₀, hl θ₀⟩`.
- Named args instead of ascribed haves: `have hE := isClosedEmbedding_vectorOfLastEntry (𝔰 := 𝔰) (π := π) (t := t)`.
- calc via invariance: `have := hP.integral_comp (measurableEmbedding_mulRight _) g;
  simp only [mul_assoc, inv_mul_cancel, mul_one] at this; exact (dite_eq_left h).trans this`.
- `rw [show A = B by ..]` for used-once typed have. Defeq `exact ⟨..⟩` when `IsHead ↔ P` is Iff.rfl.
- `simp only [def, _root_.mul_inv_rev, mul_assoc, _root_.inv_mul_cancel_left, ..]` for group calcs.
- BIGGEST math wins: rethink aux quantities so side conditions become `rw`-trivial.

## Proof patterns that worked
- by-blocks in rw/app args run AFTER unification; `(by ..)` whose type still has mvars FAILS ->
  ascribe or name implicits. In `refine lem a ..`, an arg that must DETERMINE an implicit set
  needs ascription `(hC.inter_right (isClosed_of_entries_eq_one mem_floorGroup) : IsCompact (C ∩ S))`;
  `fun k hk ↦ ..` for `?H ≤ K` needs a typed `have hI : H ≤ K := fun k hk ↦ (Subgroup.mem_inf.1 hk).2.1`.
- `simpa .. using t`: t has no expected type -> `(R := R)` or `simp only; exact t`; let-fvar in goal:
  `simpa [σ] using ..`. `simp [h]` fails if h's LHS is simp-reducible -> `simp only [h]; simp`.
- simp args may be terms with `_`: `integral_congr_ae ((ae_..).mono fun _ ↦ Φe _)`,
  `(form_vectorOfLastEntry hN).2`, `fun a ↦ lem hl i a (.inl ⟨hi, hi⟩)`, `pKa Z _ _ hl`.
- Empty Fintype: `rw [univ_eq_empty, sum_empty, mul_zero]; exact zero_le` (plain `simp` FAILED).
- fun_prop: `Continuous` yes, `ContinuousAt` (units) no -> `(h : Continuous ..).continuousAt..`.
- gcongr closes by assumption; positivity can't unfold defs. ring/linarith see through `let`; simp
  does NOT (`simp [x]`). rw's closing rfl sees through let/`set` vars.
- rcases `-` on a var a later hyp depends on -> `_`. lia knows 𝔰.n = ϱ+1. Keep `seal Finset.sum in`.
- `obtain ⟨d, hd⟩ := exists_add_of_le h; rw [hd]` instead of `rfl` subst in big context.

## FAILED (don't retry)
- Unknown: `mul_le_mul_left'`, `ENNReal.ne_top_of_mul_ne_top_right`.
- With `open Matrix ENNReal`, `mul_inv_rev` etc. "Ambiguous" in simp -> `_root_.`.
- `linarith [(mod_cast h : (a:ℝ) ≤ b)]`, `linarith [lem (n := ..)]` with mvar -> typed have.
- `simp only [indicator_of_mem h]` with UNTYPED h; `Set.indicator_apply` needs Decidable.

## Context notes (New.Floors / New.Filling / New.Spanning)
- IsCut W anon `⟨⟨⟨meas, C, bound⟩, law⟩, supp⟩`; `Γ.floorsConst` is a DEF (typed have).
- Gauge: `Γ.two_le_loss`, `Γ.one_le_loss`, `Gauge.IsShell.setLIntegral_le`,
  `Gauge.lintegral_le_of_shells`; `hF.gauge hL` ofSize j = `{x | ‖x‖ ≤ L^j}` (defeq).
- `hF.haarRatio_ne_zero_and_groupMeasure_eq_smul` = `⟨⟨h0, hT⟩, hμ, hU, hle⟩`; keep ascriptions.
- IsCutBessel: `norm_floorForm_le`, `exists_gauge_isHead`, `lintegral_formMajorant_ne_top`.
  `HasLocalBounds` fields: psi_zero, integrable_and_integral_update, posSemidef, continuous,
  norm_bot_le, norm_le_of_isUnit_sub, σ-condition.
- Frames: `h.exists_gauge_isHead p q`; `weylElem_mul_left_comm hs`: .1 `w*(s*x)=s*(w*x)`, .2 with
  `w⁻¹`; `weylRatio ϱ p q = w_q⁻¹ * w_p`; `qMb` rfl `Z.besselVector x c = extendedBesselChar ..`.
- TopFloor (fixed): `fiberPairing Z p q e` (dite on `∃ l ∈ floorGroup ϱ, orbitPoint 𝔰.top l = e`),
  `headSumNormSq Z R ω l`, `lastEntryDensity π Z p q`, `h.two_le_card : 2 ≤ card 𝔰.κ`,
  `orbitPoint_mem_lastVectorQuadric hl`; `exists_step_function_eqOn_fiberPairing Z p q` ->
  `obtain ⟨Φ, Φs, Φu, -, Φe⟩`, `(isLocallyConstant_of_eventually_add Φu).continuous`.

## Results
- All 9 files pass, ~40-55% shorter each (latest: TopFloor 746->~350 lines, 16 lemmas -> 7 helpers).
