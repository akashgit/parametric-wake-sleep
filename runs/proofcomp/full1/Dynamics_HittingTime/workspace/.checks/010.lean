module

public import Mathlib.Order.ConditionallyCompleteLattice.Basic

@[expose] public section

open Set Classical

namespace Function

variable {ι E F : Type*}

section

variable [Preorder ι] [InfSet ι] {f : ι → E} {A : Set E} {t₀ t₁ : ι}

noncomputable def hittingBtwn (f : ι → E) (A : Set E) (t₀ t₁ : ι) : ι :=
  if ∃ t ∈ Icc t₀ t₁, f t ∈ A then sInf (Icc t₀ t₁ ∩ f ⁻¹' A) else t₁

noncomputable def hittingAfter (f : ι → E) (A : Set E) (t₀ : ι) : WithTop ι :=
  if ∃ t, t₀ ≤ t ∧ f t ∈ A then ↑(sInf {t | t₀ ≤ t ∧ f t ∈ A}) else ⊤

@[simp]
lemma hittingBtwn_empty (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f ∅ t₀ t₁ = t₁ :=
  if_neg λ ⟨_, _, h⟩ ↦ h

@[simp]
lemma hittingAfter_empty (f : ι → E) (t₀ : ι) : hittingAfter f ∅ t₀ = ⊤ :=
  if_neg λ ⟨_, _, h⟩ ↦ h

lemma hittingBtwn_eq_sInf_of_exists (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = sInf (Icc t₀ t₁ ∩ f ⁻¹' A) := if_pos h

lemma hittingBtwn_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ t₁ : ι) :
    hittingBtwn (g ∘ f) A t₀ t₁ = hittingBtwn f (g ⁻¹' A) t₀ t₁ := rfl

lemma hittingAfter_comp (f : ι → E) (g : E → F) (A : Set F) (t₀ : ι) :
    hittingAfter (g ∘ f) A t₀ = hittingAfter f (g ⁻¹' A) t₀ := rfl

end

variable {f : ι → E} {A : Set E} {t₀ t₁ t : ι}

lemma hittingBtwn_of_lt [Preorder ι] [InfSet ι]
    (h : t₁ < t₀) : hittingBtwn f A t₀ t₁ = t₁ :=
  if_neg λ ⟨_, a, _⟩ ↦ h.not_ge (a.1.trans a.2)

section

variable [ConditionallyCompleteLattice ι]

lemma Y (h : t ∈ Icc t₀ t₁ ∩ f ⁻¹' A) : hittingBtwn f A t₀ t₁ ≤ t :=
  Eq.trans_le (if_pos ⟨t, h⟩) (csInf_le bddBelow_Icc.inter_of_left h)

lemma hB : hittingBtwn f A t₀ t₁ ≤ t₁ :=
  (em _).elim (λ ⟨_, h⟩ ↦ (Y h).trans h.1.2) λ h ↦ (if_neg h).le

lemma X (h : t ≤ t₁) (H : ∀ s ∈ Icc t₀ t₁ ∩ f ⁻¹' A, t ≤ s) : t ≤ hittingBtwn f A t₀ t₁ := by
  rw [hittingBtwn]; split_ifs; exacts [le_csInf ‹_› H, h]

lemma P (h : t₀ ≤ t) (g : f t ∈ A) : hittingAfter f A t₀ ≤ t :=
  Eq.trans_le (if_pos ⟨t, h, g⟩) (WithTop.coe_mono (csInf_le ⟨t₀, λ _ h ↦ h.1⟩ ⟨h, g⟩))

lemma Q {u : WithTop ι} (H : ∀ s ∈ {t | t₀ ≤ t ∧ f t ∈ A}, u ≤ s) : u ≤ hittingAfter f A t₀ := by
  rw [hittingAfter]; split_ifs; exacts [WithTop.le_coe_csInf ‹_› H, le_top]

end

lemma notMem_of_lt_hittingBtwn [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingBtwn f A t₀ t₁) : f t ∉ A :=
  λ g ↦ ht.not_ge (Y ⟨⟨ht₀, ht.le.trans hB⟩, g⟩)

lemma notMem_of_lt_hittingAfter [ConditionallyCompleteLattice ι]
    (ht₀ : t₀ ≤ t) (ht : t < hittingAfter f A t₀) : f t ∉ A :=
  λ g ↦ ht.not_ge (P ht₀ g)

lemma hittingBtwn_eq_end_iff [Preorder ι] [InfSet ι] :
    hittingBtwn f A t₀ t₁ = t₁ ↔
      (∃ t ∈ Icc t₀ t₁, f t ∈ A) → sInf (Icc t₀ t₁ ∩ f ⁻¹' A) = t₁ :=
  ite_eq_right_iff

lemma hittingAfter_eq_top_iff [Preorder ι] [InfSet ι] :
    hittingAfter f A t₀ = ⊤ ↔ ∀ t, t₀ ≤ t → f t ∉ A := by
  simp [hittingAfter]

lemma start_le_hittingBtwn_of_exists [ConditionallyCompleteLattice ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : t₀ ≤ hittingBtwn f A t₀ t₁ :=
  let ⟨_, h, _⟩ := h; X (h.1.trans h.2) λ _ h ↦ h.1.1

lemma hittingBtwn_mem_Icc [ConditionallyCompleteLattice ι]
    (h : t₀ ≤ t₁) : hittingBtwn f A t₀ t₁ ∈ Icc t₀ t₁ :=
  ⟨X h λ _ h ↦ h.1.1, hB⟩

lemma hittingBtwn_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t ∈ Icc t₀ t₁, f t ∈ A) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_eq_sInf_of_exists h ▸ (csInf_mem (s := {t | _}) h).2

lemma hittingAfter_mem [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : ∃ t, t₀ ≤ t ∧ f t ∈ A) : f (hittingAfter f A t₀).untopA ∈ A := by
  rw [hittingAfter, if_pos h]; exact (csInf_mem (s := {t | _}) h).2

lemma hittingBtwn_mem_of_hittingBtwn_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingBtwn f A t₀ t₁ < t₁) : f (hittingBtwn f A t₀ t₁) ∈ A :=
  hittingBtwn_mem (not_not.1 λ g ↦ h.ne (if_neg g))

lemma hittingAfter_mem_of_ne_top [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (h : hittingAfter f A t₀ ≠ ⊤) : f (hittingAfter f A t₀).untopA ∈ A :=
  hittingAfter_mem (not_not.1 λ g ↦ h (if_neg g))

lemma hittingBtwn_le_of_mem [ConditionallyCompleteLinearOrder ι]
    (ht₀ : t₀ ≤ t) (hA : f t ∈ A) : hittingBtwn f A t₀ t₁ ≤ t :=
  (le_total t t₁).elim (λ h ↦ Y ⟨⟨ht₀, h⟩, hA⟩) hB.trans

@[simp]
lemma hittingBtwn_univ [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (t₀ t₁ : ι) : hittingBtwn f univ t₀ t₁ = min t₀ t₁ :=
  le_antisymm (le_min (hittingBtwn_le_of_mem le_rfl trivial) hB)
    (X (min_le_right ..) λ _ h ↦ min_le_iff.2 (.inl h.1.1))

@[simp]
lemma hittingAfter_univ [ConditionallyCompleteLattice ι]
    (f : ι → E) (t₀ : ι) : hittingAfter f univ t₀ = t₀ :=
  le_antisymm (P le_rfl trivial) (Q λ _ h ↦ WithTop.coe_mono h.1)

lemma hittingBtwn_le_iff_of_lt [ConditionallyCompleteLinearOrder ι] [WellFoundedLT ι]
    (ht : t < t₁) : hittingBtwn f A t₀ t₁ ≤ t ↔ ∃ s ∈ Icc t₀ t, f s ∈ A :=
  ⟨λ h ↦ have V := not_not.1 λ g ↦ (h.trans_lt ht).ne (if_neg g)
    ⟨_, ⟨start_le_hittingBtwn_of_exists V, h⟩, hittingBtwn_mem V⟩,
   λ ⟨_, h, g⟩ ↦ (hittingBtwn_le_of_mem h.1 g).trans h.2⟩

lemma hittingBtwn_lt_iff [ConditionallyCompleteLinearOrder ι] (ht : t ≤ t₁) :
    hittingBtwn f A t₀ t₁ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A :=
  ⟨mtr λ H ↦ (X ht λ s h ↦ not_lt.1 λ g ↦ H ⟨s, ⟨h.1.1, g⟩, h.2⟩).not_lt,
   λ ⟨_, h, g⟩ ↦ (hittingBtwn_le_of_mem h.1 g).trans_lt h.2⟩

lemma hittingAfter_lt_iff [ConditionallyCompleteLinearOrder ι] :
    hittingAfter f A t₀ < t ↔ ∃ s ∈ Ico t₀ t, f s ∈ A :=
  ⟨mtr λ H ↦ (Q λ s h ↦ WithTop.coe_mono (not_lt.1 λ g ↦ H ⟨s, ⟨h.1, g⟩, h.2⟩)).not_lt,
   λ ⟨_, h, g⟩ ↦ (P h.1 g).trans_lt (WithTop.coe_strictMono h.2)⟩

lemma hittingBtwn_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ t₁ : ι) :
    Antitone (fun A ↦ hittingBtwn f A t₀ t₁) :=
  λ _ _ h ↦ X hB λ _ g ↦ Y ⟨g.1, h g.2⟩

lemma hittingAfter_set_antitone [ConditionallyCompleteLattice ι] (f : ι → E) (t₀ : ι) :
    Antitone (fun A ↦ hittingAfter f A t₀) :=
  λ _ _ h ↦ Q λ _ g ↦ P g.1 (h g.2)

lemma hittingBtwn_end_monotone [ConditionallyCompleteLinearOrder ι]
    (f : ι → E) (A : Set E) (t₀ : ι) : Monotone (fun t₁ ↦ hittingBtwn f A t₀ t₁) :=
  λ _ _ h ↦ X (hB.trans h) λ _ g ↦ hittingBtwn_le_of_mem g.1.1 g.2

lemma hittingBtwn_eq_hittingBtwn_of_exists [ConditionallyCompleteLinearOrder ι] {t₂ : ι}
    (h : t₁ ≤ t₂) (hvisit : ∃ t ∈ Icc t₀ t₁, f t ∈ A) :
    hittingBtwn f A t₀ t₁ = hittingBtwn f A t₀ t₂ :=
  le_antisymm (hittingBtwn_end_monotone f A t₀ h)
    (Eq.trans_ge (if_pos hvisit) (le_csInf hvisit λ _ g ↦ hittingBtwn_le_of_mem g.1.1 g.2))

lemma hittingBtwn_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) (t₁ : ι) :
    Monotone (fun t₀ ↦ hittingBtwn f A t₀ t₁) :=
  λ _ _ h ↦ X hB λ _ g ↦ Y ⟨⟨h.trans g.1.1, g.1.2⟩, g.2⟩

lemma hittingAfter_start_monotone [ConditionallyCompleteLattice ι] (f : ι → E) (A : Set E) :
    Monotone (fun t₀ ↦ hittingAfter f A t₀) :=
  λ _ _ h ↦ Q λ _ g ↦ P (h.trans g.1) g.2

lemma hittingBtwn_bot_top [CompleteLattice ι] {f : ι → E} {A : Set E} :
    hittingBtwn f A ⊥ ⊤ = sInf (f ⁻¹' A) :=
  le_antisymm (le_sInf λ _ h ↦ Y ⟨⟨bot_le, le_top⟩, h⟩) (X le_top λ _ h ↦ sInf_le h.2)

lemma hittingAfter_bot [Preorder ι] [OrderBot ι] [InfSet ι] {f : ι → E} {A : Set E} :
    hittingAfter f A ⊥ = if ∃ t, f t ∈ A then ↑(sInf (f ⁻¹' A)) else ⊤ := by
  simp [hittingAfter]; congr

variable [ConditionallyCompleteLinearOrder ι] [OrderBot ι] [WellFoundedLT ι]
    {f : ι → E} {A : Set E} {t₁ t : ι}

lemma hittingBtwn_bot_le_iff (h : ∃ s ≤ t₁, f s ∈ A) :
    hittingBtwn f A ⊥ t₁ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨λ g ↦ ⟨_, g, hittingBtwn_mem (by simpa using h)⟩,
   λ ⟨_, h, g⟩ ↦ (hittingBtwn_le_of_mem bot_le g).trans h⟩

lemma hittingAfter_bot_le_iff : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨λ h ↦ have V := not_not.1 λ g ↦ (h.trans_lt (WithTop.coe_lt_top t)).ne (if_neg g)
    ⟨_, WithTop.coe_le_coe.1 ((if_pos V).ge.trans h), (csInf_mem (s := {t | _}) V).2⟩,
   λ ⟨_, h, g⟩ ↦ (P bot_le g).trans (WithTop.coe_mono h)⟩

lemma T1 : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨λ h ↦ have V := (h.trans_lt (WithTop.coe_lt_top t)).ne
    ⟨_, WithTop.coe_le_coe.1 ((WithTop.coe_untopA V).trans_le h), hittingAfter_mem_of_ne_top V⟩,
   λ ⟨_, h, g⟩ ↦ (P bot_le g).trans (WithTop.coe_mono h)⟩

lemma T2 : hittingAfter f A ⊥ ≤ t ↔ ∃ s ≤ t, f s ∈ A :=
  ⟨λ h ↦ have V := (h.trans_lt (WithTop.coe_lt_top t)).ne
    ⟨_, (WithTop.untopA_le_iff V).2 h, hittingAfter_mem_of_ne_top V⟩,
   λ ⟨_, h, g⟩ ↦ (P bot_le g).trans (WithTop.coe_mono h)⟩

end Function
