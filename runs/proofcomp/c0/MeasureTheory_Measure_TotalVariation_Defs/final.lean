/-
Copyright (c) 2026 Rémy Degenne. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Rémy Degenne
-/
module

public import Mathlib.MeasureTheory.VectorMeasure.TotalVariation

import Mathlib.MeasureTheory.Measure.Sub
import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic

/-!
# Total variation distance

We define the total variation distance between two finite measures, as the vector total variation
distance between the corresponding signed measures.

Note that with this definition, the total variation distance between probability measures takes
values in `[0, 2]`.
Some authors prefer to define the total variation distance as half of the value defined here,
so that it takes values in `[0, 1]`.

## Main definitions

* `etvDist μ ν`: total variation distance between two finite measures, defined as the value on the
  whole space of the variation of `μ - ν`, in which both measures are seen as signed measures.
  This distance takes values in `ℝ≥0∞`. If one of the measures is not finite, it is defined to be
  `∞`, and it is finite otherwise (see `etvDist_lt_top_iff`).
* `tvDist μ ν`: total variation distance between two finite measures,
  defined as `(etvDist μ ν).toReal`. It is equal to `0` if one of the measures is not finite.

## Main statements

* `tvDist_self`, `tvDist_eq_zero_iff`, `tvDist_comm`, `tvDist_triangle`: the total variation
  distance between finite measures is a distance.
-/

@[expose] public section

open MeasureTheory

open scoped ENNReal

namespace MeasureTheory

variable {𝓧 : Type*} {m𝓧 : MeasurableSpace 𝓧} {μ ν : Measure 𝓧}

open Classical in
/-- Total variation distance between two finite measures, with value in `ℝ≥0∞`.
If one of the measures is not finite, it is defined to be `∞`. -/
@[no_expose] noncomputable def etvDist (μ ν : Measure 𝓧) : ℝ≥0∞ :=
  if h : IsFiniteMeasure μ ∧ IsFiniteMeasure ν then
    haveI := h.1
    haveI := h.2
    VectorMeasure.etvDist μ.toSignedMeasure ν.toSignedMeasure
  else ∞

/-- Total variation distance between two finite measures, with value in `ℝ`.
If one of the measures is not finite, it is equal to `0`. -/
noncomputable def tvDist (μ ν : Measure 𝓧) : ℝ := (etvDist μ ν).toReal

section ETVDist

@[simp]
lemma etvDist_zero_right (μ : Measure 𝓧) : etvDist μ 0 = μ Set.univ := by
  simp_all [etvDist, isFiniteMeasure_iff]

@[simp]
lemma etvDist_zero_left (ν : Measure 𝓧) : etvDist 0 ν = ν Set.univ := by
  rw [← etvDist_zero_right]
  simp [etvDist]
  grind

lemma etvDist_lt_top (μ ν : Measure 𝓧) [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν < ∞ := by
  have a := etvDist_zero_right μ
  have b := etvDist_zero_left ν
  rw [etvDist, dif_pos ⟨inferInstance, inferInstance⟩] at *
  grw [VectorMeasure.etvDist_triangle, a, b]
  simp

@[simp]
lemma etvDist_ne_top (μ ν : Measure 𝓧) [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν ≠ ∞ := (etvDist_lt_top μ ν).ne

lemma etvDist_ne_top_iff : etvDist μ ν ≠ ∞ ↔ IsFiniteMeasure μ ∧ IsFiniteMeasure ν :=
  ⟨Not.imp_symm (dif_neg ·), fun ⟨_, _⟩ ↦ by simp⟩

lemma etvDist_eq_iSup_finPartition_eNorm [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν =
      ⨆ (P : Finpartition (⟨.univ, .univ⟩ : Subtype (MeasurableSet (α := 𝓧)))),
        ∑ p ∈ P.parts, ‖μ.real p - ν.real p‖ₑ := by
  simp [etvDist, *, VectorMeasure.etvDist_eq_iSup_finPartition_eNorm, Subtype.prop]

@[deprecated (since := "2026-11-06")]
alias etvDist_eq_iSup_finPartition_enorm := etvDist_eq_iSup_finPartition_eNorm

@[simp]
lemma etvDist_self (μ : Measure 𝓧) [IsFiniteMeasure μ] : etvDist μ μ = 0 := by
  simp [etvDist, *]

@[simp]
lemma etvDist_eq_zero_iff {μ ν : Measure 𝓧} [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    etvDist μ ν = 0 ↔ μ = ν := by
  simp [etvDist, *]

lemma etvDist_restrict_add_compl {s : Set 𝓧} (hs : MeasurableSet s) :
    etvDist (μ.restrict s) (ν.restrict s) + etvDist (μ.restrict sᶜ) (ν.restrict sᶜ) =
      etvDist μ ν := by
  by_cases h : etvDist μ ν = ∞
  · rw [h]
    contrapose h
    simp [etvDist_ne_top_iff] at h
    have ⟨⟨_, _⟩, _, _⟩ := h
    rw [← μ.restrict_add_restrict_compl hs, ← ν.restrict_add_restrict_compl hs]
    simp
  · have ⟨_, _⟩ := etvDist_ne_top_iff.1 h
    simp [etvDist, *, isFiniteMeasure_restrict, ← VectorMeasure.restrict_toSignedMeasure,
      VectorMeasure.etvDist_restrict_add_compl]

lemma etvDist_of_ge [IsFiniteMeasure ν] (hμν : ν ≤ μ) :
    etvDist μ ν = μ Set.univ - ν Set.univ := by
  by_cases hμ : IsFiniteMeasure μ
  · rw [← Measure.sub_apply .univ hμν, ← etvDist_zero_right]
    simp only [etvDist_eq_iSup_finPartition_eNorm]
    congrm ⨆ P, ∑ s ∈ _, ‖?_‖ₑ
    simp [Measure.real, Measure.sub_apply s.2 hμν, ENNReal.toReal_sub_of_le (hμν s)]
  · simp [etvDist, hμ, not_isFiniteMeasure_iff.1 hμ]

lemma etvDist_of_le [IsFiniteMeasure μ] (hμν : μ ≤ ν) :
    etvDist μ ν = ν Set.univ - μ Set.univ := by
  by_cases IsFiniteMeasure ν <;> simp [← etvDist_of_ge hμν, etvDist, *, VectorMeasure.etvDist_comm]

end ETVDist

section TVDist

@[simp] lemma tvDist_nonneg : 0 ≤ tvDist μ ν := ENNReal.toReal_nonneg

lemma tvDist_of_not_isFiniteMeasure (h : ¬ (IsFiniteMeasure μ ∧ IsFiniteMeasure ν)) :
    tvDist μ ν = 0 := by
    have h22 : ∀ {μ ν : Measure 𝓧} (h : ¬ (IsFiniteMeasure μ ∧ IsFiniteMeasure ν)), etvDist μ ν = ∞ := by
        intro μ ν h
        rw [etvDist, dite_eq_right h]
    simp [tvDist, h22 h]
lemma tvDist_of_not_isFiniteMeasure_left (h : ¬ IsFiniteMeasure μ) : tvDist μ ν = 0 :=
  tvDist_of_not_isFiniteMeasure (by tauto)

lemma tvDist_of_not_isFiniteMeasure_right (h : ¬ IsFiniteMeasure ν) : tvDist μ ν = 0 :=
  tvDist_of_not_isFiniteMeasure (by tauto)

lemma ofReal_tvDist (μ ν : Measure 𝓧) [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    ENNReal.ofReal (tvDist μ ν) = etvDist μ ν := by
  rw [tvDist, ENNReal.ofReal_toReal (etvDist_ne_top μ ν)]

lemma tvDist_eq_iSup_finPartition_abs [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    tvDist μ ν = ⨆ (P : Finpartition (⟨.univ, .univ⟩ : Subtype (MeasurableSet (α := 𝓧)))),
      ∑ p ∈ P.parts, |μ.real p - ν.real p| := by
  open ENNReal in simp [tvDist, etvDist_eq_iSup_finPartition_eNorm, toReal_iSup, toReal_sum]

@[simp]
lemma tvDist_self (μ : Measure 𝓧) : tvDist μ μ = 0 := by
  by_cases hμ : IsFiniteMeasure μ
  · simp [tvDist]
  · exact tvDist_of_not_isFiniteMeasure_left hμ

@[simp]
lemma tvDist_eq_zero_iff {μ ν : Measure 𝓧} [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    tvDist μ ν = 0 ↔ μ = ν := by simp [tvDist, ENNReal.toReal_eq_zero_iff]

lemma tvDist_comm (μ ν : Measure 𝓧) : tvDist μ ν = tvDist ν μ := by
  grind [tvDist, etvDist, VectorMeasure.etvDist_comm]

lemma tvDist_triangle (μ ν ξ : Measure 𝓧) [IsFiniteMeasure ν] :
    tvDist μ ξ ≤ tvDist μ ν + tvDist ν ξ := by
  by_cases h : etvDist μ ξ = ∞
  · simp [tvDist, h, add_nonneg]
  cases etvDist_ne_top_iff.1 h
  exact ENNReal.toReal_le_add (by simp [etvDist, *, VectorMeasure.etvDist_triangle]) (by simp) (by simp)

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
  rw [tvDist, etvDist_of_ge hμν, ENNReal.toReal_sub_of_le (hμν .univ) (by simp), Measure.real,
    Measure.real]

lemma tvDist_of_le [IsFiniteMeasure ν] (hμν : μ ≤ ν) :
    tvDist μ ν = ν.real Set.univ - μ.real Set.univ := by
  rw [tvDist_comm, tvDist_of_ge hμν]

lemma tvDist_le_add : tvDist μ ν ≤ μ.real Set.univ + ν.real Set.univ := by
  calc tvDist μ ν
  _ ≤ tvDist μ 0 + tvDist 0 ν := tvDist_triangle _ _ _
  _ = μ.real Set.univ + ν.real Set.univ := by simp

end TVDist

end MeasureTheory
