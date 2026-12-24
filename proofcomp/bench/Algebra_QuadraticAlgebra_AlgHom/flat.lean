/-
Copyright (c) 2026 Xavier Roblot. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Xavier Roblot
-/
module

public import Mathlib.Algebra.QuadraticAlgebra.Basic
public import Mathlib.LinearAlgebra.Matrix.NonsingularInverse

import Mathlib.LinearAlgebra.Matrix.Nonsingular

/-!
# Algebra homomorphisms between quadratic algebras

An `R`-algebra homomorphism `f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'` is
determined by the image of `ω`, and its matrix in the bases `1, ω` is `[1, (f ω).re; 0, (f ω).im]`.
Furthermore `f` is injective exactly when `(f ω).im` is regular, bijective exactly when it is
a unit. Finally, an injective `f` preserves the trace and the norm, and commutes with conjugation.

## Main results

* `QuadraticAlgebra.toMatrix_algHom`, `QuadraticAlgebra.det_toMatrix_algHom`: the matrix of `f` in
  the bases `1, ω` is `[1, (f ω).re; 0, (f ω).im]`, whose determinant is `(f ω).im`.
* `QuadraticAlgebra.isRegular_im_omega_iff_injective`: `f` is injective iff `(f ω).im` is regular.
* `QuadraticAlgebra.isUnit_im_omega_iff_bijective`: `f` is bijective iff `(f ω).im` is a unit.
* `QuadraticAlgebra.isUnit_im_omega_of_algEquiv`: for an algebra isomorphism, `(e ω).im` is a unit.
* `QuadraticAlgebra.trace_algHom`, `QuadraticAlgebra.algHom_star`, `QuadraticAlgebra.norm_algHom`:
  an injective algebra homomorphism preserves the trace and the norm, and commutes with conjugation.
-/

@[expose] public section

namespace QuadraticAlgebra

variable {R : Type*} [CommRing R] {a b a' b' : R}
  (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b')

/-- Any `R`-algebra isomorphism between quadratic algebras sends `ω` to an element
whose imaginary part is a unit. -/
theorem isUnit_im_omega_of_algEquiv (e : QuadraticAlgebra R a b ≃ₐ[R] QuadraticAlgebra R a' b') :
    IsUnit (e ω).im := by
    have h7 : ∀ (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), IsUnit (f ω).im ↔ Function.Bijective f := by
        intro f
        have h4 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).det = (f ω).im := by
            intro a b a' b' f
            have h1 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), f.toLinearMap.toMatrix (basis a b) (basis a' b') = !![1, (f ω).re; 0, (f ω).im] := by
                intro a b a' b' f
                ext i j
                fin_cases i <;> fin_cases j <;> simp [LinearMap.toMatrix_apply]
            simp [h1, Matrix.det_fin_two]
        have h5 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).mulVec ∘ (basis a b).equivFun = (basis a' b').equivFun ∘ f := by
            intro a b a' b' f
            exact funext fun x ↦ LinearMap.toMatrix_mulVec_repr (basis a b) (basis a' b') f.toLinearMap x
        have h6 : ∀ (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), IsRegular (f ω).im ↔ Function.Injective f := by
            intro f
            have h2 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).det = (f ω).im := by
                intro a b a' b' f
                have h1 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), f.toLinearMap.toMatrix (basis a b) (basis a' b') = !![1, (f ω).re; 0, (f ω).im] := by
                    intro a b a' b' f
                    ext i j
                    fin_cases i <;> fin_cases j <;> simp [LinearMap.toMatrix_apply]
                simp [h1, Matrix.det_fin_two]
            have h3 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).mulVec ∘ (basis a b).equivFun = (basis a' b').equivFun ∘ f := by
                intro a b a' b' f
                exact funext fun x ↦ LinearMap.toMatrix_mulVec_repr (basis a b) (basis a' b') f.toLinearMap x
            rw [← h2, isRegular_iff_mem_nonZeroDivisors,
            ← Matrix.nonsingular_iff_det_mem_nonZeroDivisors, ← Matrix.isLeftRegular_iff_nonsingular,
            Matrix.isLeftRegular_iff_mulVec_injective,
            ← Function.Injective.of_comp_iff' _ (basis a b).equivFun.bijective,
            ← (basis a' b').equivFun.injective.of_comp_iff, h3]
        suffices Function.Surjective f ↔ IsUnit (f ω).im by
          rw [Function.Bijective, ← h6, this, iff_and_self]
          exact fun h ↦ IsUnit.isRegular h
        rw [← h4, ← Matrix.isUnit_iff_isUnit_det, ← Matrix.mulVec_surjective_iff_isUnit,
          ← Function.Surjective.of_comp_iff' (basis a' b').equivFun.bijective,
          ← (basis a b).equivFun.surjective.of_comp_iff, h5]
    exact (h7 e.toAlgHom).mpr e.bijective
/-- An injective algebra homomorphism sends `ω` to an element of norm `-a`. -/
theorem norm_algHom_omega (hf : Function.Injective f) :
    norm (f ω) = -a := by
    have h10 : ∀ {a b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (trace (f ω) - b) • f ω = algebraMap R _ (norm (f ω)) + a • 1 := by
        intro a b f
        rw [sub_smul, ← sub_neg_eq_add, sub_eq_sub_iff_sub_eq_sub, ← sq_eq_trace_smul_sub_norm]
        grind [omega_pow_two_eq_add, map_smul, _=_ map_pow]
    have h11 : ∀ {b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b') (hf : Function.Injective f), trace (f ω) = b := by
        intro b f hf
        have h8 : ∀ {a b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (trace (f ω) - b) • f ω = algebraMap R _ (norm (f ω)) + a • 1 := by
            intro a b f
            rw [sub_smul, ← sub_neg_eq_add, sub_eq_sub_iff_sub_eq_sub, ← sq_eq_trace_smul_sub_norm]
            grind [omega_pow_two_eq_add, map_smul, _=_ map_pow]
        have h9 : ∀ (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), IsRegular (f ω).im ↔ Function.Injective f := by
            intro f
            have h2 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).det = (f ω).im := by
                intro a b a' b' f
                have h1 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), f.toLinearMap.toMatrix (basis a b) (basis a' b') = !![1, (f ω).re; 0, (f ω).im] := by
                    intro a b a' b' f
                    ext i j
                    fin_cases i <;> fin_cases j <;> simp [LinearMap.toMatrix_apply]
                simp [h1, Matrix.det_fin_two]
            have h3 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).mulVec ∘ (basis a b).equivFun = (basis a' b').equivFun ∘ f := by
                intro a b a' b' f
                exact funext fun x ↦ LinearMap.toMatrix_mulVec_repr (basis a b) (basis a' b') f.toLinearMap x
            rw [← h2, isRegular_iff_mem_nonZeroDivisors,
            ← Matrix.nonsingular_iff_det_mem_nonZeroDivisors, ← Matrix.isLeftRegular_iff_nonsingular,
            Matrix.isLeftRegular_iff_mulVec_injective,
            ← Function.Injective.of_comp_iff' _ (basis a b).equivFun.bijective,
            ← (basis a' b').equivFun.injective.of_comp_iff, h3]
        have h := (h9 f).mpr hf
        simpa [h.right.mul_right_eq_zero_iff, sub_eq_zero] using congr(im $(h8 f))
    simpa [h11 f hf, ← Algebra.algebraMap_eq_smul_one, add_eq_zero_iff_eq_neg,
    ← map_neg] using (h10 f).symm
/-- An injective algebra homomorphism preserves norms. -/
theorem norm_algHom (hf : Function.Injective f) (x : QuadraticAlgebra R a b) :
    norm (f x) = norm x := by
    have h14 : ∀ {a b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b') (hf : Function.Injective f) (x : QuadraticAlgebra R a b), f (star x) = star (f x) := by
        intro a b f hf x
        have h13 : ∀ {a b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b') (hf : Function.Injective f) (x : QuadraticAlgebra R a b), trace (f x) = trace x := by
            intro a b f hf x
            have h12 : ∀ {b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b') (hf : Function.Injective f), trace (f ω) = b := by
                intro b f hf
                have h8 : ∀ {a b : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (trace (f ω) - b) • f ω = algebraMap R _ (norm (f ω)) + a • 1 := by
                    intro a b f
                    rw [sub_smul, ← sub_neg_eq_add, sub_eq_sub_iff_sub_eq_sub, ← sq_eq_trace_smul_sub_norm]
                    grind [omega_pow_two_eq_add, map_smul, _=_ map_pow]
                have h9 : ∀ (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), IsRegular (f ω).im ↔ Function.Injective f := by
                    intro f
                    have h2 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).det = (f ω).im := by
                        intro a b a' b' f
                        have h1 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), f.toLinearMap.toMatrix (basis a b) (basis a' b') = !![1, (f ω).re; 0, (f ω).im] := by
                            intro a b a' b' f
                            ext i j
                            fin_cases i <;> fin_cases j <;> simp [LinearMap.toMatrix_apply]
                        simp [h1, Matrix.det_fin_two]
                    have h3 : ∀ {a b a' b' : R} (f : QuadraticAlgebra R a b →ₐ[R] QuadraticAlgebra R a' b'), (f.toLinearMap.toMatrix (basis a b) (basis a' b')).mulVec ∘ (basis a b).equivFun = (basis a' b').equivFun ∘ f := by
                        intro a b a' b' f
                        exact funext fun x ↦ LinearMap.toMatrix_mulVec_repr (basis a b) (basis a' b') f.toLinearMap x
                    rw [← h2, isRegular_iff_mem_nonZeroDivisors,
                    ← Matrix.nonsingular_iff_det_mem_nonZeroDivisors, ← Matrix.isLeftRegular_iff_nonsingular,
                    Matrix.isLeftRegular_iff_mulVec_injective,
                    ← Function.Injective.of_comp_iff' _ (basis a b).equivFun.bijective,
                    ← (basis a' b').equivFun.injective.of_comp_iff, h3]
                have h := (h9 f).mpr hf
                simpa [h.right.mul_right_eq_zero_iff, sub_eq_zero] using congr(im $(h8 f))
            rw [← re_smul_add_im_smul x]
            simp [h12 f hf, mul_comm]
        rw [star_eq, map_sub, AlgHom.commutes, star_eq (f x), h13 f hf]
    apply algebraMap_injective
    rw [algebraMap_norm_eq_mul_star, ← h14 f hf, ← map_mul, ← algebraMap_norm_eq_mul_star,
      AlgHom.commutes]
end QuadraticAlgebra
