/-
Copyright (c) 2026 Tomaz Mascarenhas. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Tomaz Mascarenhas, Pedro Saccomani, Sarah Pereira
-/
module

public import Mathlib.Algebra.Polynomial.Sturm.Sequence
public import Mathlib.Analysis.Polynomial.CauchyIndex

import Mathlib.Analysis.Polynomial.Order

open List RatFunc Set SignType
open scoped Finset

public section

namespace Polynomial

private theorem signVariations_sturmSeq_sub_eq_cauchyIndex_of_forall_ne_zero {a b : ℝ}
    {p q : ℝ[X]} (hab : a ≤ b) (h : ∀ s ∈ sturmSeq p q, s.eval a ≠ 0 ∧ s.eval b ≠ 0) :
    sturmSignVariations p q (sign ∘ eval a) - sturmSignVariations p q (sign ∘ eval b) =
      cauchyIndex (q.toRatFunc / p.toRatFunc) a b := by
  have hs {x y : ℝ} (hx : x ≠ 0) (hy : y ≠ 0) :
      2 * (if sign x = sign y then 0 else 1 : ℤ) = 1 - sign (x * y) := by
    rcases hx.lt_or_gt with hx | hx <;> rcases hy.lt_or_gt with hy | hy <;>
      simp [sign_mul, sign_neg, sign_pos, hx, hy]
  simp only [sturmSignVariations, ← List.map_map, signVariations_map_sign]
  induction p, q using sturmSeq.induct with
  | case1 => simp
  | case2 p q hp ih =>
    rw [sturmSeq_cons hp] at *
    rcases eq_or_ne q 0 with rfl | hq
    · simp
    have ih := ih fun s hs => h s (mem_cons_of_mem _ hs)
    rw [sturmSeq_cons hq] at *
    have ⟨hpa, hpb⟩ := h p (by simp)
    have ⟨hqa, hqb⟩ := h q (by simp)
    have := hs hpa hqa
    have := hs hpb hqb
    have := two_mul_cauchyIndex_div_add_cauchyIndex_div hab hpa hqa hpb hqb
    have : cauchyIndex ((-p % q).toRatFunc / q.toRatFunc) a b =
        -cauchyIndex (p.toRatFunc / q.toRatFunc) a b := by
      rw [← cauchyIndex_div_mod, toRatFunc, map_neg, neg_div, cauchyIndex_neg]; rfl
    simp only [map_cons, eval_mul, signVariations_cons_cons_of_ne_zero _ hpa hqa,
      signVariations_cons_cons_of_ne_zero _ hpb hqb] at *
    push_cast
    linarith

theorem signVariations_sturmSeq_sub_eq_cauchyIndex {a b : ℝ} {p : ℝ[X]} (q : ℝ[X])
    (hab : a < b) (hpa : p.eval a ≠ 0) (hpb : p.eval b ≠ 0) :
    sturmSignVariations p q (sign ∘ eval a) - sturmSignVariations p q (sign ∘ eval b) =
      cauchyIndex (q.toRatFunc / p.toRatFunc) a b := by
  have hp := mem_sturmSeq_self (p := p) (q := q) (by rintro rfl; simp at hpa)
  have hr {s : ℝ[X]} (hs : s ∣ (sturmSeq p q).prod) {x} :
      (sturmSeq p q).prod.eval x ≠ 0 → s.eval x ≠ 0 :=
    mt (eval_eq_zero_of_dvd_of_eval_eq_zero hs)
  have hne c := (eventually_eval_ne_zero_codiscrete
    (prod_ne_zero (zero_notMem_sturmSeq p q))).filter_mono (nhdsNE_le_codiscrete c)
  obtain ⟨a', ha, hA⟩ := mem_nhdsGT_iff_exists_Ioc_subset.1
    (Filter.inter_mem (Ioo_mem_nhdsGT hab) ((hne a).filter_mono (nhdsGT_le_nhdsNE a)))
  have h1 := hA ⟨ha, le_rfl⟩
  obtain ⟨b', hb, hB⟩ := mem_nhdsLT_iff_exists_Ico_subset.1
    (Filter.inter_mem (Ioo_mem_nhdsLT h1.1.2) ((hne b).filter_mono (nhdsLT_le_nhdsNE b)))
  have h2 := hB ⟨le_rfl, hb⟩
  have ha' s (hs : s ∈ sturmSeq p q) : s.eval a' ≠ 0 := hr (dvd_prod hs) h1.2
  have hb' s (hs : s ∈ sturmSeq p q) : s.eval b' ≠ 0 := hr (dvd_prod hs) h2.2
  have hVa := signVariations_sturmSeq_congr hpa ha' fun s hs hsa =>
    sign_eval_eq_of_forall_ne_zero fun x hx => by
      rw [uIcc_of_le ha.le] at hx; rcases hx.1.eq_or_lt with rfl | h
      exacts [hsa, hr (dvd_prod hs) (hA ⟨h, hx.2⟩).2]
  have hVb := signVariations_sturmSeq_congr hpb hb' fun s hs hsb =>
    sign_eval_eq_of_forall_ne_zero fun x hx => by
      rw [uIcc_of_ge hb.le] at hx; rcases hx.2.eq_or_lt with rfl | h
      exacts [hsb, hr (dvd_prod hs) (hB ⟨hx.1, h⟩).2]
  have hd := (denom_div_dvd q p).trans (dvd_prod hp)
  rw [hVa, hVb, cauchyIndex_congr_of_eval_denom_ne_zero (Ioo_subset_Ioo ha.le hb.le)
    (fun x hx => hr hd (hA hx).2) fun x hx => hr hd (hB hx).2]
  exact signVariations_sturmSeq_sub_eq_cauchyIndex_of_forall_ne_zero h2.1.1.le fun s hs =>
    ⟨ha' s hs, hb' s hs⟩

theorem tarskiQueryOn_Ioo_eq_sturmSignVariations_sub {a b : ℝ} {p : ℝ[X]} (q : ℝ[X])
    (hab : a < b) (hpa : p.eval a ≠ 0) (hpb : p.eval b ≠ 0) :
    tarskiQueryOn p q (Ioo a b) =
      sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
        sturmSignVariations p (derivative p * q) (sign ∘ eval b) :=
  (sum_sign_eval_eq_cauchyIndex p q a b).trans
    (signVariations_sturmSeq_sub_eq_cauchyIndex _ hab hpa hpb).symm

theorem card_roots_Ioo_eq_sturmSignVariations_sub {a b : ℝ} {p : ℝ[X]} (hab : a < b)
    (hpa : p.eval a ≠ 0) (hpb : p.eval b ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Ioo a b} =
      sturmSignVariations p (derivative p) (sign ∘ eval a) -
        sturmSignVariations p (derivative p) (sign ∘ eval b) := by
  simpa [tarskiQueryOn] using tarskiQueryOn_Ioo_eq_sturmSignVariations_sub 1 hab hpa hpb

theorem tarskiQueryOn_Ioi_eq_sturmSignVariations_sub {a : ℝ} {p : ℝ[X]} (q : ℝ[X])
    (ha : p.eval a ≠ 0) :
    tarskiQueryOn p q (Ioi a) =
      sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
        sturmSignVariations p (derivative p * q) (sign ∘ leadingCoeff) := by
  have hp := mem_sturmSeq_self (p := p) (q := derivative p * q) (by rintro rfl; simp at ha)
  obtain ⟨c, hc⟩ := (insert a (sturmSeq p (derivative p * q)).prod.roots.toFinset).bddAbove
  have hr {s} (hs : s ∈ sturmSeq p (derivative p * q)) x (hx : s.IsRoot x) : x < c + 1 :=
    (hc (Finset.mem_insert_of_mem (Multiset.mem_toFinset.2 ((mem_roots (prod_ne_zero
      (zero_notMem_sturmSeq _ _))).2 (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) hx))))).trans_lt
      (lt_add_one c)
  convert tarskiQueryOn_Ioo_eq_sturmSignVariations_sub q ((hc (by simp)).trans_lt (lt_add_one c))
    ha fun h => (hr hp _ h).false using 1
  · exact Finset.sum_congr (Finset.filter_congr fun x hx => by
      simp [hr hp x (isRoot_of_mem_roots (Multiset.mem_toFinset.1 hx))]) fun _ _ => rfl
  · congr 1
    exact congrArg (fun l => (signVariations l : ℤ)) (map_congr_left fun s hs =>
      (leadingCoeff_ne_zero.2 (ne_zero_of_mem_sturmSeq hs)).lt_or_gt.elim
        (fun h => (sign_neg h).trans (sign_neg
          (eval_lt_zero_of_roots_lt_of_leadingCoeff_nonpos (hr hs) h.le)).symm)
        fun h => (sign_pos h).trans (sign_pos
          (zero_lt_eval_of_roots_lt_of_leadingCoeff_nonneg (hr hs) h.le)).symm)

theorem card_roots_Ioi_eq_sturmSignVariations_sub {a : ℝ} {p : ℝ[X]} (hpa : p.eval a ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Ioi a} =
      sturmSignVariations p (derivative p) (sign ∘ eval a) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  simpa [tarskiQueryOn] using tarskiQueryOn_Ioi_eq_sturmSignVariations_sub 1 hpa

theorem tarskiQueryOn_Iio_eq_sturmSignVariations_sub {b : ℝ} {p : ℝ[X]} (q : ℝ[X])
    (hb : p.eval b ≠ 0) :
    tarskiQueryOn p q (Iio b) =
      sturmSignVariations p (derivative p * q)
        (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p * q) (sign ∘ eval b) := by
  have h := tarskiQueryOn_Ioi_eq_sturmSignVariations_sub (p := p.comp (-X)) ((-q).comp (-X))
    (a := -b) (by simpa using hb)
  simp only [show derivative (p.comp (-X)) * (-q).comp (-X) = (derivative p * q).comp (-X) by
    simp [derivative_comp, mul_comp], tarskiQueryOn_comp_neg_X_Ioi, sturmSignVariations,
    sturmSeq_comp_neg_X] at h
  simpa [tarskiQueryOn, Left.sign_neg, neg_eq_iff_eq_neg, Function.comp_def] using h

theorem card_roots_Iio_eq_sturmSignVariations_sub {b : ℝ} {p : ℝ[X]} (hpb : p.eval b ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Iio b} =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ eval b) := by
  simpa [tarskiQueryOn] using tarskiQueryOn_Iio_eq_sturmSignVariations_sub 1 hpb

theorem tarskiQueryOn_univ_eq_sturmSignVariations_sub (p q : ℝ[X]) :
    tarskiQueryOn p q univ =
      sturmSignVariations p (derivative p * q)
        (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p * q) (sign ∘ leadingCoeff) := by
  rcases eq_or_ne p 0 with rfl | hp
  · simp [tarskiQueryOn, sturmSignVariations]
  obtain ⟨a, ha⟩ := Infinite.exists_notMem_finset p.roots.toFinset
  have hpa : p.eval a ≠ 0 := by simpa [hp] using ha
  have : tarskiQueryOn p q univ = tarskiQueryOn p q (Iio a) + tarskiQueryOn p q (Ioi a) := by
    simp only [tarskiQueryOn, mem_univ, Finset.filter_true, mem_Iio, mem_Ioi]
    rw [← Finset.sum_filter_add_sum_filter_not _ (· < a)]
    congr 2
    exact Finset.filter_congr fun x hx => by grind
  rw [this, tarskiQueryOn_Iio_eq_sturmSignVariations_sub q hpa,
    tarskiQueryOn_Ioi_eq_sturmSignVariations_sub q hpa]
  ring

theorem card_roots_univ_eq_sturmSignVariations_sub (p : ℝ[X]) :
    #p.roots.toFinset =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  simpa [tarskiQueryOn] using tarskiQueryOn_univ_eq_sturmSignVariations_sub p 1
