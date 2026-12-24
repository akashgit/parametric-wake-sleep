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
         {a b c : ℝ} {L R : E}

variable [CompleteSpace E]

theorem I (hf : LocallyIntegrableOn f (Ioi 0)) (hc : 0 < c) (ha : 0 < a) (hb : 0 < b) :
    IntervalIntegrable (fun x ↦ x⁻¹ • f (c * x)) volume a b := by
  have := (hf.integrableOn_compact_subset (ordConnected_Ioi.uIcc_subset (mul_pos hc ha)
    (mul_pos hc hb)) isCompact_uIcc).intervalIntegrable.comp_mul_left (c := c)
  simp [hc.ne'] at this
  exact this.continuousOn_smul (continuousOn_inv₀.mono fun x hx ↦
    ne_of_gt (ordConnected_Ioi.uIcc_subset ha hb hx))

theorem J (hc : 0 < c) : ∫ x in a..b, x⁻¹ • f (c * x) = ∫ x in c * a..c * b, x⁻¹ • f (1 * x) := by
  simp_rw [one_mul, ← smul_integral_comp_mul_left, ← intervalIntegral.integral_smul, smul_smul,
    mul_inv, mul_inv_cancel_left₀ hc.ne']

theorem B {F : Filter ℝ} [F.IsCountablyGenerated] [TendstoIxxClass Icc F F]
    (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hu : ∀ c > 0, Tendsto (· * c) F F) (hL : Tendsto f F (𝓝 L)) (hp : ∀ᶠ t in F, 0 < t) :
    Tendsto (fun t ↦ ∫ x in a..b, x⁻¹ • f (t * x)) F (𝓝 (log (b / a) • L)) := by
  rw [← integral_inv_of_pos ha hb, ← intervalIntegral.integral_smul_const]
  refine intervalIntegral.tendsto_integral_filter_of_dominated_convergence
    (fun x ↦ x⁻¹ * (‖L‖ + 1)) (hp.mono fun t ht ↦ (I hf ht ha hb).def'.aestronglyMeasurable) ?_
    (I (f := fun _ ↦ ‖L‖ + 1) (locallyIntegrableOn_const _) one_pos ha hb)
    (ae_of_all _ fun x hx ↦ (hL.comp (hu x ((lt_min ha hb).trans hx.1))).const_smul _)
  filter_upwards [hp, tendsto_smallSets_iff.1 ((hu a ha).uIcc (hu b hb)) _
    (tendsto_def.1 hL _ (closedBall_mem_nhds L one_pos))] with t ht h
  refine ae_of_all _ fun x hx ↦ ?_
  have := inv_nonneg.2 ((lt_min ha hb).trans hx.1).le
  exact (norm_smul_of_nonneg this _).trans_le (mul_le_mul_of_nonneg_left
    (norm_le_of_mem_closedBall (h ((monotone_mul_left_of_nonneg ht.le).mapsTo_uIcc
      (uIoc_subset_uIcc hx)))) this)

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
      ((continuous_id.mul continuous_const).tendsto' 0 0 (zero_mul c)),
      eventually_nhdsWithin_of_forall fun t ht ↦ mul_pos ht hc⟩
  rw [smul_sub]
  refine (((B hf ha hb T hL self_mem_nhdsWithin).comp tendsto_fst).sub
    ((B hf ha hb (fun _ ↦ tendsto_id.atTop_mul_const) hR (eventually_gt_atTop 0)).comp
      tendsto_snd)).congr' ?_
  filter_upwards [prod_mem_prod self_mem_nhdsWithin (eventually_gt_atTop 0)] with p h
  simp_rw [Function.comp_apply, smul_sub, integral_sub (I hf ha h.1 h.2) (I hf hb h.1 h.2), J ha,
    J hb, J h.1, J h.2, mul_comm p.1, mul_comm p.2]
  exact integral_interval_sub_interval_comm (I hf one_pos (mul_pos ha h.1) (mul_pos hb h.1))
    (I hf one_pos (mul_pos ha h.2) (mul_pos hb h.2)) (I hf one_pos (mul_pos ha h.1) (mul_pos ha h.2))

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
  exact isClosed_closedBall.mem_of_tendsto (intervalIntegral_tendsto_integral_Ioi ε
    (hint.mono_set (Ioi_subset_Ioi (le_of_lt hε))) tendsto_id) h

end Frullani
