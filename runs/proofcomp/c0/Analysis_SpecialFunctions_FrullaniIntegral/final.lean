/-
Copyright (c) 2026 Louis (Yiyang) Liu. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Louis (Yiyang) Liu
-/
module

public import Mathlib.MeasureTheory.Integral.IntegralEqImproper

import Mathlib.Analysis.SpecialFunctions.Integrals.Basic

/-!
# Frullani's integral

This file proves **Frullani's integral**: if `f : ℝ → E` is locally integrable on `(0, ∞)` with
`f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`, and `0 < a` and `0 < b`, then
`∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R)`
(`Frullani.integral_Ioi_eq`), provided the integrand is integrable on `(0, ∞)`.

We also prove a limit form `Frullani.tendsto_intervalIntegral`, which does not require global
integrability of the integrand.
-/

public section

open Real Set Filter MeasureTheory intervalIntegral Metric

open scoped Topology

namespace Frullani

variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E] {f : ℝ → E}
         {a b c : ℝ} {L R : E}

variable [CompleteSpace E]

theorem j (i : LocallyIntegrableOn f (Ioi 0)) (p : 0 < a) (q : 0 < b) (r : 0 < c) :
    IntervalIntegrable (fun x ↦ x⁻¹ • f (c * x)) volume a b := by
  have := ((i.integrableOn_compact_subset (by simp [uIcc, Icc_subset_Ioi_iff, mul_pos r p,
    mul_pos r q]) isCompact_uIcc).intervalIntegrable : IntervalIntegrable f volume (c * a)
    (c * b)).comp_mul_left (c := c)
  simp only [mul_div_cancel_left₀ _ r.ne'] at this
  exact this.continuousOn_smul (continuousOn_inv₀.mono fun x y ↦ ((lt_min p q).trans_le y.1).ne')

theorem n (h : c ≠ 0) : ∫ x in a..b, x⁻¹ • f (c * x) = ∫ x in c * a..c * b, x⁻¹ • f (1 * x) := by
  rw [← smul_integral_comp_mul_left, ← intervalIntegral.integral_smul]
  simp_rw [smul_smul, mul_inv, mul_inv_cancel_left₀ h, one_mul]

theorem w {F : Filter ℝ} {V : E} (i : LocallyIntegrableOn f (Ioi 0)) (p : 0 < a) (q : 0 < b)
    (o : ∀ᶠ t in F, 0 < t) (h : ∀ δ > 0, ∀ᶠ t in F, ∀ x ∈ uIoc a b, dist (f (t * x)) V < δ) :
    Tendsto (fun t ↦ ∫ x in a * t..b * t, x⁻¹ • f (1 * x)) F (𝓝 (log (b / a) • V)) := by
  have s : uIcc a b ⊆ {0}ᶜ := fun x y ↦ ((lt_min p q).trans_le y.1).ne'
  refine Metric.tendsto_nhds.2 fun δ e ↦ ?_
  obtain ⟨d, k, l⟩ := exists_pos_mul_lt e |log (b / a)|
  filter_upwards [o, h d k] with t u h
  rw [mul_comm a, mul_comm b, ← n u.ne', dist_eq_norm, ← integral_inv_of_pos p q,
    ← intervalIntegral.integral_smul_const, ← integral_sub (j i p q u)]
  refine (norm_integral_le_abs_of_norm_le (g := fun x ↦ x⁻¹ * d)
    ((ae_restrict_mem measurableSet_uIoc).mono fun x y ↦ ?_)
    ((continuousOn_inv₀.mono s).mul continuousOn_const).intervalIntegrable).trans_lt ?_
  · have m := inv_nonneg.2 ((lt_min p q).trans y.1).le
    rw [← smul_sub, norm_smul_of_nonneg m, ← dist_eq_norm]
    exact mul_le_mul_of_nonneg_left (h x y).le m
  · rwa [intervalIntegral.integral_mul_const, integral_inv_of_pos p q, abs_mul, abs_of_pos k]
  · exact ((continuousOn_inv₀.mono s).smul continuousOn_const).intervalIntegrable

/-- **Frullani's integral**, limit form, for functions valued in a complete normed space.
If `f` is locally integrable on `(0, ∞)` with `f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`,
and `0 < a` and `0 < b`, then `∫ x in ε..r, x⁻¹ • (f (a * x) - f (b * x)) → log (b / a) • (L - R)`
as `ε → 0⁺` and `r → +∞`. -/
theorem tendsto_intervalIntegral (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hL : Tendsto f (𝓝[>] 0) (𝓝 L)) (hR : Tendsto f atTop (𝓝 R)) :
    Tendsto (fun p : ℝ × ℝ ↦ ∫ x in p.1..p.2, x⁻¹ • (f (a * x) - f (b * x)))
      ((𝓝[>] 0) ×ˢ atTop) (𝓝 (log (b / a) • (L - R))) := by
  rw [smul_sub]
  refine Tendsto.congr' ?_ (((w hf ha hb self_mem_nhdsWithin fun δ e ↦ by
    obtain ⟨η, h, s⟩ := mem_nhdsGT_iff_exists_Ioo_subset.1 (Metric.tendsto_nhds.1 hL δ e)
    have m : 0 < max a b := lt_max_of_lt_left ha
    filter_upwards [Ioo_mem_nhdsGT (div_pos h m)] with t u x y
    exact s ⟨mul_pos u.1 ((lt_min ha hb).trans y.1), (mul_le_mul_of_nonneg_left y.2
      u.1.le).trans_lt ((lt_div_iff₀ m).1 u.2)⟩).comp tendsto_fst).sub
    ((w hf ha hb (Ioi_mem_atTop 0) fun δ e ↦ by
    obtain ⟨N, h⟩ := eventually_atTop.1 (Metric.tendsto_nhds.1 hR δ e)
    filter_upwards [eventually_ge_atTop (N / min a b), eventually_gt_atTop 0] with t u v x y
    exact h _ (((div_le_iff₀ (lt_min ha hb)).1 u).trans
      (mul_le_mul_of_nonneg_left y.1.le v.le))).comp tendsto_snd))
  filter_upwards [prod_mem_prod self_mem_nhdsWithin (Ioi_mem_atTop 0)] with p ⟨e, r⟩
  simp only [Function.comp, smul_sub]
  rw [integral_sub (j hf e r ha) (j hf e r hb), n ha.ne', n hb.ne',
    integral_interval_sub_interval_comm (j hf (mul_pos ha e) (mul_pos ha r) one_pos)
      (j hf (mul_pos hb e) (mul_pos hb r) one_pos) (j hf (mul_pos ha e) (mul_pos hb e) one_pos)]

/-- **Frullani's integral** for functions valued in a complete normed space.
If `f` is locally integrable on `(0, ∞)` with `f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`,
`0 < a` and `0 < b`, and `x ↦ x⁻¹ • (f (a * x) - f (b * x))` is integrable on `(0, ∞)`, then
`∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R)`. -/
theorem integral_Ioi_eq (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hL : Tendsto f (𝓝[>] 0) (𝓝 L)) (hR : Tendsto f atTop (𝓝 R))
    (hint : IntegrableOn (fun x ↦ x⁻¹ • (f (a * x) - f (b * x))) (Ioi 0)) :
    ∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R) := by
  refine AECover.integral_eq_of_tendsto (φ := fun p : ℝ × ℝ ↦ Ioc p.1 p.2)
    ⟨(ae_restrict_mem measurableSet_Ioi).mono fun x h ↦
      prod_mem_prod (nhdsWithin_le_nhds (Iio_mem_nhds h)) (Ici_mem_atTop x),
      by simp⟩ _ hint ((tendsto_intervalIntegral hf ha hb hL hR).congr' ?_)
  filter_upwards [prod_mem_prod (Ioo_mem_nhdsGT ha) (Ici_mem_atTop a)] with p h
  rw [integral_of_le, Measure.restrict_restrict_of_subset] <;> grind

end Frullani
