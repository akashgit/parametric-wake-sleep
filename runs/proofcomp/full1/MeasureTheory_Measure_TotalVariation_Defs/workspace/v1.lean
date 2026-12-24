module

public import Mathlib.MeasureTheory.VectorMeasure.TotalVariation

import Mathlib.MeasureTheory.Measure.Sub
import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic

@[expose] public section

open MeasureTheory

open scoped ENNReal

namespace MeasureTheory

variable {𝓧 : Type*} {m𝓧 : MeasurableSpace 𝓧} {μ ν : Measure 𝓧}

open Classical in
@[no_expose] noncomputable def etvDist (μ ν : Measure 𝓧) : ℝ≥0∞ :=
  if h : IsFiniteMeasure μ ∧ IsFiniteMeasure ν then
    haveI := h.1
    haveI := h.2
    VectorMeasure.etvDist μ.toSignedMeasure ν.toSignedMeasure
  else ∞

noncomputable def tvDist (μ ν : Measure 𝓧) : ℝ := (etvDist μ ν).toReal

lemma A [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν = VectorMeasure.etvDist μ.toSignedMeasure ν.toSignedMeasure := dif_pos ⟨‹_›, ‹_›⟩

lemma B (h : ¬(IsFiniteMeasure μ ∧ IsFiniteMeasure ν)) : etvDist μ ν = ∞ := dif_neg h

@[simp]
lemma etvDist_zero_right (μ : Measure 𝓧) : etvDist μ 0 = μ Set.univ := by
  by_cases h : IsFiniteMeasure μ
  · simp [A]
  · rw [B (by tauto), not_isFiniteMeasure_iff.mp h]

lemma C (μ ν : Measure 𝓧) : etvDist μ ν = etvDist ν μ := by
  by_cases h : IsFiniteMeasure μ ∧ IsFiniteMeasure ν
  · cases h; rw [A, A, VectorMeasure.etvDist_comm]
  · rw [B h, B (by tauto)]

@[simp]
lemma etvDist_zero_left (ν : Measure 𝓧) : etvDist 0 ν = ν Set.univ := by
  rw [C, etvDist_zero_right]

lemma T (μ ν ξ : Measure 𝓧) : etvDist μ ξ ≤ etvDist μ ν + etvDist ν ξ := by
  by_cases IsFiniteMeasure μ <;> by_cases IsFiniteMeasure ν <;> by_cases IsFiniteMeasure ξ <;>
    simp [A, B, *, VectorMeasure.etvDist_triangle]

lemma etvDist_lt_top (μ ν : Measure 𝓧) [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν < ∞ := (T μ 0 ν).trans_lt (by simp)

@[simp]
lemma etvDist_ne_top (μ ν : Measure 𝓧) [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν ≠ ∞ := (etvDist_lt_top μ ν).ne

lemma etvDist_ne_top_iff : etvDist μ ν ≠ ∞ ↔ IsFiniteMeasure μ ∧ IsFiniteMeasure ν :=
  ⟨not_imp_comm.1 B, fun ⟨_, _⟩ => etvDist_ne_top μ ν⟩

lemma etvDist_eq_iSup_finPartition_eNorm [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν =
      ⨆ (P : Finpartition (⟨.univ, .univ⟩ : Subtype (MeasurableSet (α := 𝓧)))),
        ∑ p ∈ P.parts, ‖μ.real p - ν.real p‖ₑ := by
  simp only [A, VectorMeasure.etvDist_eq_iSup_finPartition_eNorm, Measure.toSignedMeasure_apply]
  congrm ⨆ P, ∑ s ∈ _, ?_
  simp [s.2]

@[deprecated (since := "2026-11-06")]
alias etvDist_eq_iSup_finPartition_enorm := etvDist_eq_iSup_finPartition_eNorm

@[simp]
lemma etvDist_self (μ : Measure 𝓧) [IsFiniteMeasure μ] : etvDist μ μ = 0 := by simp [A]

@[simp]
lemma etvDist_eq_zero_iff {μ ν : Measure 𝓧} [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν = 0 ↔ μ = ν := by simp [A]

lemma etvDist_restrict_add_compl {s : Set 𝓧} (hs : MeasurableSet s) :
    etvDist (μ.restrict s) (ν.restrict s) + etvDist (μ.restrict sᶜ) (ν.restrict sᶜ) =
      etvDist μ ν := by
  by_cases h : IsFiniteMeasure μ ∧ IsFiniteMeasure ν
  · cases h
    simp only [A, ← VectorMeasure.restrict_toSignedMeasure hs,
      ← VectorMeasure.restrict_toSignedMeasure hs.compl, VectorMeasure.etvDist_restrict_add_compl hs]
  · rw [B h, ENNReal.add_eq_top]
    by_contra! h'
    simp only [etvDist_ne_top_iff, isFiniteMeasure_restrict] at h'
    refine h ⟨⟨?_⟩, ⟨?_⟩⟩ <;> rw [← measure_add_measure_compl hs] <;> simp [h', lt_top_iff_ne_top]

lemma etvDist_of_ge [IsFiniteMeasure ν] (hμν : ν ≤ μ) :
    etvDist μ ν = μ Set.univ - ν Set.univ := by
  by_cases h : IsFiniteMeasure μ
  · rw [← Measure.sub_apply .univ hμν, ← etvDist_zero_right]
    simp only [etvDist_eq_iSup_finPartition_eNorm, measureReal_zero, Pi.zero_apply, sub_zero]
    congrm ⨆ P, ∑ s ∈ _, ‖?_‖ₑ
    simp only [Measure.real, Measure.sub_apply s.2 hμν,
      ENNReal.toReal_sub_of_le (hμν s) (measure_ne_top _ _)]
  · rw [B (by tauto), not_isFiniteMeasure_iff.mp h,
      ENNReal.sub_eq_top_iff.2 ⟨rfl, measure_ne_top _ _⟩]

lemma etvDist_of_le [IsFiniteMeasure μ] (hμν : μ ≤ ν) :
    etvDist μ ν = ν Set.univ - μ Set.univ := by
  rw [C, etvDist_of_ge hμν]

@[simp] lemma tvDist_nonneg : 0 ≤ tvDist μ ν := ENNReal.toReal_nonneg

lemma tvDist_of_not_isFiniteMeasure (h : ¬ (IsFiniteMeasure μ ∧ IsFiniteMeasure ν)) :
    tvDist μ ν = 0 := by simp [tvDist, B h]

lemma tvDist_of_not_isFiniteMeasure_left (h : ¬ IsFiniteMeasure μ) : tvDist μ ν = 0 :=
  tvDist_of_not_isFiniteMeasure (by tauto)

lemma tvDist_of_not_isFiniteMeasure_right (h : ¬ IsFiniteMeasure ν) : tvDist μ ν = 0 :=
  tvDist_of_not_isFiniteMeasure (by tauto)

lemma ofReal_tvDist (μ ν : Measure 𝓧) [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    ENNReal.ofReal (tvDist μ ν) = etvDist μ ν := by simp [tvDist]

lemma tvDist_eq_iSup_finPartition_abs [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    tvDist μ ν = ⨆ (P : Finpartition (⟨.univ, .univ⟩ : Subtype (MeasurableSet (α := 𝓧)))),
      ∑ p ∈ P.parts, |μ.real p - ν.real p| := by
  simp [tvDist, etvDist_eq_iSup_finPartition_eNorm, ENNReal.toReal_iSup, ENNReal.toReal_sum]

@[simp]
lemma tvDist_self (μ : Measure 𝓧) : tvDist μ μ = 0 := by
  by_cases h : IsFiniteMeasure μ <;> simp [tvDist, B, h]

@[simp]
lemma tvDist_eq_zero_iff {μ ν : Measure 𝓧} [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    tvDist μ ν = 0 ↔ μ = ν := by simp [tvDist, ENNReal.toReal_eq_zero_iff]

lemma tvDist_comm (μ ν : Measure 𝓧) : tvDist μ ν = tvDist ν μ := by simp [tvDist, C]

lemma tvDist_triangle (μ ν ξ : Measure 𝓧) [IsFiniteMeasure ν] :
    tvDist μ ξ ≤ tvDist μ ν + tvDist ν ξ := by
  by_cases h : IsFiniteMeasure μ ∧ IsFiniteMeasure ξ
  · cases h; exact ENNReal.toReal_le_add (T ..) (by simp) (by simp)
  · exact (tvDist_of_not_isFiniteMeasure h).trans_le (add_nonneg tvDist_nonneg tvDist_nonneg)

@[simp]
lemma tvDist_zero_right (μ : Measure 𝓧) : tvDist μ 0 = μ.real Set.univ := by
  simp [tvDist, Measure.real]

@[simp]
lemma tvDist_zero_left (ν : Measure 𝓧) : tvDist 0 ν = ν.real Set.univ := by
  simp [tvDist, Measure.real]

lemma tvDist_restrict_add_compl [IsFiniteMeasure μ] [IsFiniteMeasure ν] {s : Set 𝓧}
    (hs : MeasurableSet s) :
    tvDist (μ.restrict s) (ν.restrict s) + tvDist (μ.restrict sᶜ) (ν.restrict sᶜ) = tvDist μ ν := by
  simp [tvDist, ← ENNReal.toReal_add, etvDist_restrict_add_compl hs]

lemma tvDist_of_ge [IsFiniteMeasure μ] (hμν : ν ≤ μ) :
    tvDist μ ν = μ.real Set.univ - ν.real Set.univ := by
  have := isFiniteMeasure_of_le μ hμν
  rw [tvDist, etvDist_of_ge hμν]
  exact ENNReal.toReal_sub_of_le (hμν _) (by simp)

lemma tvDist_of_le [IsFiniteMeasure ν] (hμν : μ ≤ ν) :
    tvDist μ ν = ν.real Set.univ - μ.real Set.univ := by
  rw [tvDist_comm, tvDist_of_ge hμν]

lemma tvDist_le_add : tvDist μ ν ≤ μ.real Set.univ + ν.real Set.univ := by
  simpa using tvDist_triangle μ 0 ν

end MeasureTheory
