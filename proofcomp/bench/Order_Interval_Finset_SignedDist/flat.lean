/-
Copyright (c) 2026 Janos Wolosz. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Johan Commelin, Janos Wolosz
-/
module

public import Mathlib.Order.Interval.Finset.Basic

import Mathlib.Tactic.Abel
import Mathlib.Tactic.Linarith

set_option doc.verso true
set_option doc.verso.suggestions false

/-!
# Signed distance in a locally finite linear order

`Order.signedDist a b` is the signed number of steps from `a` to `b` in a locally finite linear
order. This distance is negative when `b < a`.

## Main definitions

* `Order.signedDist`: the signed number of steps between two elements.

## Main results

* `Order.signedDist_add_signedDist`: signed distances add.
-/

public section

section SignedDist

open Finset OrderDual

namespace Order

variable {α : Type*} [LinearOrder α] [LocallyFiniteOrder α] {a b c : α}

/-- The signed number of steps from `a` to `b` in a locally finite linear order. -/
def signedDist (a b : α) : ℤ :=
  #(Ico a b) - #(Ico b a)

@[simp]
theorem signedDist_self (a : α) : signedDist a a = 0 := by
  simp [signedDist]

theorem signedDist_nonpos_iff : signedDist a b ≤ 0 ↔ b ≤ a := by
    have h4 : ∀ (a b : α), signedDist b a = -signedDist a b := by
        intro a b
        simp only [signedDist, neg_sub]
    have h5 : ∀ {a b : α}, 0 ≤ signedDist a b ↔ a ≤ b := by
        intro a b
        have h3 : ∀ {a b : α}, signedDist a b < 0 ↔ b < a := by
            intro a b
            have h1 : ∀ {a b : α} (h : a ≤ b), signedDist a b = #(Ico a b) := by
                intro a b h
                simp [signedDist, Ico_eq_empty_of_le h]
            have h2 : ∀ {a b : α} (h : b ≤ a), signedDist a b = -#(Ico b a) := by
                intro a b h
                simp [signedDist, Ico_eq_empty_of_le h]
            rcases le_or_gt a b with h | h
            · rw [h1 h]
              exact iff_of_false (not_lt.mpr (Nat.cast_nonneg _)) (not_lt.mpr h)
            · rw [h2 h.le]
              exact iff_of_true (neg_neg_of_pos (Nat.cast_pos.mpr (card_pos.mpr (nonempty_Ico.mpr h)))) h
        exact not_lt.symm.trans (h3.not.trans not_lt)
    rw [← neg_nonneg, ← h4, h5]
theorem signedDist_add_signedDist (a b c : α) :
    signedDist a b + signedDist b c = signedDist a c := by
    have h8 : ∀ (a b : α), signedDist b a = -signedDist a b := by
        intro a b
        simp only [signedDist, neg_sub]
    have h9 : ∀ {a b c : α} (hab : a ≤ b) (hbc : b ≤ c), signedDist a b + signedDist b c + signedDist c a = 0 := by
        intro a b c hab hbc
        have h6 : ∀ {a b : α} (h : a ≤ b), signedDist a b = #(Ico a b) := by
            intro a b h
            simp [signedDist, Ico_eq_empty_of_le h]
        have h7 : ∀ {a b : α} (h : b ≤ a), signedDist a b = -#(Ico b a) := by
            intro a b h
            simp [signedDist, Ico_eq_empty_of_le h]
        rw [h6 hab, h6 hbc, h7 (hab.trans hbc),
          ← Ico_union_Ico_eq_Ico hab hbc, card_union_of_disjoint (Ico_disjoint_Ico_consecutive a b c),
          Nat.cast_add]
        abel
    rw [← sub_eq_zero, h8 c a, sub_neg_eq_add]
    wlog hab : a ≤ b generalizing a b c
    · linarith [this b a c ((le_total a b).resolve_left hab),
        h8 a b, h8 b c, h8 c a]
    rcases le_total b c with hbc | hcb
    · exact h9 hab hbc
    rcases le_total a c with hac | hca
    · linarith [h9 hac hcb,
        h8 a b, h8 b c, h8 c a]
    · linarith [h9 hca hab]
@[simp]
theorem signedDist_toDual (a b : α) : signedDist (toDual a) (toDual b) = signedDist b a := by
  simp only [signedDist, card_Ico_eq_card_Icc_sub_one, Icc_toDual, card_map]

theorem signedDist_lt_iff_card_Icc_le (n : ℕ) : signedDist a b < n ↔ (Icc a b).card ≤ n := by
    have h10 : ∀ {a b : α} (h : a ≤ b), signedDist a b = #(Ico a b) := by
        intro a b h
        simp [signedDist, Ico_eq_empty_of_le h]
    have h11 : ∀ {a b : α}, signedDist a b < 0 ↔ b < a := by
        intro a b
        have h1 : ∀ {a b : α} (h : a ≤ b), signedDist a b = #(Ico a b) := by
            intro a b h
            simp [signedDist, Ico_eq_empty_of_le h]
        have h2 : ∀ {a b : α} (h : b ≤ a), signedDist a b = -#(Ico b a) := by
            intro a b h
            simp [signedDist, Ico_eq_empty_of_le h]
        rcases le_or_gt a b with h | h
        · rw [h1 h]
          exact iff_of_false (not_lt.mpr (Nat.cast_nonneg _)) (not_lt.mpr h)
        · rw [h2 h.le]
          exact iff_of_true (neg_neg_of_pos (Nat.cast_pos.mpr (card_pos.mpr (nonempty_Ico.mpr h)))) h
    by_cases h : a ≤ b
    · rw [h10 h, Icc_eq_cons_Ico h, card_cons]
      omega
    · have h' : b < a := lt_of_not_ge h
      have hd := h11.mpr h'
      rw [Icc_eq_empty h, card_empty]
      omega
end Order

end SignedDist
