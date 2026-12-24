module

public import Mathlib.Order.ConditionallyCompleteLattice.Basic

@[expose] public section

open Set

namespace Function

variable {ι E F : Type*}

section

variable [Preorder ι] [InfSet ι] {f : ι → E} {A : Set E} {t₀ t₁ : ι}

open scoped Classical in
noncomputable def hittingBtwn (f : ι → E) (A : Set E) (t₀ t₁ : ι) : ι :=
  if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁

open scoped Classical in
noncomputable def hittingAfter (f : ι → E) (A : Set E) (t₀ : ι) : WithTop ι :=
  if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤

@[simp]
lemma hittingBtwn_empty (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f ∅ t₀ t₁ = t₁ := by
  simp [hittingBtwn]

@[simp]
lemma hittingAfter_empty (f : ι → E) (t₀ : ι) : hittingAfter f ∅ t₀ = ⊤ := by
  simp [hittingAfter]

lemma hittingBtwn_eq_sInf_of_exists (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := if_pos h

lemma hittingBtwn_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ t₁ : ι) :
    hittingBtwn (g ∘ f) A t₀ t₁ = hittingBtwn f (g ⁻¹' A) t₀ t₁ := rfl

lemma hittingAfter_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ : ι) :
    hittingAfter (g ∘ f) A t₀ = hittingAfter f (g ⁻¹' A) t₀ := rfl

end

section

variable {f : ι → E} {A : Set E} {t₀ t₁ t : ι}

lemma hittingBtwn_of_lt [Preorder ι] [InfSet ι]
    (h : t₁ < t₀) : hittingBtwn f A t₀ t₁ = t₁ := by
  simp [hittingBtwn, Icc_eq_empty_of_lt h]

lemma hB [ConditionallyCompleteLattice ι] : hittingBtwn f A t₀ t₁ ≤ t₁ := by
  unfold hittingBtwn; split_ifs with h
  exacts [let ⟨s, hs, hA⟩ := h; csInf_le_of_le bddBelow_Icc.inter_of_left ⟨hs, hA⟩ hs.2, le_rfl]

lemma X [ConditionallyCompleteLattice ι] (h : t ≤ t₁) (H : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s) :
    t ≤ hittingBtwn f A t₀ t₁ := by
  unfold hittingBtwn; split_ifs with h'
  exacts [le_csInf h' fun s hs => H s hs.1 hs.2, h]

lemma Y [ConditionallyCompleteLattice ι] (h : t ∈ Icc t₀ t₁) (hA : f t ∈ A) :
    hittingBtwn f A t₀ t₁ ≤ t :=
  (hittingBtwn_eq_sInf_of_exists ⟨t, h, hA⟩).trans_le (csInf_le bddBelow_Icc.inter_of_left ⟨h, hA⟩)

lemma P [ConditionallyCompleteLattice ι] (h : t₀ ≤ t) (hA : f t ∈ A) :
    hittingAfter f A t₀ ≤ t :=
  Eq.trans_le (if_pos ⟨t, h, hA⟩) (WithTop.coe_le_coe.2 (csInf_le ⟨t₀, fun _ h => h.1⟩ ⟨h, hA⟩))

lemma Q [ConditionallyCompleteLattice ι] {u : WithTop ι} (H : ∀ s, t₀ ≤ s → f s ∈ A → u ≤ s) :
    u ≤ hittingAfter f A t₀ := by
  unfold hittingAfter; split_ifs with h
  exacts [WithTop.le_coe_csInf h fun s hs => H s hs.1 hs.2, le_top]

lemma notMem_of_lt_hittingBtwn [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingBtwn f A t₀ t₁) : f t ∉ A :=
  fun hA => ht.not_ge (Y ⟨ht₀, ht.le.trans hB⟩ hA)

lemma notMem_of_lt_hittingAfter [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingAfter f A t₀) : f t ∉ A :=
  fun hA => ht.not_ge (P ht₀ hA)

lemma hittingBtwn_eq_end_iff [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ := by
  classical
  exact ite_eq_right_iff

lemma hittingAfter_eq_top_iff [Preorder ι] [InfSet ι] :
    hittingAfter f A t₀ = ⊤ ↔ ∀ t, t₀ ≤ t → f t ∉ A := by
  simp [hittingAfter]

lemma start_le_hittingBtwn_of_exists [ConditionallyCompleteLattice ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : t₀ ≤ hittingBtwn f A t₀ t₁ :=
  let ⟨_, hs, _⟩ := h; X (hs.1.trans hs.2) fun _ h _ => h.1

lemma hittingBtwn_mem_Icc [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) : hittingBtwn f A t₀ t₁ ∈ Icc t₀ t₁ :=
  ⟨X h fun _ h _ => h.1, hB⟩

lemma hittingBtwn_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : f (hittingBtwn f A t₀ t₁) ∈ A := by
  rw [hittingBtwn_eq_sInf_of_exists h]; exact (csInf_mem h).2

lemma hittingAfter_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t, t₀ ≤ t ∧ f t ∈ A) : f (hittingAfter f A t₀).untopA ∈ A := by
  rw [hittingAfter, if_pos h]; exact (csInf_mem h).2

lemma hittingBtwn_mem_of_hittingBtwn_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingBtwn f A t₀ t₁ < t₁) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_mem (not_not.1 fun hv => h.ne (if_neg hv))

lemma hittingAfter_mem_of_ne_top [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingAfter f A t₀ ≠ ⊤) : f (hittingAfter f A t₀).untopA ∈ A :=
  hittingAfter_mem (not_not.1 fun hv => h (if_neg hv))

lemma hittingBtwn_le_of_mem [ConditionallyCompleteLinearOrder ι]
    (ht₀ : t₀ ≤ t) (hA : f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t :=
  (le_total t t₁).elim (fun h => Y ⟨ht₀, h⟩ hA) hB.trans

@[simp]
lemma hittingBtwn_univ [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f univ t₀ t₁ = min t₀ t₁ :=
  le_antisymm (le_min (hittingBtwn_le_of_mem le_rfl trivial) hB)
    (X (min_le_right _ _) fun _ h _ => min_le_of_left_le h.1)

@[simp]
lemma hittingAfter_univ [ConditionallyCompleteLattice ι]
    (f : ι → E) (t₀ : ι) : hittingAfter f univ t₀ = t₀ :=
  le_antisymm (P le_rfl trivial) (Q fun _ h _ => WithTop.coe_le_coe.2 h)

lemma hittingBtwn_le_iff_of_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (ht : t < t₁) : hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A :=
  ⟨fun h => ⟨_, ⟨start_le_hittingBtwn_of_exists
    (not_not.1 fun hv => (h.trans_lt ht).ne (if_neg hv)), h⟩,
    hittingBtwn_mem_of_hittingBtwn_lt (h.trans_lt ht)⟩,
   fun ⟨_, hs, hA⟩ => (hittingBtwn_le_of_mem hs.1 hA).trans hs.2⟩

lemma hittingBtwn_lt_iff [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A :=
  ⟨fun h => not_not.1 fun H => h.not_ge (X ht fun s hs hA => not_lt.1 fun h' => H ⟨s, ⟨hs.1, h'⟩, hA⟩),
   fun ⟨_, hs, hA⟩ => (hittingBtwn_le_of_mem hs.1 hA).trans_lt hs.2⟩

lemma hittingAfter_lt_iff [ConditionallyCompleteLinearOrder ι] :
    hittingAfter f A t₀ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A :=
  ⟨fun h => not_not.1 fun H => h.not_ge
    (Q fun s hs hA => WithTop.coe_le_coe.2 (not_lt.1 fun h' => H ⟨s, ⟨hs, h'⟩, hA⟩)),
   fun ⟨_, hs, hA⟩ => (P hs.1 hA).trans_lt (WithTop.coe_lt_coe.2 hs.2)⟩

lemma hittingBtwn_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ t₁ : ι) :
    Antitone (fun A ↦ hittingBtwn f A t₀ t₁) :=
  fun _ _ h => X hB fun _ hs hA => Y hs (h hA)

lemma hittingAfter_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ : ι) :
    Antitone (fun A ↦ hittingAfter f A t₀) :=
  fun _ _ h => Q fun _ hs hA => P hs (h hA)

lemma hittingBtwn_end_monotone [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (A : Set E) (t₀ : ι) : Monotone (fun t₁ ↦ hittingBtwn f A t₀ t₁) :=
  fun _ _ h => X (hB.trans h) fun _ hs hA => hittingBtwn_le_of_mem hs.1 hA

lemma hittingBtwn_eq_hittingBtwn_of_exists [ConditionallyCompleteLinearOrder ι] {t₂ : ι}
    (h : t₁ ≤ t₂) (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = hittingBtwn f A t₀ t₂ :=
  le_antisymm (hittingBtwn_end_monotone f A t₀ h)
    (hittingBtwn_eq_sInf_of_exists hvisit ▸ le_csInf hvisit fun _ h => hittingBtwn_le_of_mem h.1.1 h.2)

lemma hittingBtwn_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₁ : ι) :
    Monotone (fun t₀ ↦ hittingBtwn f A t₀ t₁) :=
  fun _ _ h => X hB fun _ hs hA => Y ⟨h.trans hs.1, hs.2⟩ hA

lemma hittingAfter_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) :
    Monotone (fun t₀ ↦ hittingAfter f A t₀) :=
  fun _ _ h => Q fun _ hs hA => P (h.trans hs) hA

-- TESTS
lemma T1 [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ := by
  classical exact ite_eq_right_iff

lemma T2 [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ := by
  rw [hittingBtwn, ite_eq_right_iff]

lemma T3 [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ :=
  ite_eq_right_iff

lemma T4 [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  grind [X, hittingBtwn_le_of_mem]

lemma T5 [ConditionallyCompleteLinearOrder ι] :
    hittingAfter f A t₀ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  grind [P, Q]

lemma T6 [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_eq_sInf_of_exists h ▸ (csInf_mem h).2

lemma T7 [ConditionallyCompleteLattice ι] (h : t ≤ t₁) (H : ∀ s ∈ Icc t₀ t₁, f s ∈ A → t ≤ s) :
    t ≤ hittingBtwn f A t₀ t₁ := by
  unfold hittingBtwn; split_ifs; exacts [le_csInf ‹_› fun s hs => H s hs.1 hs.2, h]

lemma T8 [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ : ι) :
    hittingAfter f univ t₀ = t₀ :=
  le_antisymm (P le_rfl trivial) (Q fun _ h _ => WithTop.coe_mono h)

lemma T9 [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A := by
  rw [lt_iff_not_ge]; grind [X, hittingBtwn_le_of_mem]

end

lemma hittingBtwn_bot_top [CompleteLattice ι] {f : ι → E} {A : Set E} :
    hittingBtwn f A ⊥ ⊤ = sInf (f ⁻¹' A) :=
  le_antisymm (le_sInf fun _ h => Y ⟨bot_le, le_top⟩ h) (X le_top fun _ _ h => sInf_le h)

open scoped Classical in
lemma hittingAfter_bot [Preorder ι] [OrderBot ι] [InfSet ι] {f : ι → E} {A : Set E} :
    hittingAfter f A ⊥ = if ∃ t, f t ∈ A then ↑(sInf (f ⁻¹' A)) else ⊤ := by
  simp [hittingAfter]; congr

open scoped Classical in
lemma T10 [Preorder ι] [OrderBot ι] [InfSet ι] {f : ι → E} {A : Set E} :
    hittingAfter f A ⊥ = if ∃ t, f t ∈ A then ↑(sInf (f ⁻¹' A)) else ⊤ := by
  simp [hittingAfter, preimage]

variable [ConditionallyCompleteLinearOrder ι] [OrderBot ι] [WellFoundedLT ι]
    {f : ι → E} {A : Set E} {t₁ t : ι}

lemma hittingBtwn_bot_le_iff (h : ∃ s ≤ t₁, f s ∈ A) :
    hittingBtwn f A ⊥ t₁ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨fun h' => ⟨_, h', hittingBtwn_mem (let ⟨s, hs, hA⟩ := h; ⟨s, ⟨bot_le, hs⟩, hA⟩)⟩,
   fun ⟨_, hs, hA⟩ => (hittingBtwn_le_of_mem bot_le hA).trans hs⟩

lemma hittingAfter_bot_le_iff : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A := by
  refine ⟨fun h => ?_, fun ⟨_, hs, hA⟩ => (P bot_le hA).trans (WithTop.coe_le_coe.2 hs)⟩
  by_cases hv : ∃ s, ⊥ ≤ s ∧ f s ∈ A
  · rw [hittingAfter, if_pos hv, WithTop.coe_le_coe] at h; exact ⟨_, h, (csInf_mem hv).2⟩
  · rw [hittingAfter, if_neg hv] at h; simp at h

lemma T11 (h : ∃ s ≤ t₁, f s ∈ A) :
    hittingBtwn f A ⊥ t₁ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨fun h' => ⟨_, h', hittingBtwn_mem (by simpa using h)⟩,
   fun ⟨_, hs, hA⟩ => (hittingBtwn_le_of_mem bot_le hA).trans hs⟩

lemma T12 : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨fun h => let hv := not_not.1 fun hv => (h.trans_lt (WithTop.coe_lt_top t)).ne (if_neg hv)
    ⟨_, WithTop.coe_le_coe.1 ((if_pos hv).symm.trans_le h), (csInf_mem hv).2⟩,
   fun ⟨_, hs, hA⟩ => (P bot_le hA).trans (WithTop.coe_le_coe.2 hs)⟩

end Function
