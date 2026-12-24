/-
Copyright (c) 2026 Tomaz Mascarenhas. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Tomaz Mascarenhas, Pedro Saccomani, Sarah Pereira
-/
module

public import Mathlib.Algebra.Polynomial.Sturm.Sequence
public import Mathlib.Analysis.Polynomial.CauchyIndex

import Mathlib.Analysis.Polynomial.Order

/-!
# Sturm's theorem and the Sturm–Tarski theorem

Sturm's theorem counts the distinct real roots of a polynomial `p` in an interval `(a, b)`: their
number is the number of sign variations of the Sturm sequence of `p` and `p'` at `a` minus the
number at `b`. The Sturm–Tarski theorem generalises this to the _Tarski query_ of a second
polynomial `q`, the sum of the signs of `q` at the roots of `p` in `(a, b)`, using the Sturm
sequence of `p` and `p' * q`.

## Main results

* `Polynomial.signVariations_sturmSeq_sub_eq_cauchyIndex`: the number of sign variations of the
  Sturm sequence of `p` and `q` at `a` minus the number at `b` is the Cauchy index of `q / p` on
  `(a, b)`.
* `Polynomial.tarskiQueryOn_Ioo_eq_sturmSignVariations_sub`: the Sturm–Tarski theorem on a bounded
  interval.
* `Polynomial.card_roots_Ioo_eq_sturmSignVariations_sub`: Sturm's theorem on a bounded interval.

## Implementation notes

Both theorems only require that `p` does not vanish at `a` and `b`. In particular `p` need not be
squarefree, and roots are counted without multiplicity.

The results involving a Cauchy index on an interval are stated over `ℝ`, like the lemmas of
`Mathlib/Analysis/Polynomial/CauchyIndex.lean` they rely on. They should generalise to real closed
fields.

## References

* {cite "basu2006"}[S. Basu, R. Pollack, M.-F. Roy, _Algorithms in Real Algebraic Geometry_]
* {cite "li2014"}[W. Li, _The Sturm–Tarski Theorem_]
-/

open List RatFunc Set SignType Topology
open scoped Finset

public noncomputable section

namespace Polynomial

/-- *Sturm's theorem*: if `p` does not vanish at `a` and `b`, the number of distinct roots of `p`
in `(a, b)` is the number of sign variations of the Sturm sequence of `p` and `p'` at `a` minus
the number at `b`. -/
theorem card_roots_Ioo_eq_sturmSignVariations_sub {a b : ℝ} {p : ℝ[X]} (hab : a < b)
    (hpa : p.eval a ≠ 0) (hpb : p.eval b ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Ioo a b} =
      sturmSignVariations p (derivative p) (sign ∘ eval a) -
        sturmSignVariations p (derivative p) (sign ∘ eval b) := by
  trans cauchyIndex ((derivative p).toRatFunc / p.toRatFunc) a b
  · simpa using sum_sign_eval_eq_cauchyIndex p 1 a b
  generalize derivative p = q
  have hne c : ∀ᶠ x in 𝓝[≠] c, ∀ s ∈ sturmSeq p q, s.eval x ≠ 0 :=
    ((eventually_eval_ne_zero_codiscrete (List.prod_ne_zero (zero_notMem_sturmSeq p q))).filter_mono
      (nhdsNE_le_codiscrete c)).mono fun x hx s hs h =>
        hx (eval_eq_zero_of_dvd_of_eval_eq_zero (List.dvd_prod hs) h)
  obtain ⟨d, hd, hI⟩ := mem_nhdsLT_iff_exists_Ico_subset.1
    (((hne b).filter_mono (nhdsLT_le_nhdsNE b)).and (Ioo_mem_nhdsLT hab))
  have hb := hI ⟨le_rfl, hd⟩
  obtain ⟨c, hc, hJ⟩ := mem_nhdsGT_iff_exists_Ioc_subset.1
    (((hne a).filter_mono (nhdsGT_le_nhdsNE a)).and (Ioo_mem_nhdsGT hb.2.1))
  have ha := hJ ⟨hc, le_rfl⟩
  have hD {x} (hx : ∀ s ∈ sturmSeq p q, s.eval x ≠ 0) :=
    mt (eval_eq_zero_of_dvd_of_eval_eq_zero (denom_div_dvd q p))
      (hx p (mem_sturmSeq_self (by rintro rfl; simp at hpa)))
  rw [cauchyIndex_congr_of_eval_denom_ne_zero (Ioo_subset_Ioo hc.le hd.le)
      (fun x hx => hD (hJ hx).1) fun x hx => hD (hI hx).1,
    signVariations_sturmSeq_congr hpa ha.1 fun s hs h =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_le hc.le] at hx
        rcases hx.1.eq_or_lt with rfl | h'
        exacts [h, (hJ ⟨h', hx.2⟩).1 s hs],
    signVariations_sturmSeq_congr hpb hb.1 fun s hs h =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_ge hd.le] at hx
        rcases hx.2.eq_or_lt with rfl | h'
        exacts [h, (hI ⟨hx.1, h'⟩).1 s hs]]
  have H := fun s hs => And.intro (ha.1 s hs) (hb.1 s hs)
  have hcd := ha.2.2.le
  clear * - H hcd
  have hsign {x y : ℝ} (hx : x ≠ 0) (hy : y ≠ 0) :
      2 * (if sign x = sign y then 0 else 1 : ℤ) = 1 - sign (x * y) := by
    cases hx.lt_or_gt <;> cases hy.lt_or_gt <;> simp [sign_mul, sign_neg, sign_pos, *]
  simp only [sturmSignVariations, ← List.map_map, signVariations_map_sign]
  induction p, q using sturmSeq.induct with
  | case1 => simp
  | case2 p q hp ih =>
    rw [sturmSeq_cons hp] at H ⊢
    obtain rfl | hq := eq_or_ne q 0
    · simp
    have ih := ih fun s hs => H s (by simp [hs])
    rw [sturmSeq_cons hq] at H ih ⊢
    obtain ⟨hpa, hpb⟩ := H p (by simp)
    obtain ⟨hqa, hqb⟩ := H q (by simp)
    have hinv := two_mul_cauchyIndex_div_add_cauchyIndex_div hcd hpa hqa hpb hqb
    rw [← cauchyIndex_div_mod] at ih
    simp only [map_cons, eval_mul, toRatFunc, map_neg, neg_div, cauchyIndex_neg, Pi.neg_apply,
      signVariations_cons_cons_of_ne_zero _ hpa hqa,
      signVariations_cons_cons_of_ne_zero _ hpb hqb] at ih hinv ⊢
    push_cast
    linarith [hsign hpa hqa, hsign hpb hqb]

/-! ### Infinite versions -/

/-- If `p` does not vanish at `a`, the number of distinct roots of `p` in `(a, +∞)` is the number of
sign variations of the Sturm sequence of `p` and `p'` at `a` minus the number at `+∞`. The sign of
an entry `s` at `+∞` is that of `s.leadingCoeff`. -/
theorem card_roots_Ioi_eq_sturmSignVariations_sub {a : ℝ} {p : ℝ[X]} (hpa : p.eval a ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Ioi a} =
      sturmSignVariations p (derivative p) (sign ∘ eval a) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  have hm : p ∈ sturmSeq p (derivative p) := mem_sturmSeq_self fun h => by simp_all
  obtain ⟨c, hc⟩ := exists_max_root _ (List.prod_ne_zero (zero_notMem_sturmSeq p (derivative p)))
  have hr {s} (hs : s ∈ sturmSeq p (derivative p)) x (hx : s.IsRoot x) : x < max a c + 1 := by
    linarith [le_max_right a c, hc x (hx.dvd (List.dvd_prod hs))]
  rw [Finset.filter_congr fun x hx => (?_ : x ∈ Ioi a ↔ x ∈ Ioo a (max a c + 1)),
    card_roots_Ioo_eq_sturmSignVariations_sub (by linarith [le_max_left a c]) hpa
      fun h => (hr hm _ h).false]
  · unfold sturmSignVariations
    congr 3
    refine List.map_congr_left fun s hs => ?_
    obtain h | h := (leadingCoeff_ne_zero.2 (ne_zero_of_mem_sturmSeq hs)).lt_or_gt <;>
      simp [h, h.le, eval_lt_zero_of_roots_lt_of_leadingCoeff_nonpos (hr hs),
        zero_lt_eval_of_roots_lt_of_leadingCoeff_nonneg (hr hs)]
  · simp_all [hr hm x]

theorem card_roots_Iio_eq_sturmSignVariations_sub {b : ℝ} {p : ℝ[X]} (hpb : p.eval b ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Iio b} =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ eval b) := by
  obtain ⟨c, k⟩ := (insert b (sturmSeq p (derivative p)).prod.roots.toFinset).bddBelow
  have R {s} (j : s ∈ sturmSeq p (derivative p)) (x) (i : IsRoot s x) : c - 1 < x :=
    (sub_one_lt c).trans_le <| k <| Finset.mem_insert_of_mem <| Multiset.mem_toFinset.2 <|
      (mem_roots (List.prod_ne_zero (zero_notMem_sturmSeq _ _))).2 (i.dvd (List.dvd_prod j))
  have m : p ∈ sturmSeq p (derivative p) := mem_sturmSeq_self (by rintro rfl; simp at hpb)
  convert card_roots_Ioo_eq_sturmSignVariations_sub ((sub_one_lt c).trans_le (k (by simp)))
    (fun h => (R m _ h).false) hpb using 2
  · congr 1
    exact Finset.filter_congr fun x i => by simp [R m x (isRoot_of_mem_roots (by simpa using i))]
  refine congrArg (fun l => (signVariations l : ℤ)) (List.map_congr_left fun s j => ?_)
  have H (x) (i : (s.comp (-X)).IsRoot x) : x < 1 - c := by
    linarith [R j (-x) (by simpa using i)]
  simp only [Function.comp_apply, show s.eval (c - 1) = (s.comp (-X)).eval (1 - c) by simp,
    ← comp_neg_X_leadingCoeff_eq]
  obtain h | h := (show (s.comp (-X)).leadingCoeff ≠ 0 by
    simp [ne_zero_of_mem_sturmSeq j]).lt_or_gt <;>
  simp only [h, h.le, sign_neg, sign_pos, eval_lt_zero_of_roots_lt_of_leadingCoeff_nonpos H,
    zero_lt_eval_of_roots_lt_of_leadingCoeff_nonneg H]

/-- The number of distinct roots of `p` is the number of sign variations of the Sturm sequence of
`p` and `p'` at `-∞` minus the number at `+∞`. The sign of an entry `s` is that of
`(-1) ^ s.natDegree * s.leadingCoeff` at `-∞` and that of `s.leadingCoeff` at `+∞`. -/
theorem card_roots_univ_eq_sturmSignVariations_sub (p : ℝ[X]) :
    #p.roots.toFinset =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  obtain rfl | hp := eq_or_ne p 0
  · simp [sturmSignVariations]
  obtain ⟨a, ha⟩ := Infinite.exists_notMem_finset p.roots.toFinset
  simp [hp] at ha
  rw [← sub_add_sub_cancel _ (sturmSignVariations p (derivative p) (sign ∘ eval a)),
    ← card_roots_Iio_eq_sturmSignVariations_sub ha, ← card_roots_Ioi_eq_sturmSignVariations_sub ha]
  norm_cast
  rw [← Finset.card_filter_add_card_filter_not (· ∈ Iio a)]
  congr 2
  ext
  simp [hp]
  grind

end Polynomial
