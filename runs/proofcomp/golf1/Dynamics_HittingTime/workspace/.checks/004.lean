module

public import Mathlib.Order.ConditionallyCompleteLattice.Basic

@[expose] public section

open Set
open scoped Classical

namespace Function

variable {ι E F : Type*}

section

variable [Preorder ι] [InfSet ι] {f : ι → E} {A : Set E} {t₀ t₁ : ι}

noncomputable def hittingBtwn (f : ι → E) (A : Set E) (t₀ t₁ : ι) : ι :=
  if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁

noncomputable def hittingAfter (f : ι → E) (A : Set E) (t₀ : ι) : WithTop ι :=
  if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤

lemma hittingBtwn_def (f : ι → E) (A : Set E) (t₀ t₁ : ι) :
    hittingBtwn f A t₀ t₁ = if ∃ t ∈ Icc t₀ t₁, f t ∈ A then
      sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁ := rfl

lemma hittingAfter_def (f : ι → E) (A : Set E) (t₀ : ι) :
    hittingAfter f A t₀ = if ∃ t, t₀ ≤ t ∧ f t ∈ A then
      ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤ := rfl

@[simp]
lemma hittingBtwn_empty (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f ∅ t₀ t₁ = t₁ :=
  if_neg (by simp)

@[simp]
lemma hittingAfter_empty (f : ι → E) (t₀ : ι) : hittingAfter f ∅ t₀ = ⊤ :=
  if_neg (by simp)

lemma hittingBtwn_eq_sInf_of_exists (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := if_pos h

lemma hittingAfter_eq_sInf_of_exists (h : ∃ t, t₀ ≤ t ∧ f t ∈ A) :
    hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := if_pos h

lemma hittingBtwn_eq_sInf_of_mem {t : ι} (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A) :
    hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := if_pos ⟨t, ⟨ht₀, ht₁⟩, hA⟩

lemma hittingAfter_eq_sInf_of_mem {t : ι} (ht : t₀ ≤ t) (hA : f t ∈ A) :
    hittingAfter f A t₀ = (sInf {t | t₀ ≤ t ∧ f t ∈ A} : ι) := if_pos ⟨t, ht, hA⟩

lemma hittingBtwn_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ t₁ : ι) :
    hittingBtwn (g ∘ f) A t₀ t₁ = hittingBtwn f (g ⁻¹' A) t₀ t₁ := rfl

lemma hittingAfter_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ : ι) :
    hittingAfter (g ∘ f) A t₀ = hittingAfter f (g ⁻¹' A) t₀ := rfl

end

section

variable {f : ι → E} {A : Set E} {t₀ t₁ t : ι}

lemma hittingBtwn_of_lt [Preorder ι] [InfSet ι]
    (h : t₁ < t₀) : hittingBtwn f A t₀ t₁ = t₁ :=
  if_neg (by simp [Icc_eq_empty_of_lt h])

lemma le_hittingBtwn_iff [ConditionallyCompleteLattice ι] :
    t ≤ hittingBtwn f A t₀ t₁ ↔ t ≤ t₁ ∧ ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s := by
  rw [hittingBtwn]
  split_ifs with h
  · obtain ⟨s, hs, hA⟩ := h
    exact (le_csInf_iff bddBelow_Icc.inter_of_left ⟨s, hs, hA⟩).trans
      ⟨fun H ↦ ⟨(H s ⟨hs, hA⟩).trans hs.2, fun s hs hA ↦ H s ⟨hs, hA⟩⟩, fun H s hs ↦ H.2 s hs.1 hs.2⟩
  · grind

lemma hittingBtwn_le [ConditionallyCompleteLattice ι]
    (f : ι → E) (A : Set E) (t₀ t₁ : ι) : hittingBtwn f A t₀ t₁ ≤ t₁ :=
  (le_hittingBtwn_iff.1 le_rfl).1

lemma hittingBtwn_le_of_mem' [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht₁ : t ≤ t₁) (hA : f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t :=
  (le_hittingBtwn_iff.1 le_rfl).2 t ⟨ht₀, ht₁⟩ hA

lemma notMem_of_lt_hittingBtwn [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingBtwn f A t₀ t₁) : f t ∉ A :=
  fun hA ↦ ht.not_ge (hittingBtwn_le_of_mem' ht₀ (le_hittingBtwn_iff.1 ht.le).1 hA)

lemma le_hittingBtwn [ConditionallyCompleteLattice ι]
    (ht₁ : t ≤ t₁) (h : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s) : t ≤ hittingBtwn f A t₀ t₁ :=
  le_hittingBtwn_iff.2 ⟨ht₁, h⟩

lemma le_hittingAfter [ConditionallyCompleteLattice ι]
    {t : WithTop ι} (h : ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s) :
    t ≤ hittingAfter f A t₀ := by
  rw [hittingAfter]
  split_ifs with h'
  exacts [WithTop.le_coe_csInf h' fun s hs ↦ h s hs.1 hs.2, le_top]

lemma hittingAfter_le_of_mem [ConditionallyCompleteLattice ι]
    (ht : t₀ ≤ t) (hA : f t ∈ A) : hittingAfter f A t₀ ≤ t := by
  rw [hittingAfter_eq_sInf_of_mem ht hA, WithTop.coe_le_coe]
  exact csInf_le ⟨t₀, fun _ h ↦ h.1⟩ ⟨ht, hA⟩

lemma notMem_of_lt_hittingAfter [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingAfter f A t₀) : f t ∉ A :=
  fun hA ↦ ht.not_ge (hittingAfter_le_of_mem ht₀ hA)

lemma hittingBtwn_eq_end_iff [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ :=
  ite_eq_right_iff

lemma hittingAfter_eq_top_iff [Preorder ι] [InfSet ι] :
    hittingAfter f A t₀ = ⊤ ↔ ∀ t, t₀ ≤ t → f t ∉ A := by
  simp [hittingAfter]

lemma hittingBtwn_of_le [ConditionallyCompleteLattice ι]
    (h : t₁ ≤ t₀) : hittingBtwn f A t₀ t₁ = t₁ :=
  (hittingBtwn_le f A t₀ t₁).antisymm (le_hittingBtwn le_rfl fun _ hs _ ↦ h.trans hs.1)

lemma start_le_hittingBtwn [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) : t₀ ≤ hittingBtwn f A t₀ t₁ :=
  le_hittingBtwn h fun _ hs _ ↦ hs.1

lemma start_le_hittingAfter [ConditionallyCompleteLattice ι]
    (f : ι → E) (A : Set E) (t₀ : ι) : t₀ ≤ hittingAfter f A t₀ :=
  le_hittingAfter fun _ ht _ ↦ mod_cast ht

lemma start_le_hittingBtwn_of_exists [ConditionallyCompleteLattice ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : t₀ ≤ hittingBtwn f A t₀ t₁ :=
  let ⟨_, h, _⟩ := h; start_le_hittingBtwn (h.1.trans h.2)

lemma hittingBtwn_mem_Icc [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) : hittingBtwn f A t₀ t₁ ∈ Icc t₀ t₁ :=
  ⟨start_le_hittingBtwn h, hittingBtwn_le f A t₀ t₁⟩

lemma hittingBtwn_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_eq_sInf_of_exists h ▸ (csInf_mem (s := _ ∩ _) h).2

lemma hittingAfter_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t, t₀ ≤ t ∧ f t ∈ A) : f (hittingAfter f A t₀).untopA ∈ A :=
  hittingAfter_eq_sInf_of_exists h ▸ (csInf_mem (s := {t | _}) h).2

lemma hittingBtwn_mem_of_hittingBtwn_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingBtwn f A t₀ t₁ < t₁) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_mem (not_not.1 fun hv ↦ h.ne (if_neg hv))

lemma hittingAfter_mem_of_ne_top [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingAfter f A t₀ ≠ ⊤) : f (hittingAfter f A t₀).untopA ∈ A :=
  hittingAfter_mem (not_not.1 fun hv ↦ h (if_neg hv))

lemma hittingBtwn_le_of_mem [ConditionallyCompleteLinearOrder ι]
    (ht₀ : t₀ ≤ t) (hA : f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t :=
  (le_total t t₁).elim (hittingBtwn_le_of_mem' ht₀ · hA) (hittingBtwn_le f A t₀ t₁).trans

lemma le_hittingAfter_iff [ConditionallyCompleteLattice ι] {t : WithTop ι} :
    t ≤ hittingAfter f A t₀ ↔ ∀ s, t₀ ≤ s → f s ∈ A → t ≤ s :=
  ⟨fun h _ hs hA ↦ h.trans (hittingAfter_le_of_mem hs hA), le_hittingAfter⟩

lemma hittingBtwn_eq_start [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) (hA : f t₀ ∈ A) : hittingBtwn f A t₀ t₁ = t₀ :=
  (hittingBtwn_le_of_mem' le_rfl h hA).antisymm (start_le_hittingBtwn h)

lemma hittingAfter_eq_start [ConditionallyCompleteLattice ι]
    (h : f t₀ ∈ A) : hittingAfter f A t₀ = t₀ :=
  (hittingAfter_le_of_mem le_rfl h).antisymm (start_le_hittingAfter f A t₀)

@[simp]
lemma hittingBtwn_univ [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f univ t₀ t₁ = min t₀ t₁ := by
  rcases le_total t₀ t₁ with h | h
  · rw [hittingBtwn_eq_start h (mem_univ _), min_eq_left h]
  · rw [hittingBtwn_of_le h, min_eq_right h]

@[simp]
lemma hittingAfter_univ [ConditionallyCompleteLattice ι]
    (f : ι → E) (t₀ : ι) : hittingAfter f univ t₀ = t₀ :=
  hittingAfter_eq_start trivial

lemma hittingBtwn_le_iff_of_exists [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A :=
  ⟨fun h ↦ ⟨_, ⟨start_le_hittingBtwn_of_exists hvisit, h⟩, hittingBtwn_mem hvisit⟩,
    fun ⟨_, h, hA⟩ ↦ (hittingBtwn_le_of_mem h.1 hA).trans h.2⟩

lemma hittingAfter_le_iff [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι] :
    hittingAfter f A t₀ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A := by
  refine ⟨fun h ↦ ?_, fun ⟨_, h, hA⟩ ↦ (hittingAfter_le_of_mem h.1 hA).trans (mod_cast h.2)⟩
  by_cases hv : ∃ s, t₀ ≤ s ∧ f s ∈ A
  · rw [hittingAfter_eq_sInf_of_exists hv] at h
    have := csInf_mem (s := {t | _}) hv
    exact ⟨_, ⟨this.1, mod_cast h⟩, this.2⟩
  · simp [hittingAfter, hv] at h

lemma hittingBtwn_le_iff_of_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (ht : t < t₁) : hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A :=
  ⟨fun h ↦ (hittingBtwn_le_iff_of_exists (not_not.1 fun hv ↦ (h.trans_lt ht).ne (if_neg hv))).1 h,
    fun ⟨_, h, hA⟩ ↦ (hittingBtwn_le_of_mem h.1 hA).trans h.2⟩

lemma hittingBtwn_lt_iff [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  rw [lt_iff_not_ge, le_hittingBtwn_iff]
  grind

lemma hittingAfter_lt_iff [ConditionallyCompleteLinearOrder ι] :
    hittingAfter f A t₀ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  rw [lt_iff_not_ge, le_hittingAfter_iff]
  simp
  grind

lemma hittingBtwn_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ t₁ : ι) :
    Antitone (fun A ↦ hittingBtwn f A t₀ t₁) :=
  fun _ B hAB ↦ le_hittingBtwn (hittingBtwn_le f B t₀ t₁) fun _ ht hA ↦
    hittingBtwn_le_of_mem' ht.1 ht.2 (hAB hA)

lemma hittingAfter_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ : ι) :
    Antitone (fun A ↦ hittingAfter f A t₀) :=
  fun _ _ hAB ↦ le_hittingAfter fun _ ht hA ↦ hittingAfter_le_of_mem ht (hAB hA)

lemma hittingBtwn_end_monotone [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (A : Set E) (t₀ : ι) : Monotone (fun t₁ ↦ hittingBtwn f A t₀ t₁) :=
  fun t₁ _ h ↦ le_hittingBtwn ((hittingBtwn_le f A t₀ t₁).trans h) fun _ hs hA ↦
    hittingBtwn_le_of_mem hs.1 hA

lemma hittingBtwn_eq_hittingBtwn_of_exists [ConditionallyCompleteLinearOrder ι] {t₂ : ι}
    (h : t₁ ≤ t₂) (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = hittingBtwn f A t₀ t₂ :=
  le_antisymm (hittingBtwn_end_monotone f A t₀ h) (hittingBtwn_eq_sInf_of_exists hvisit ▸
    le_csInf hvisit fun _ hs ↦ hittingBtwn_le_of_mem hs.1.1 hs.2)

lemma hittingBtwn_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₁ : ι) :
    Monotone (fun t₀ ↦ hittingBtwn f A t₀ t₁) :=
  fun t₀ _ h ↦ le_hittingBtwn (hittingBtwn_le f A t₀ t₁) fun _ ht hA ↦
    hittingBtwn_le_of_mem' (h.trans ht.1) ht.2 hA

lemma hittingAfter_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) :
    Monotone (fun t₀ ↦ hittingAfter f A t₀) :=
  fun _ _ h ↦ le_hittingAfter fun _ ht hA ↦ hittingAfter_le_of_mem (h.trans ht) hA

end

lemma hittingBtwn_bot_top [CompleteLattice ι] {f : ι → E} {A : Set E} :
    hittingBtwn f A ⊥ ⊤ = sInf (f ⁻¹' A) :=
  eq_of_forall_le_iff fun _ ↦ by simp [le_hittingBtwn_iff]

lemma hittingAfter_bot [Preorder ι] [OrderBot ι] [InfSet ι] {f : ι → E} {A : Set E} :
    hittingAfter f A ⊥ = if ∃ t, f t ∈ A then ↑(sInf (f ⁻¹' A)) else ⊤ := by
  simp [hittingAfter]
  rfl

section

variable [ConditionallyCompleteLinearOrder ι] [OrderBot ι] [WellFoundedLT ι]
    {f : ι → E} {A : Set E} {t₁ t : ι}

lemma hittingBtwn_bot_le_iff (h : ∃ s ≤ t₁, f s ∈ A) :
    hittingBtwn f A ⊥ t₁ ≤ t ↔ ∃ s ≤ t, f s ∈ A := by
  simp [hittingBtwn_le_iff_of_exists, h]

lemma hittingAfter_bot_le_iff : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A := by
  simp [hittingAfter_le_iff]

end

end Function
