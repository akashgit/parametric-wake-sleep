/-
Copyright (c) 2026 Louis (Yiyang) Liu. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Louis (Yiyang) Liu
-/
module

public import Mathlib.MeasureTheory.Integral.IntegralEqImproper

import Mathlib.Analysis.SpecialFunctions.Integrals.Basic

public section

open Real Set Filter MeasureTheory intervalIntegral Metric

open scoped Topology

namespace Frullani

variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E] {f : ℝ → E}
         {a b c d : ℝ} {L R : E}

variable [CompleteSpace E]

theorem I (hf : LocallyIntegrableOn f (Ioi 0)) (hc : 0 < c) (ha : 0 < a) (hb : 0 < b) :
    IntervalIntegrable (fun x ↦ x⁻¹ • f (c * x)) volume a b := by
  have := (hf.integrableOn_compact_subset (ordConnected_Ioi.uIcc_subset (mul_pos hc ha)
    (mul_pos hc hb)) isCompact_uIcc).intervalIntegrable.comp_mul_left c
  simp only [mul_div_cancel_left₀ _ hc.ne'] at this
  exact this.continuousOn_smul (continuousOn_inv₀.mono fun x hx ↦
    ne_of_gt (ordConnected_Ioi.uIcc_subset ha hb hx))

theorem I' (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b) :
    IntervalIntegrable (fun x ↦ x⁻¹ • f x) volume a b := by
  simpa using I hf one_pos ha hb

theorem J (hc : c ≠ 0) : ∫ x in a..b, x⁻¹ • f (c * x) = ∫ x in c * a..c * b, x⁻¹ • f x := by
  simp_rw [← smul_integral_comp_mul_left, ← intervalIntegral.integral_smul, smul_smul, mul_inv,
    mul_inv_cancel_left₀ hc]

theorem A (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b) (hc : 0 < c)
    (hd : 0 < d) : (∫ x in a..b, x⁻¹ • f (c * x)) - ∫ x in a..b, x⁻¹ • f (d * x) =
      ∫ x in c..d, x⁻¹ • (f (a * x) - f (b * x)) := by
  simp_rw [smul_sub, integral_sub (I hf ha hc hd) (I hf hb hc hd), J ha.ne', J hb.ne', J hc.ne',
    J hd.ne', mul_comm c, mul_comm d]
  exact integral_interval_sub_interval_comm (I' hf (mul_pos ha hc) (mul_pos hb hc))
    (I' hf (mul_pos ha hd) (mul_pos hb hd)) (I' hf (mul_pos ha hc) (mul_pos ha hd))

theorem B {F G : Filter ℝ} [F.IsCountablyGenerated] (hf : LocallyIntegrableOn f (Ioi 0))
    (ha : 0 < a) (hb : 0 < b) (hu : Tendsto (fun t ↦ uIcc (t * a) (t * b)) F G.smallSets)
    (hL : Tendsto f G (𝓝 L)) (hp : ∀ᶠ t in F, 0 < t) :
    Tendsto (fun t ↦ ∫ x in a..b, x⁻¹ • f (t * x)) F (𝓝 (log (b / a) • L)) := by
  have M : ∀ᶠ t in F, ∀ x ∈ Ι a b, t * x ∈ uIcc (t * a) (t * b) :=
    hp.mono fun t ht x hx ↦ (monotone_mul_left_of_nonneg ht.le).mapsTo_uIcc (uIoc_subset_uIcc hx)
  rw [← integral_inv_of_pos ha hb, ← intervalIntegral.integral_smul_const]
  refine intervalIntegral.tendsto_integral_filter_of_dominated_convergence
    (fun x ↦ x⁻¹ * (‖L‖ + 1)) (hp.mono fun t ht ↦ (I hf ht ha hb).def'.aestronglyMeasurable) ?_
    (I (f := fun _ ↦ ‖L‖ + 1) (locallyIntegrableOn_const _) one_pos ha hb)
    (ae_of_all _ fun x hx ↦ (hL.comp (hu.of_smallSets (M.mono fun t h ↦ h x hx))).const_smul _)
  filter_upwards [M, tendsto_smallSets_iff.1 hu _ (tendsto_def.1 hL _ (closedBall_mem_nhds L one_pos))]
    with t h1 h2
  refine ae_of_all _ fun x hx ↦ ?_
  have := inv_nonneg.2 ((lt_min ha hb).trans hx.1).le
  exact (norm_smul_of_nonneg this _).trans_le
    (mul_le_mul_of_nonneg_left (norm_le_of_mem_closedBall (h2 (h1 x hx))) this)

/-- **Frullani's integral**, limit form, for functions valued in a complete normed space.
If `f` is locally integrable on `(0, ∞)` with `f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`,
and `0 < a` and `0 < b`, then `∫ x in ε..r, x⁻¹ • (f (a * x) - f (b * x)) → log (b / a) • (L - R)`
as `ε → 0⁺` and `r → +∞`. -/
theorem tendsto_intervalIntegral (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hL : Tendsto f (𝓝[>] 0) (𝓝 L)) (hR : Tendsto f atTop (𝓝 R)) :
    Tendsto (fun p : ℝ × ℝ ↦ ∫ x in p.1..p.2, x⁻¹ • (f (a * x) - f (b * x)))
      ((𝓝[>] 0) ×ˢ atTop) (𝓝 (log (b / a) • (L - R))) := by
  have T (c : ℝ) (hc : 0 < c) : Tendsto (· * c) (𝓝[>] 0) (𝓝[>] 0) :=
    tendsto_nhdsWithin_iff.2 ⟨tendsto_nhdsWithin_of_tendsto_nhds
      ((continuous_mul_right c).tendsto' 0 0 (zero_mul c)),
      eventually_nhdsWithin_of_forall fun t ht ↦ mul_pos ht hc⟩
  rw [smul_sub]
  refine (((B hf ha hb ((T a ha).uIcc (T b hb)) hL self_mem_nhdsWithin).comp tendsto_fst).sub
    ((B hf ha hb ((tendsto_id.atTop_mul_const ha).uIcc (tendsto_id.atTop_mul_const hb)) hR
      (eventually_gt_atTop 0)).comp tendsto_snd)).congr' ?_
  filter_upwards [prod_mem_prod self_mem_nhdsWithin (eventually_gt_atTop 0)] with p h
  exact A hf ha hb h.1 h.2

/-- **Frullani's integral** for functions valued in a complete normed space.
If `f` is locally integrable on `(0, ∞)` with `f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`,
`0 < a` and `0 < b`, and `x ↦ x⁻¹ • (f (a * x) - f (b * x))` is integrable on `(0, ∞)`, then
`∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R)`. -/
theorem integral_Ioi_eq (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hL : Tendsto f (𝓝[>] 0) (𝓝 L)) (hR : Tendsto f atTop (𝓝 R))
    (hint : IntegrableOn (fun x ↦ x⁻¹ • (f (a * x) - f (b * x))) (Ioi 0)) :
    ∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R) := by
  refine tendsto_nhds_unique (hint.continuousWithinAt_Ici_primitive_Ioi.mono Ioi_subset_Ici_self)
    (nhds_basis_closedBall.tendsto_right_iff.2 fun δ hδ ↦ ?_)
  filter_upwards [((tendsto_intervalIntegral hf ha hb hL hR).eventually_mem
    (closedBall_mem_nhds _ hδ)).curry, self_mem_nhdsWithin] with ε h hε
  exact isClosed_ball.mem_of_tendsto (intervalIntegral_tendsto_integral_Ioi ε
    (hint.mono_set (Ioi_subset_Ioi (le_of_lt hε))) tendsto_id) h

example (c : ℝ) (hc : 0 < c) : Tendsto (c * ·) (𝓝[>] (0:ℝ)) (𝓝[>] 0) :=
  tendsto_iff_comap.2 (nhdsWithin_pos_comap_mul_left hc).ge

example (c : ℝ) (hc : 0 < c) : Tendsto (c * ·) (𝓝[>] (0:ℝ)) (𝓝[>] 0) :=
  tendsto_def.2 fun _ ↦ eventually_nhdsWithin_pos_mul_left hc

example (c : ℝ) (hc : 0 < c) : Tendsto (c * ·) (atTop : Filter ℝ) atTop :=
  tendsto_id.const_mul_atTop hc

end Frullani
