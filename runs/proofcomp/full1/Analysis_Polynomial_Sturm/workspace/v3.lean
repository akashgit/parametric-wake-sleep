module

public import Mathlib.Algebra.Polynomial.Sturm.Sequence
public import Mathlib.Analysis.Polynomial.CauchyIndex

import Mathlib.Analysis.Polynomial.Order

open List RatFunc Set SignType Topology
open scoped Finset

public noncomputable section

namespace Polynomial

variable {a b : ℝ} {p : ℝ[X]} (q : ℝ[X])

theorem sv_ci (hab : a ≤ b) (h : ∀ s ∈ sturmSeq p q, eval a s ≠ 0 ∧ eval b s ≠ 0) :
    cauchyIndex (q.toRatFunc / p.toRatFunc) a b =
      sturmSignVariations p q (sign ∘ eval a) - sturmSignVariations p q (sign ∘ eval b) := by
  simp only [sturmSignVariations, ← List.map_map, signVariations_map_sign]
  induction p, q using sturmSeq.induct with
  | case1 => simp
  | case2 p q hp ih =>
    rcases eq_or_ne q 0 with rfl | hq
    · simp [sturmSeq_cons hp]
    simp only [sturmSeq_cons hp, sturmSeq_cons hq, forall_mem_cons, map_cons] at h ih ⊢
    obtain ⟨⟨hpa, hpb⟩, h⟩ := h
    have hsign {x y : ℝ} (hx : x ≠ 0) (hy : y ≠ 0) :
        2 * (if sign x = sign y then 0 else 1 : ℤ) = 1 - sign (x * y) := by
      rcases hx.lt_or_gt with hx | hx <;> rcases hy.lt_or_gt with hy | hy <;>
        simp [sign_mul, sign_neg, sign_pos, hx, hy]
    have : cauchyIndex ((-p % q).toRatFunc / q.toRatFunc) a b =
        -cauchyIndex (p.toRatFunc / q.toRatFunc) a b := by
      rw [← cauchyIndex_div_mod, toRatFunc, map_neg, neg_div, cauchyIndex_neg]; rfl
    rw [signVariations_cons_cons_of_ne_zero _ hpa h.1.1,
      signVariations_cons_cons_of_ne_zero _ hpb h.1.2]
    push_cast
    linarith [ih h, hsign hpa h.1.1, hsign hpb h.1.2,
      two_mul_cauchyIndex_div_add_cauchyIndex_div hab hpa h.1.1 hpb h.1.2]

theorem tq_Ioo (hab : a < b) (ha : p.eval a ≠ 0) (hb : p.eval b ≠ 0) :
    tarskiQueryOn p q (Ioo a b) = sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
      sturmSignVariations p (derivative p * q) (sign ∘ eval b) := by
  rw [tarskiQueryOn, sum_sign_eval_eq_cauchyIndex]
  generalize derivative p * q = q
  have H (y : ℝ) : ∀ᶠ x in 𝓝[≠] y, ∀ s ∈ sturmSeq p q, eval x s ≠ 0 :=
    ((eventually_eval_ne_zero_codiscrete (prod_ne_zero (zero_notMem_sturmSeq p q))).filter_mono
      (nhdsNE_le_codiscrete y)).mono fun x hx s hs h =>
        hx (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) h)
  obtain ⟨c, hc, hC⟩ := mem_nhdsGT_iff_exists_Ioc_subset.mp
    (((H a).filter_mono (nhdsGT_le_nhdsNE a)).and (Ioo_mem_nhdsGT hab))
  have A := hC ⟨hc, le_rfl⟩
  obtain ⟨d, hd, hD⟩ := mem_nhdsLT_iff_exists_Ico_subset.mp
    (((H b).filter_mono (nhdsLT_le_nhdsNE b)).and (Ioo_mem_nhdsLT A.2.2))
  have B := hD ⟨le_rfl, hd⟩
  have E {x} (hx : ∀ s ∈ sturmSeq p q, eval x s ≠ 0) := fun h =>
    hx p (mem_sturmSeq_self (by aesop)) (eval_eq_zero_of_dvd_of_eval_eq_zero (denom_div_dvd q p) h)
  rw [signVariations_sturmSeq_congr ha A.1 fun s hs h =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_le hc.le] at hx
        rcases hx.1.eq_or_lt with rfl | e
        exacts [h, (hC ⟨e, hx.2⟩).1 s hs],
    signVariations_sturmSeq_congr hb B.1 fun s hs h =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_ge hd.le] at hx
        rcases hx.2.eq_or_lt with rfl | e
        exacts [h, (hD ⟨hx.1, e⟩).1 s hs],
    cauchyIndex_congr_of_eval_denom_ne_zero (Ioo_subset_Ioo hc.le hd.le)
      (fun x hx => E (hC hx).1) fun x hx => E (hD hx).1]
  exact sv_ci _ B.2.1.le fun s hs => ⟨A.1 s hs, B.1 s hs⟩

theorem tq_Ioi (ha : p.eval a ≠ 0) :
    tarskiQueryOn p q (Ioi a) = sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
      sturmSignVariations p (derivative p * q) (sign ∘ leadingCoeff) := by
  obtain ⟨c, hc⟩ := exists_max_root _ (prod_ne_zero (zero_notMem_sturmSeq p (derivative p * q)))
  obtain ⟨b, hb⟩ := exists_gt (max a c)
  rw [max_lt_iff] at hb
  have R {s} (hs : s ∈ sturmSeq p (derivative p * q)) x (hx : s.IsRoot x) : x < b :=
    (hc x (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) hx)).trans_lt hb.2
  have hp := R (mem_sturmSeq_self (by aesop))
  rw [show tarskiQueryOn p q (Ioi a) = tarskiQueryOn p q (Ioo a b) from
      Finset.sum_congr (Finset.filter_congr fun x hx => by simp [hp x (by aesop)]) fun _ _ => rfl,
    tq_Ioo q hb.1 ha fun h => (hp b h).false]
  congr 1
  refine congrArg (fun l => (signVariations l : ℤ)) (map_congr_left fun s hs => ?_)
  rcases (leadingCoeff_ne_zero.mpr (ne_zero_of_mem_sturmSeq hs)).lt_or_gt with h | h
  · simp [h, sign_neg, eval_lt_zero_of_roots_lt_of_leadingCoeff_nonpos (R hs) h.le]
  · simp [h, sign_pos, zero_lt_eval_of_roots_lt_of_leadingCoeff_nonneg (R hs) h.le]

theorem card_roots_Ioo_eq_sturmSignVariations_sub {a b : ℝ} {p : ℝ[X]} (hab : a < b)
    (hpa : p.eval a ≠ 0) (hpb : p.eval b ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Ioo a b} =
      sturmSignVariations p (derivative p) (sign ∘ eval a) -
        sturmSignVariations p (derivative p) (sign ∘ eval b) := by
  simpa [tarskiQueryOn] using tq_Ioo 1 hab hpa hpb

theorem card_roots_Ioi_eq_sturmSignVariations_sub {a : ℝ} {p : ℝ[X]} (hpa : p.eval a ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Ioi a} =
      sturmSignVariations p (derivative p) (sign ∘ eval a) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  simpa [tarskiQueryOn] using tq_Ioi 1 hpa

theorem card_roots_Iio_eq_sturmSignVariations_sub {b : ℝ} {p : ℝ[X]} (hpb : p.eval b ≠ 0) :
    #{x ∈ p.roots.toFinset | x ∈ Iio b} =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ eval b) := by
  have h := tq_Ioi (p := p.comp (-X)) (a := -b) (comp (-1) (-X)) (by simpa using hpb)
  rw [show derivative (p.comp (-X)) * comp (-1) (-X) = (derivative p).comp (-X) by
    simp [derivative_comp], tarskiQueryOn_comp_neg_X_Ioi] at h
  simp [tarskiQueryOn, sturmSignVariations, sturmSeq_comp_neg_X, Function.comp_def,
    Left.sign_neg] at h ⊢
  linarith

theorem card_roots_univ_eq_sturmSignVariations_sub (p : ℝ[X]) :
    #p.roots.toFinset =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  rcases eq_or_ne p 0 with rfl | hp
  · simp [sturmSignVariations]
  obtain ⟨a, ha⟩ := Infinite.exists_notMem_finset p.roots.toFinset
  have hpa : p.eval a ≠ 0 := by aesop
  rw [← Finset.card_filter_add_card_filter_not (· ∈ Iio a),
    Finset.filter_congr fun x hx => show x ∉ Iio a ↔ x ∈ Ioi a by simp; grind]
  have := card_roots_Iio_eq_sturmSignVariations_sub hpa
  have := card_roots_Ioi_eq_sturmSignVariations_sub hpa
  omega

end Polynomial
