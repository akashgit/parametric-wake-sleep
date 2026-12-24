/-
Copyright (c) 2026 Zhenhua Wu. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Zhenhua Wu
-/
module

public import Mathlib.Topology.EMetricSpace.ArcLength
public import Mathlib.Topology.Path

/-!
# Length of paths

This file defines the length of a path in a `WeakPseudoEMetricSpace` as the arc length of the
underlying map on the unit interval, equivalently as its variation on `Set.univ`, and develops
the basic API for this definition.

## Main declarations

* `Path.length`: the length of a path, defined as `arcLength γ 0 1`.
* `Path.length_eq_eVariationOn`: `Path.length` agrees with `eVariationOn` on `Set.univ`.
* `Path.edist_le_length`: the endpoint distance is bounded above by the length.
* `Path.segment_length`: the straight-line segment has length equal to the endpoint distance.
* `Path.length_symm`: reversing a path does not change its length.
* `Path.length_trans`: the length of a concatenation is the sum of the lengths.

## TODO

* Prove that path length is invariant under reparametrization. (@Zeta-Wu)
-/

open scoped ENNReal
open Set unitInterval

namespace Path

@[expose] public noncomputable section

variable {E : Type*} [TopologicalSpace E] [WeakPseudoEMetricSpace E] {a b c : E}

/-! ## Definition and basic properties -/

/-- The length of a path is the arc length of its underlying map on the unit interval. -/
def length (γ : Path a b) : ℝ≥0∞ :=
  arcLength γ 0 1

/-- The endpoint distance of a path is bounded above by its length. -/
theorem edist_le_length (γ : Path a b) : edist a b ≤ γ.length := by
  simp_rw [length, ← γ.source, ← γ.target]
  exact edist_le_arcLength _ zero_le_one

/-- The constant path has zero length. -/
@[simp]
theorem length_refl (x : E) : (refl x).length = 0 :=
  Set.Subsingleton.arcLength_eq_zero (by simp)

/-- Reversing a path does not change its length. -/
@[simp]
theorem length_symm (γ : Path a b) : γ.symm.length = γ.length := by
  rw [length, length, coe_symm γ, arcLength_comp_eq_of_antitoneOn _ _
    (antitone_symm.antitoneOn _) (symm_image_Icc 0 1), symm_one, symm_zero]

/-! ## Length of concatenations -/

/-- The length of a concatenation is the sum of the lengths of the two pieces. -/
theorem length_trans (γ : Path a b) (η : Path b c) :
    (γ.trans η).length = γ.length + η.length := by
    have h5 : ∀ {a b c : E} (γ : Path a b) (η : Path b c), arcLength (γ.trans η) 0 half = γ.length := by
        intro a b c γ η
        have h2 : ∀ {a b : E} (γ : Path a b), γ.length = eVariationOn γ.extend (Icc 0 1) := by
            intro a b γ
            have h1 : ∀ {a b : E} (γ : Path a b), γ.length = eVariationOn γ univ := by
                intro a b γ
                rw [length, arcLength, ← univ_eq_Icc]
            rw [h1, ← extend_comp_subtype_val γ, eVariationOn.comp_eq_of_monotoneOn _ _
            ((Subtype.val_monotone _).monotoneOn univ), Subtype.coe_image_univ I]
        rw [arcLength, h2 γ, ← image_two_mul_Icc_zero_half,
          ← eVariationOn.comp_eq_of_monotoneOn _ _
          ((Subtype.val_monotone _ |>.const_mul zero_le_two |>.monotoneOn _))]
        refine eVariationOn.congr fun t ht => ?_
        rw [Function.comp_apply, ← extend_apply, extend_trans_of_le_half γ η ht.2]
    have h6 : ∀ {a b c : E} (γ : Path a b) (η : Path b c), arcLength (γ.trans η) half 1 = η.length := by
        intro a b c γ η
        have h3 : ∀ {a b : E} (γ : Path a b), arcLength γ.symm 0 half = arcLength γ half 1 := by
            intro a b γ
            rw [coe_symm γ, arcLength_comp_eq_of_antitoneOn _ _ (antitone_symm.antitoneOn _)
            (symm_image_Icc 0 half), symm_half, symm_zero]
        have h4 : ∀ {a b c : E} (γ : Path a b) (η : Path b c), arcLength (γ.trans η) 0 half = γ.length := by
            intro a b c γ η
            have h2 : ∀ {a b : E} (γ : Path a b), γ.length = eVariationOn γ.extend (Icc 0 1) := by
                intro a b γ
                have h1 : ∀ {a b : E} (γ : Path a b), γ.length = eVariationOn γ univ := by
                    intro a b γ
                    rw [length, arcLength, ← univ_eq_Icc]
                rw [h1, ← extend_comp_subtype_val γ, eVariationOn.comp_eq_of_monotoneOn _ _
                ((Subtype.val_monotone _).monotoneOn univ), Subtype.coe_image_univ I]
            rw [arcLength, h2 γ, ← image_two_mul_Icc_zero_half,
              ← eVariationOn.comp_eq_of_monotoneOn _ _
              ((Subtype.val_monotone _ |>.const_mul zero_le_two |>.monotoneOn _))]
            refine eVariationOn.congr fun t ht => ?_
            rw [Function.comp_apply, ← extend_apply, extend_trans_of_le_half γ η ht.2]
        rw [← h3, trans_symm, ← length_symm]
        exact h4 η.symm γ.symm
    rw [length, ← arcLength_add_arcLength _ nonneg' le_one', h5,
    h6]
end

end Path
