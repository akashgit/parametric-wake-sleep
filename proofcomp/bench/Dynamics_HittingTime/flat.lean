/-
Copyright (c) 2026 David Ledvinka. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Kexing Ying, Rémy Degenne, David Ledvinka
-/
module

public import Mathlib.Order.ConditionallyCompleteLattice.Basic

/-!
# Hitting times of paths

Given a path `f : ι → E`, we define the "hitting after" and "hitting between" times of a set
and their basic API. These are typically used in the context of probability theory in one of
two ways:

* If `P : Measure (ι → E)` is a distribution on paths, then
  `P.map (fun f ↦ hittingAfter f A t₀)` is the distribution of its hitting time.
* If `X : Ω → ι → E` is a random path then `fun ω ↦ hittingAfter (X ω) A t₀`
  gives its random hitting time.

## Main definitions

* `Function.hittingAfter f A t₀`: the infimum of visits to `A` at or after `t₀`,
  or `⊤` if there are none.
* `Function.hittingBtwn f A t₀ t₁`: the infimum of visits to `A` in `[t₀, t₁]`,
  or `t₁` if there are none.

-/

@[expose] public section

open Set

namespace Function

variable {ι E F : Type*}

section Basic

variable [Preorder ι] [InfSet ι] {f : ι → E} {A : Set E} {t₀ t₁ : ι}

open scoped Classical in
/-- The infimum of times `t ∈ [t₀, t₁]` such that `f t ∈ A`, or `t₁` if there are none. -/
noncomputable def hittingBtwn (f : ι → E) (A : Set E) (t₀ t₁ : ι) : ι :=
  if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁

open scoped Classical in
/-- The infimum of times `t ≥ t₀` such that `f t ∈ A`, or `⊤` if there are none. -/
noncomputable def hittingAfter (f : ι → E) (A : Set E) (t₀ : ι) : WithTop ι :=
  if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤

@[simp]
lemma hittingBtwn_empty (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f ∅ t₀ t₁ = t₁ := by
    open scoped Classical in
    have h1 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    simp [h1]
@[simp]
lemma hittingAfter_empty (f : ι → E) (t₀ : ι) : hittingAfter f ∅ t₀ = ⊤ := by
    open scoped Classical in
    have h2 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
        intro f A t₀
        exact rfl
    simp [h2]
lemma hittingBtwn_eq_sInf_of_exists (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
    open scoped Classical in
    have h3 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    rw [h3, ite_eq_left h]
lemma hittingBtwn_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ t₁ : ι) :
    hittingBtwn (g ∘ f) A t₀ t₁ = hittingBtwn f (g ⁻¹' A) t₀ t₁ := rfl

lemma hittingAfter_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ : ι) :
    hittingAfter (g ∘ f) A t₀ = hittingAfter f (g ⁻¹' A) t₀ := rfl

end Basic

section Inequalities

variable {f : ι → E} {A : Set E} {t₀ t₁ t : ι}

lemma hittingBtwn_of_lt [Preorder ι] [InfSet ι]
    (h : t₁ < t₀) : hittingBtwn f A t₀ t₁ = t₁ := by
    open scoped Classical in
    have h6 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    simp [h6, Icc_eq_empty_of_lt h]
lemma notMem_of_lt_hittingBtwn [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingBtwn f A t₀ t₁) : f t ∉ A := by
    have h8 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
        intro f A t₀ t₁ t ht₀ ht₁ hA
        exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
    have h9 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
        intro _inst1 f A t₀ t₁
        open scoped Classical in
        have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h7]
        split_ifs with h
        · obtain ⟨s, hs, hA⟩ := h
          exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
        · exact le_rfl
    intro hA
    have ht₁ := ht.le.trans (h9 f A t₀ t₁)
    rw [h8 ht₀ ht₁ hA] at ht
    exact ht.not_ge (csInf_le bddBelow_Icc.inter_of_left ⟨⟨ht₀, ht₁⟩, hA⟩)
lemma notMem_of_lt_hittingAfter [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingAfter f A t₀) : f t ∉ A := by
    have h10 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
        intro f A t₀ t ht hA
        have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
            intro f A t₀ h
            open scoped Classical in
            have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                intro f A t₀
                exact rfl
            rw [h4, ite_eq_left h]
        exact h5 ⟨t, ht, hA⟩
    intro hA
    apply ht.not_ge
    rw [h10 ht₀ hA, WithTop.coe_le_coe]
    exact csInf_le ⟨t₀, fun _ hs ↦ hs.1⟩ ⟨ht₀, hA⟩
lemma hittingBtwn_eq_end_iff [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ := by
    open scoped Classical in
    have h11 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    classical
    rw [h11, ite_eq_right_iff]
lemma hittingAfter_eq_top_iff [Preorder ι] [InfSet ι] :
    hittingAfter f A t₀ = ⊤ ↔ ∀ t, t₀ ≤ t → f t ∉ A := by
    open scoped Classical in
    have h12 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
        intro f A t₀
        exact rfl
    simp [h12]
lemma start_le_hittingBtwn_of_exists [ConditionallyCompleteLattice ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : t₀ ≤ hittingBtwn f A t₀ t₁ := by
    have h19 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} [ConditionallyCompleteLattice ι] (h : t₀ ≤ t₁), t₀ ≤ hittingBtwn f A t₀ t₁ := by
        intro f A t₀ t₁ _inst1 h
        have h17 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
            intro f A t₀ t₁ t _inst1 ht₁ h
            open scoped Classical in
            have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                intro f A t₀ t₁
                exact rfl
            rw [h13]
            split_ifs with h'
            · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
            · exact ht₁
        exact h17 h fun _ hs _ ↦ hs.1
    obtain ⟨_, ht, _⟩ := h
    exact h19 (ht.1.trans ht.2)
lemma hittingBtwn_mem_Icc [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) : hittingBtwn f A t₀ t₁ ∈ Icc t₀ t₁ := by
    have h20 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
        intro _inst1 f A t₀ t₁
        open scoped Classical in
        have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h7]
        split_ifs with h
        · obtain ⟨s, hs, hA⟩ := h
          exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
        · exact le_rfl
    have h21 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} [ConditionallyCompleteLattice ι] (h : t₀ ≤ t₁), t₀ ≤ hittingBtwn f A t₀ t₁ := by
        intro f A t₀ t₁ _inst1 h
        have h17 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
            intro f A t₀ t₁ t _inst1 ht₁ h
            open scoped Classical in
            have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                intro f A t₀ t₁
                exact rfl
            rw [h13]
            split_ifs with h'
            · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
            · exact ht₁
        exact h17 h fun _ hs _ ↦ hs.1
    exact ⟨h21 h, h20 f A t₀ t₁⟩
lemma hittingBtwn_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : f (hittingBtwn f A t₀ t₁) ∈ A := by
    have h22 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
        intro f A t₀ t₁ t ht₀ ht₁ hA
        exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
    obtain ⟨⟨ht₀, ht₁⟩, hA⟩ := csInf_mem (s := Icc t₀ t₁ ∩ f ⁻¹' A) h
    rw [h22 ht₀ ht₁ hA]
    exact hA
lemma hittingAfter_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t, t₀ ≤ t ∧ f t ∈ A) : f (hittingAfter f A t₀).untopA ∈ A := by
    have h23 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
        intro f A t₀ t ht hA
        have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
            intro f A t₀ h
            open scoped Classical in
            have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                intro f A t₀
                exact rfl
            rw [h4, ite_eq_left h]
        exact h5 ⟨t, ht, hA⟩
    have hs := csInf_mem (s := {t | t₀ ≤ t ∧ f t ∈ A}) h
    rw [h23 hs.1 hs.2]
    exact hs.2
lemma hittingBtwn_mem_of_hittingBtwn_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingBtwn f A t₀ t₁ < t₁) : f (hittingBtwn f A t₀ t₁) ∈ A := by
    open scoped Classical in
    have h24 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    by_cases hvisit : ∃ s ∈ Icc t₀ t₁, f s ∈ A
    · exact hittingBtwn_mem hvisit
    · rw [h24, ite_eq_right hvisit] at h
      simp at h
lemma hittingAfter_mem_of_ne_top [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingAfter f A t₀ ≠ ⊤) : f (hittingAfter f A t₀).untopA ∈ A := by
  simp only [ne_eq, hittingAfter_eq_top_iff, not_forall, not_not] at h
  obtain ⟨t, ht, hA⟩ := h
  exact hittingAfter_mem ⟨t, ht, hA⟩

lemma hittingBtwn_le_of_mem [ConditionallyCompleteLinearOrder ι]
    (ht₀ : t₀ ≤ t) (hA : f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t := by
    have h26 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
        intro _inst1 f A t₀ t₁
        open scoped Classical in
        have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h7]
        split_ifs with h
        · obtain ⟨s, hs, hA⟩ := h
          exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
        · exact le_rfl
    have h27 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t := by
        intro f A t₀ t₁ t _inst1 ht₀ ht₁ hA
        have h25 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
            intro f A t₀ t₁ t ht₀ ht₁ hA
            exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
        rw [h25 ht₀ ht₁ hA]
        exact csInf_le bddBelow_Icc.inter_of_left ⟨⟨ht₀, ht₁⟩, hA⟩
    rcases le_total t t₁ with ht₁ | ht₁
    · exact h27 ht₀ ht₁ hA
    · exact (h26 f A t₀ t₁).trans ht₁
@[simp]
lemma hittingBtwn_univ [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f univ t₀ t₁ = min t₀ t₁ := by
    have h38 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} [ConditionallyCompleteLattice ι] (h : t₁ ≤ t₀), hittingBtwn f A t₀ t₁ = t₁ := by
        intro f A t₀ t₁ _inst1 h
        have h15 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
            intro _inst1 f A t₀ t₁
            open scoped Classical in
            have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                intro f A t₀ t₁
                exact rfl
            rw [h7]
            split_ifs with h
            · obtain ⟨s, hs, hA⟩ := h
              exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
            · exact le_rfl
        have h16 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
            intro f A t₀ t₁ t _inst1 ht₁ h
            open scoped Classical in
            have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                intro f A t₀ t₁
                exact rfl
            rw [h13]
            split_ifs with h'
            · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
            · exact ht₁
        exact le_antisymm (h15 f A t₀ t₁) (h16 le_rfl fun _ hs _ ↦ h.trans hs.1)
    have h39 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} [ConditionallyCompleteLattice ι] (h : t₀ ≤ t₁) (hA : f t₀ ∈ A), hittingBtwn f A t₀ t₁ = t₀ := by
        intro f A t₀ t₁ _inst1 h hA
        have h34 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} [ConditionallyCompleteLattice ι] (h : t₀ ≤ t₁), t₀ ≤ hittingBtwn f A t₀ t₁ := by
            intro f A t₀ t₁ _inst1 h
            have h17 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
                intro f A t₀ t₁ t _inst1 ht₁ h
                open scoped Classical in
                have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                    intro f A t₀ t₁
                    exact rfl
                rw [h13]
                split_ifs with h'
                · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
                · exact ht₁
            exact h17 h fun _ hs _ ↦ hs.1
        have h35 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t := by
            intro f A t₀ t₁ t _inst1 ht₀ ht₁ hA
            have h25 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
                intro f A t₀ t₁ t ht₀ ht₁ hA
                exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
            rw [h25 ht₀ ht₁ hA]
            exact csInf_le bddBelow_Icc.inter_of_left ⟨⟨ht₀, ht₁⟩, hA⟩
        exact le_antisymm (h35 le_rfl h hA) (h34 h)
    rcases le_total t₀ t₁ with h | h
    · rw [h39 h (mem_univ _), min_eq_left h]
    · rw [h38 h, min_eq_right h]
@[simp]
lemma hittingAfter_univ [ConditionallyCompleteLattice ι]
    (f : ι → E) (t₀ : ι) : hittingAfter f univ t₀ = t₀ := by
    have h40 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} [ConditionallyCompleteLattice ι] (h : f t₀ ∈ A), hittingAfter f A t₀ = t₀ := by
        intro f A t₀ _inst1 h
        have h36 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ : ι), t₀ ≤ hittingAfter f A t₀ := by
            intro _inst1 f A t₀
            have h18 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} [ConditionallyCompleteLattice ι] {t : WithTop ι} (h : ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s), t ≤ hittingAfter f A t₀ := by
                intro f A t₀ _inst1 t h
                open scoped Classical in
                have h14 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                    intro f A t₀
                    exact rfl
                rw [h14]
                split_ifs with h'
                · exact WithTop.le_coe_csInf h' fun s hs ↦ h s hs.1 hs.2
                · exact le_top
            exact h18 fun _ ht _ ↦ WithTop.coe_le_coe.mpr ht
        have h37 : ∀ {f : ι → E} {A : Set E} {t₀ t : ι} [ConditionallyCompleteLattice ι] (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ ≤ t := by
            intro f A t₀ t _inst1 ht hA
            have h28 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                intro f A t₀ t ht hA
                have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                    intro f A t₀ h
                    open scoped Classical in
                    have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                        intro f A t₀
                        exact rfl
                    rw [h4, ite_eq_left h]
                exact h5 ⟨t, ht, hA⟩
            rw [h28 ht hA, WithTop.coe_le_coe]
            exact csInf_le ⟨t₀, fun _ hs ↦ hs.1⟩ ⟨ht, hA⟩
        exact le_antisymm (h37 le_rfl h) (h36 f A t₀)
    exact h40 (mem_univ _)
lemma hittingBtwn_le_iff_of_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (ht : t < t₁) : hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A := by
    open scoped Classical in
    have h44 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    have h45 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι] (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A := by
        intro f A t₀ t₁ t _inst1 _inst2 hvisit
        constructor
        · intro h
          exact ⟨_, ⟨start_le_hittingBtwn_of_exists hvisit, h⟩, hittingBtwn_mem hvisit⟩
        · rintro ⟨s, ⟨hs₀, hst⟩, hA⟩
          exact (hittingBtwn_le_of_mem hs₀ hA).trans hst
    by_cases hvisit : ∃ s ∈ Icc t₀ t₁, f s ∈ A
    · exact h45 hvisit
    · simp only [h44, ite_eq_right hvisit, not_le.mpr ht, false_iff]
      rintro ⟨s, hs, hA⟩
      exact hvisit ⟨s, ⟨hs.1, hs.2.trans ht.le⟩, hA⟩
lemma hittingBtwn_lt_iff [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
    have h46 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι], t ≤ hittingBtwn f A t₀ t₁ ↔ t ≤ t₁ ∧ ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s := by
        intro f A t₀ t₁ t _inst1
        have h29 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
            intro _inst1 f A t₀ t₁
            open scoped Classical in
            have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                intro f A t₀ t₁
                exact rfl
            rw [h7]
            split_ifs with h
            · obtain ⟨s, hs, hA⟩ := h
              exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
            · exact le_rfl
        have h30 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
            intro f A t₀ t₁ t _inst1 ht₁ h
            open scoped Classical in
            have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
                intro f A t₀ t₁
                exact rfl
            rw [h13]
            split_ifs with h'
            · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
            · exact ht₁
        have h31 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t := by
            intro f A t₀ t₁ t _inst1 ht₀ ht₁ hA
            have h25 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
                intro f A t₀ t₁ t ht₀ ht₁ hA
                exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
            rw [h25 ht₀ ht₁ hA]
            exact csInf_le bddBelow_Icc.inter_of_left ⟨⟨ht₀, ht₁⟩, hA⟩
        refine ⟨?_, fun h ↦ h30 h.1 h.2⟩
        intro h
        refine ⟨h.trans (h29 f A t₀ t₁), ?_⟩
        intro s hs hA
        exact h.trans (h31 hs.1 hs.2 hA)
    rw [lt_iff_not_ge, h46, and_iff_right ht]
    grind
lemma hittingAfter_lt_iff [ConditionallyCompleteLinearOrder ι] :
    hittingAfter f A t₀ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
    have h47 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} [ConditionallyCompleteLattice ι] {t : WithTop ι}, t ≤ hittingAfter f A t₀ ↔ ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s := by
        intro f A t₀ _inst1 t
        have h32 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} [ConditionallyCompleteLattice ι] {t : WithTop ι} (h : ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s), t ≤ hittingAfter f A t₀ := by
            intro f A t₀ _inst1 t h
            open scoped Classical in
            have h14 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                intro f A t₀
                exact rfl
            rw [h14]
            split_ifs with h'
            · exact WithTop.le_coe_csInf h' fun s hs ↦ h s hs.1 hs.2
            · exact le_top
        have h33 : ∀ {f : ι → E} {A : Set E} {t₀ t : ι} [ConditionallyCompleteLattice ι] (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ ≤ t := by
            intro f A t₀ t _inst1 ht hA
            have h28 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                intro f A t₀ t ht hA
                have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                    intro f A t₀ h
                    open scoped Classical in
                    have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                        intro f A t₀
                        exact rfl
                    rw [h4, ite_eq_left h]
                exact h5 ⟨t, ht, hA⟩
            rw [h28 ht hA, WithTop.coe_le_coe]
            exact csInf_le ⟨t₀, fun _ hs ↦ hs.1⟩ ⟨ht, hA⟩
        exact ⟨fun h _ hs hA ↦ h.trans (h33 hs hA), h32⟩
    rw [lt_iff_not_ge, h47]
    simp only [not_forall, not_le, exists_prop, WithTop.coe_lt_coe, mem_Ico]
    grind
lemma hittingBtwn_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ t₁ : ι) :
    Antitone (fun A ↦ hittingBtwn f A t₀ t₁) := by
    have h48 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
        intro _inst1 f A t₀ t₁
        open scoped Classical in
        have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h7]
        split_ifs with h
        · obtain ⟨s, hs, hA⟩ := h
          exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
        · exact le_rfl
    have h49 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
        intro f A t₀ t₁ t _inst1 ht₁ h
        open scoped Classical in
        have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h13]
        split_ifs with h'
        · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
        · exact ht₁
    have h50 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t := by
        intro f A t₀ t₁ t _inst1 ht₀ ht₁ hA
        have h25 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
            intro f A t₀ t₁ t ht₀ ht₁ hA
            exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
        rw [h25 ht₀ ht₁ hA]
        exact csInf_le bddBelow_Icc.inter_of_left ⟨⟨ht₀, ht₁⟩, hA⟩
    intro A B hAB
    apply h49 (h48 f B t₀ t₁)
    exact fun _ ht hA ↦ h50 ht.1 ht.2 (hAB hA)
lemma hittingAfter_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ : ι) :
    Antitone (fun A ↦ hittingAfter f A t₀) := by
    have h51 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} [ConditionallyCompleteLattice ι] {t : WithTop ι} (h : ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s), t ≤ hittingAfter f A t₀ := by
        intro f A t₀ _inst1 t h
        open scoped Classical in
        have h14 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
            intro f A t₀
            exact rfl
        rw [h14]
        split_ifs with h'
        · exact WithTop.le_coe_csInf h' fun s hs ↦ h s hs.1 hs.2
        · exact le_top
    have h52 : ∀ {f : ι → E} {A : Set E} {t₀ t : ι} [ConditionallyCompleteLattice ι] (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ ≤ t := by
        intro f A t₀ t _inst1 ht hA
        have h28 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
            intro f A t₀ t ht hA
            have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                intro f A t₀ h
                open scoped Classical in
                have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                    intro f A t₀
                    exact rfl
                rw [h4, ite_eq_left h]
            exact h5 ⟨t, ht, hA⟩
        rw [h28 ht hA, WithTop.coe_le_coe]
        exact csInf_le ⟨t₀, fun _ hs ↦ hs.1⟩ ⟨ht, hA⟩
    intro A B hAB
    exact h51 fun _ ht hA ↦ h52 ht (hAB hA)
lemma hittingBtwn_end_monotone [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (A : Set E) (t₀ : ι) : Monotone (fun t₁ ↦ hittingBtwn f A t₀ t₁) := by
    have h53 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
        intro _inst1 f A t₀ t₁
        open scoped Classical in
        have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h7]
        split_ifs with h
        · obtain ⟨s, hs, hA⟩ := h
          exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
        · exact le_rfl
    have h54 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
        intro f A t₀ t₁ t _inst1 ht₁ h
        open scoped Classical in
        have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h13]
        split_ifs with h'
        · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
        · exact ht₁
    intro t₁ t₂ h
    refine h54 ((h53 f A t₀ t₁).trans h) ?_
    rintro s ⟨hs, _⟩ hA
    exact hittingBtwn_le_of_mem hs hA
lemma hittingBtwn_eq_hittingBtwn_of_exists [ConditionallyCompleteLinearOrder ι] {t₂ : ι}
    (h : t₁ ≤ t₂) (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = hittingBtwn f A t₀ t₂ := by
  refine le_antisymm (hittingBtwn_end_monotone f A t₀ h) ?_
  rw [hittingBtwn_eq_sInf_of_exists hvisit]
  refine le_csInf hvisit fun s ⟨⟨hs, _⟩, hA⟩ ↦ ?_
  exact hittingBtwn_le_of_mem hs hA

lemma hittingBtwn_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₁ : ι) :
    Monotone (fun t₀ ↦ hittingBtwn f A t₀ t₁) := by
    have h55 : ∀ [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ ≤ t₁ := by
        intro _inst1 f A t₀ t₁
        open scoped Classical in
        have h7 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h7]
        split_ifs with h
        · obtain ⟨s, hs, hA⟩ := h
          exact (csInf_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩).trans hs.2
        · exact le_rfl
    have h56 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s), t ≤ hittingBtwn f A t₀ t₁ := by
        intro f A t₀ t₁ t _inst1 ht₁ h
        open scoped Classical in
        have h13 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
            intro f A t₀ t₁
            exact rfl
        rw [h13]
        split_ifs with h'
        · exact le_csInf h' fun s hs ↦ h s hs.1 hs.2
        · exact ht₁
    have h57 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLattice ι] (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t := by
        intro f A t₀ t₁ t _inst1 ht₀ ht₁ hA
        have h25 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ : ι} {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A), hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := by
            intro f A t₀ t₁ t ht₀ ht₁ hA
            exact hittingBtwn_eq_sInf_of_exists ⟨t, ⟨ht₀, ht₁⟩, hA⟩
        rw [h25 ht₀ ht₁ hA]
        exact csInf_le bddBelow_Icc.inter_of_left ⟨⟨ht₀, ht₁⟩, hA⟩
    intro t₀ t₀' h
    apply h56 (h55 f A t₀ t₁)
    exact fun _ ht hA ↦ h57 (h.trans ht.1) ht.2 hA
lemma hittingAfter_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) :
    Monotone (fun t₀ ↦ hittingAfter f A t₀) := by
    have h58 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} [ConditionallyCompleteLattice ι] {t : WithTop ι} (h : ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s), t ≤ hittingAfter f A t₀ := by
        intro f A t₀ _inst1 t h
        open scoped Classical in
        have h14 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
            intro f A t₀
            exact rfl
        rw [h14]
        split_ifs with h'
        · exact WithTop.le_coe_csInf h' fun s hs ↦ h s hs.1 hs.2
        · exact le_top
    have h59 : ∀ {f : ι → E} {A : Set E} {t₀ t : ι} [ConditionallyCompleteLattice ι] (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ ≤ t := by
        intro f A t₀ t _inst1 ht hA
        have h28 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
            intro f A t₀ t ht hA
            have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                intro f A t₀ h
                open scoped Classical in
                have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                    intro f A t₀
                    exact rfl
                rw [h4, ite_eq_left h]
            exact h5 ⟨t, ht, hA⟩
        rw [h28 ht hA, WithTop.coe_le_coe]
        exact csInf_le ⟨t₀, fun _ hs ↦ hs.1⟩ ⟨ht, hA⟩
    intro t₀ t₀' h
    exact h58 fun _ ht hA ↦ h59 (h.trans ht) hA
end Inequalities

lemma hittingBtwn_bot_top [CompleteLattice ι] {f : ι → E} {A : Set E} :
    hittingBtwn f A ⊥ ⊤ = sInf (f ⁻¹' A) := by
    open scoped Classical in
    have h60 : ∀ (f : ι → E) (A : Set E) (t₀ t₁ : ι), hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := by
        intro f A t₀ t₁
        exact rfl
    simp only [h60, Icc_bot, Iic_top, univ_inter, mem_univ, true_and]
    split_ifs with h
    · rfl
    · have hA : f ⁻¹' A = ∅ := by ext t; simp_all
      simp [hA]
open scoped Classical in
lemma hittingAfter_bot [Preorder ι] [OrderBot ι] [InfSet ι] {f : ι → E} {A : Set E} :
    hittingAfter f A ⊥ = if ∃ t, f t ∈ A then ↑(sInf (f ⁻¹' A)) else ⊤ := by
    have h61 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
        intro f A t₀
        exact rfl
    simp [h61]
    congr
section OrderBot

variable [ConditionallyCompleteLinearOrder ι] [OrderBot ι] [WellFoundedLT ι]
    {f : ι → E} {A : Set E} {t₁ t : ι}

lemma hittingBtwn_bot_le_iff (h : ∃ s ≤ t₁, f s ∈ A) :
    hittingBtwn f A ⊥ t₁ ≤ t ↔ ∃ s ≤ t, f s ∈ A := by
    have h62 : ∀ {f : ι → E} {A : Set E} {t₀ t₁ t : ι} [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι] (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A), hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A := by
        intro f A t₀ t₁ t _inst1 _inst2 hvisit
        constructor
        · intro h
          exact ⟨_, ⟨start_le_hittingBtwn_of_exists hvisit, h⟩, hittingBtwn_mem hvisit⟩
        · rintro ⟨s, ⟨hs₀, hst⟩, hA⟩
          exact (hittingBtwn_le_of_mem hs₀ hA).trans hst
    simp [h62, h]
lemma hittingAfter_bot_le_iff : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A := by
    have h63 : ∀ {f : ι → E} {A : Set E} {t₀ t : ι} [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι], hittingAfter f A t₀ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A := by
        intro f A t₀ t _inst1 _inst2
        open scoped Classical in
        have h41 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
            intro f A t₀
            exact rfl
        have h42 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
            intro f A t₀ t ht hA
            have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                intro f A t₀ h
                open scoped Classical in
                have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                    intro f A t₀
                    exact rfl
                rw [h4, ite_eq_left h]
            exact h5 ⟨t, ht, hA⟩
        have h43 : ∀ {f : ι → E} {A : Set E} {t₀ t : ι} [ConditionallyCompleteLattice ι] (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ ≤ t := by
            intro f A t₀ t _inst1 ht hA
            have h28 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                intro f A t₀ t ht hA
                have h5 : ∀ {f : ι → E} {A : Set E} {t₀ : ι} (h : ∃ t, t₀ ≤ t ∧ f t ∈ A), hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := by
                    intro f A t₀ h
                    open scoped Classical in
                    have h4 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
                        intro f A t₀
                        exact rfl
                    rw [h4, ite_eq_left h]
                exact h5 ⟨t, ht, hA⟩
            rw [h28 ht hA, WithTop.coe_le_coe]
            exact csInf_le ⟨t₀, fun _ hs ↦ hs.1⟩ ⟨ht, hA⟩
        constructor
        · intro h
          by_cases hvisit : ∃ s, t₀ ≤ s ∧ f s ∈ A
          · have hs := csInf_mem (s := {s | t₀ ≤ s ∧ f s ∈ A}) hvisit
            rw [h42 hs.1 hs.2, WithTop.coe_le_coe] at h
            exact ⟨_, ⟨hs.1, h⟩, hs.2⟩
          · simp [h41, hvisit] at h
        · rintro ⟨s, ⟨hs₀, hst⟩, hsA⟩
          exact (h43 hs₀ hsA).trans (WithTop.coe_le_coe.mpr hst)
    simp [h63]
end OrderBot

end Function
