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
    hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := if_pos h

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
  intro h
  rw [hittingBtwn] at ht
  split at ht
  obtain ⟨s, hs⟩ := ‹∃ _, _›
  exact ht.not_ge (csInf_le ⟨_, fun _ h => h.1.1⟩ ⟨⟨ht₀, ht.le.trans (csInf_le_of_le ⟨_, fun _ h => h.1.1⟩ hs hs.1.2)⟩, h⟩)
  grind

lemma notMem_of_lt_hittingAfter [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingAfter f A t₀) : f t ∉ A := fun h ↦
  (ht.trans_eq (if_pos ⟨t, ht₀, h⟩)).not_ge (mod_cast csInf_le ⟨_, fun _ h ↦ h.1⟩ ⟨ht₀, h⟩)

lemma hittingBtwn_eq_end_iff [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ := by
  simp [hittingBtwn]

lemma hittingAfter_eq_top_iff [Preorder ι] [InfSet ι] :
    hittingAfter f A t₀ = ⊤ ↔ ∀ t, t₀ ≤ t → f t ∉ A := by
    open scoped Classical in
    have h12 : ∀ (f : ι → E) (A : Set E) (t₀ : ι), hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := by
        intro f A t₀
        exact rfl
    simp [h12]
lemma start_le_hittingBtwn_of_exists [ConditionallyCompleteLattice ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : t₀ ≤ hittingBtwn f A t₀ t₁ :=
  hittingBtwn_eq_sInf_of_exists h ▸ le_csInf h fun _ h ↦ h.1.1

lemma hittingBtwn_mem_Icc [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) : hittingBtwn f A t₀ t₁ ∈ Icc t₀ t₁ := by
  rw [hittingBtwn]
  split_ifs with g
  exacts [g.elim fun s q ↦ ⟨le_csInf g fun _ h ↦ h.1.1, csInf_le_of_le bddBelow_Icc.inter_of_left q q.1.2⟩, ⟨h, le_rfl⟩]

lemma hittingBtwn_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_eq_sInf_of_exists h ▸ (csInf_mem (s := Icc t₀ t₁ ∩ f ⁻¹' A) h).2

lemma hittingAfter_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t, t₀ ≤ t ∧ f t ∈ A) : f (hittingAfter f A t₀).untopA ∈ A := by
  simp [hittingAfter, h, (csInf_mem (s := {t | _}) h).2]

lemma hittingBtwn_mem_of_hittingBtwn_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingBtwn f A t₀ t₁ < t₁) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_mem (not_not.1 (h.ne <| if_neg ·))

lemma hittingAfter_mem_of_ne_top [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingAfter f A t₀ ≠ ⊤) : f (hittingAfter f A t₀).untopA ∈ A := by
  simp only [ne_eq, hittingAfter_eq_top_iff, not_forall, not_not] at h
  obtain ⟨t, ht, hA⟩ := h
  exact hittingAfter_mem ⟨t, ht, hA⟩

lemma hittingBtwn_le_of_mem [ConditionallyCompleteLinearOrder ι]
    (ht₀ : t₀ ≤ t) (hA : f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t :=
  not_lt.1 (notMem_of_lt_hittingBtwn ht₀ · hA)

@[simp]
lemma hittingBtwn_univ [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f univ t₀ t₁ = min t₀ t₁ := by
  rw [min_def]; split_ifs with h
  exacts [le_antisymm (hittingBtwn_le_of_mem le_rfl trivial) (hittingBtwn_mem_Icc h).1,
    hittingBtwn_of_lt (not_le.1 h)]

@[simp]
lemma hittingAfter_univ [ConditionallyCompleteLattice ι]
    (f : ι → E) (t₀ : ι) : hittingAfter f univ t₀ = t₀ := by
  simp [hittingAfter, Ici_def]
  use t₀

lemma hittingBtwn_le_iff_of_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (ht : t < t₁) : hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A :=
  ⟨fun h => have h' := h.trans_lt ht
    ⟨_, ⟨(hittingBtwn_mem_Icc (not_lt.1 (h'.ne ∘ hittingBtwn_of_lt))).1, h⟩,
      hittingBtwn_mem_of_hittingBtwn_lt h'⟩,
   fun ⟨_, hs, hA⟩ => (hittingBtwn_le_of_mem hs.1 hA).trans hs.2⟩

lemma hittingBtwn_lt_iff [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  refine ⟨fun h ↦ ?_, fun ⟨s, h, a⟩ ↦ (hittingBtwn_le_of_mem h.1 a).trans_lt h.2⟩
  rw [hittingBtwn] at h
  split at h
  grind [exists_lt_of_csInf_lt ‹_› h]
  grind

lemma hittingAfter_lt_iff [ConditionallyCompleteLinearOrder ι] :
    hittingAfter f A t₀ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  rw [hittingAfter]
  split
  norm_cast
  rw [csInf_lt_iff (by exact ⟨_, fun _ h => h.1⟩) ‹_›]
  all_goals aesop

lemma hittingBtwn_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ t₁ : ι) :
    Antitone (fun A ↦ hittingBtwn f A t₀ t₁) := fun A B h ↦ by
  dsimp [hittingBtwn]
  split_ifs with b a a
  · exact csInf_le_csInf ⟨_, fun _ y ↦ y.1.1⟩ a fun _ x ↦ ⟨x.1, h x.2⟩
  · exact b.elim fun _ x ↦ csInf_le_of_le ⟨_, fun _ y ↦ y.1.1⟩ x x.1.2
  · cases b (a.imp fun _ x ↦ ⟨x.1, h x.2⟩)
  · rfl

lemma hittingAfter_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ : ι) :
    Antitone (fun A ↦ hittingAfter f A t₀) := fun A B h ↦ by
  dsimp [hittingAfter]
  split_ifs with _ b
  exact WithTop.coe_mono (csInf_le_csInf ⟨t₀, fun _ h ↦ h.1⟩ b (by aesop))
  all_goals aesop

lemma hittingBtwn_end_monotone [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (A : Set E) (t₀ : ι) : Monotone (fun t₁ ↦ hittingBtwn f A t₀ t₁) :=
  fun a b h => not_lt.1 <| mt (hittingBtwn_lt_iff <| (hittingBtwn_set_antitone _ _ _ bot_le).trans <| by simpa).1
    fun ⟨_, hs, hA⟩ => notMem_of_lt_hittingBtwn hs.1 hs.2 hA

lemma hittingBtwn_eq_hittingBtwn_of_exists [ConditionallyCompleteLinearOrder ι] {t₂ : ι}
    (h : t₁ ≤ t₂) (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = hittingBtwn f A t₀ t₂ :=
  le_antisymm (hittingBtwn_end_monotone _ _ _ h) <| hittingBtwn_eq_sInf_of_exists hvisit ▸
    le_csInf hvisit fun _ h ↦ hittingBtwn_le_of_mem h.1.1 h.2

lemma hittingBtwn_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₁ : ι) :
    Monotone (fun t₀ ↦ hittingBtwn f A t₀ t₁) := by
  intro a b h
  simp [hittingBtwn]
  split_ifs with p
  · gcongr
    exact ⟨a, fun _ k => k.1.1⟩
  · let ⟨s, k⟩ := p
    exact csInf_le_of_le ⟨a, fun _ k => k.1.1⟩ k k.1.2
  · grind
  · rfl

lemma hittingAfter_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) :
    Monotone (fun t₀ ↦ hittingAfter f A t₀) := by
  intro a b h
  simp [hittingAfter]
  split_ifs with p q <;> simp
  exact csInf_le_csInf ⟨a, fun _ h ↦ h.1⟩ q fun _ ⟨u, v⟩ ↦ ⟨h.trans u, v⟩
  grind

end Inequalities

lemma hittingBtwn_bot_top [CompleteLattice ι] {f : ι → E} {A : Set E} :
    hittingBtwn f A ⊥ ⊤ = sInf (f ⁻¹' A) := by
  symm; simp +contextual [hittingBtwn]

open scoped Classical in
lemma hittingAfter_bot [Preorder ι] [OrderBot ι] [InfSet ι] {f : ι → E} {A : Set E} :
    hittingAfter f A ⊥ = if ∃ t, f t ∈ A then ↑(sInf (f ⁻¹' A)) else ⊤ := by
  simp [hittingAfter];rfl

section OrderBot

variable [ConditionallyCompleteLinearOrder ι] [OrderBot ι] [WellFoundedLT ι]
    {f : ι → E} {A : Set E} {t₁ t : ι}

lemma hittingBtwn_bot_le_iff (h : ∃ s ≤ t₁, f s ∈ A) :
    hittingBtwn f A ⊥ t₁ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨(⟨_,·,hittingBtwn_mem (by simpa)⟩),fun⟨_,a,b⟩=>(hittingBtwn_le_of_mem bot_le b).trans a⟩

lemma hittingAfter_bot_le_iff : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A := by
  rw [hittingAfter_bot]
  split_ifs with h
  · norm_cast
    exact ⟨fun x ↦ ⟨_, x, csInf_mem (s := f ⁻¹' A) h⟩, fun ⟨s, hs, hA⟩ ↦ hs.trans' (csInf_le (OrderBot.bddBelow _) hA)⟩
  · simp_all

end OrderBot

end Function
