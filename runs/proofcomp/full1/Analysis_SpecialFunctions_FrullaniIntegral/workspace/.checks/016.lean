/-
Copyright (c) 2026 Louis (Yiyang) Liu. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Louis (Yiyang) Liu
-/
module

public import Mathlib.MeasureTheory.Integral.IntegralEqImproper

import Mathlib.Analysis.SpecialFunctions.Integrals.Basic

public section

open Real Set Filter MeasureTheory intervalIntegral Metric Topology

namespace Frullani

variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E] {f : ℝ → E}
         {a b c : ℝ} {L R : E} [CompleteSpace E]

theorem I (h : LocallyIntegrableOn f (Ioi 0)) (i : 0 < c) (j : 0 < a) (k : 0 < b) :
    IntervalIntegrable (fun x ↦ x⁻¹ • f (c * x)) volume a b := by
  have q := (h.integrableOn_compact_subset (ordConnected_Ioi.uIcc_subset (mul_pos i j)
    (mul_pos i k)) isCompact_uIcc).intervalIntegrable.comp_mul_left (c := c)
  simp [i.ne'] at q
  exact q.continuousOn_smul (continuousOn_inv₀.mono fun x m ↦
    ne_of_gt (ordConnected_Ioi.uIcc_subset j k m))

theorem J (h : 0 < c) : ∫ x in a..b, x⁻¹ • f (c * x) = ∫ x in c * a..c * b, x⁻¹ • f (1 * x) := by
  simp_rw [one_mul, ← smul_integral_comp_mul_left, ← intervalIntegral.integral_smul, smul_smul,
    mul_inv, mul_inv_cancel_left₀ h.ne']

/-- **Frullani's integral**, limit form, for functions valued in a complete normed space.
If `f` is locally integrable on `(0, ∞)` with `f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`,
and `0 < a` and `0 < b`, then `∫ x in ε..r, x⁻¹ • (f (a * x) - f (b * x)) → log (b / a) • (L - R)`
as `ε → 0⁺` and `r → +∞`. -/
theorem tendsto_intervalIntegral (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hL : Tendsto f (𝓝[>] 0) (𝓝 L)) (hR : Tendsto f atTop (𝓝 R)) :
    Tendsto (fun p : ℝ × ℝ ↦ ∫ x in p.1..p.2, x⁻¹ • (f (a * x) - f (b * x)))
      ((𝓝[>] 0) ×ˢ atTop) (𝓝 (log (b / a) • (L - R))) := by
  have B {F : Filter ℝ} [F.IsCountablyGenerated] [TendstoIxxClass Icc F F] {L}
      (u : ∀ c > 0, Tendsto (· * c) F F) (l : Tendsto f F (𝓝 L)) (q : ∀ᶠ t in F, 0 < t) :
      Tendsto (fun t ↦ ∫ x in a..b, x⁻¹ • f (t * x)) F (𝓝 (log (b / a) • L)) := by
    rw [← integral_inv_of_pos ha hb, ← intervalIntegral.integral_smul_const]
    refine tendsto_integral_filter_of_dominated_convergence _
      (q.mono fun t h ↦ (I hf h ha hb).def'.1) ?_
      (I (locallyIntegrableOn_const (‖L‖ + 1)) one_pos ha hb).norm
      (ae_of_all _ fun x m ↦ (l.comp (u x ((lt_min ha hb).trans m.1))).const_smul _)
    filter_upwards [q, tendsto_smallSets_iff.1 ((u a ha).uIcc (u b hb)) _
      (l (closedBall_mem_nhds L one_pos))] with t n h
    filter_upwards with x m
    simp only [norm_smul]
    gcongr
    exact (norm_le_of_mem_closedBall (h ((monotone_mul_left_of_nonneg n.le).mapsTo_uIcc
      (uIoc_subset_uIcc m)))).trans (le_abs_self _)
  have T (c : ℝ) (h : 0 < c) : Tendsto (· * c) (𝓝[>] 0) (𝓝[>] 0) :=
    ((continuous_mul_const c).tendsto' 0 0 (zero_mul c)).inf
      (tendsto_principal_principal.2 fun _ x ↦ mul_pos x h)
  rw [smul_sub]
  refine (((B T hL self_mem_nhdsWithin).comp tendsto_fst).sub
    ((B (fun _ ↦ tendsto_id.atTop_mul_const) hR (Ioi_mem_atTop 0)).comp
      tendsto_snd)).congr' ?_
  filter_upwards [prod_mem_prod self_mem_nhdsWithin (Ioi_mem_atTop 0)] with p ⟨h, g⟩
  simp_rw [Function.comp, smul_sub, integral_sub (I hf ha h g) (I hf hb h g), J ha, J hb,
    J h, J g, mul_comm a, mul_comm b]
  exact integral_interval_sub_interval_comm (I hf one_pos (mul_pos h ha) (mul_pos h hb))
    (I hf one_pos (mul_pos g ha) (mul_pos g hb)) (I hf one_pos (mul_pos h ha) (mul_pos g ha))

/-- **Frullani's integral** for functions valued in a complete normed space.
If `f` is locally integrable on `(0, ∞)` with `f x → L` as `x → 0⁺` and `f x → R` as `x → +∞`,
`0 < a` and `0 < b`, and `x ↦ x⁻¹ • (f (a * x) - f (b * x))` is integrable on `(0, ∞)`, then
`∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R)`. -/
theorem integral_Ioi_eq (hf : LocallyIntegrableOn f (Ioi 0)) (ha : 0 < a) (hb : 0 < b)
    (hL : Tendsto f (𝓝[>] 0) (𝓝 L)) (hR : Tendsto f atTop (𝓝 R))
    (hint : IntegrableOn (fun x ↦ x⁻¹ • (f (a * x) - f (b * x))) (Ioi 0)) :
    ∫ x in Ioi 0, x⁻¹ • (f (a * x) - f (b * x)) = log (b / a) • (L - R) := by
  refine tendsto_nhds_unique (hint.continuousWithinAt_Ici_primitive_Ioi.mono Ioi_subset_Ici_self)
    ((closed_nhds_basis _).tendsto_right_iff.2 fun s ⟨m, k⟩ ↦ ?_)
  filter_upwards [((tendsto_intervalIntegral hf ha hb hL hR).eventually_mem m).curry,
    self_mem_nhdsWithin] with e h q
  exact k.mem_of_tendsto (intervalIntegral_tendsto_integral_Ioi e
    (hint.mono_set fun _ ↦ lt_trans q) tendsto_id) h
