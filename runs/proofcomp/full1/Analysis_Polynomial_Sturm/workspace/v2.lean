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
    sturmSignVariations p q (sign ∘ eval a) - sturmSignVariations p q (sign ∘ eval b) =
      cauchyIndex (q.toRatFunc / p.toRatFunc) a b := by
  simp only [sturmSignVariations]
  rw [← map_map, ← map_map, signVariations_map_sign, signVariations_map_sign]
  induction p, q using sturmSeq.induct with
  | case1 => simp
  | case2 p q hp ih =>
    rw [sturmSeq_cons hp] at h ⊢
    obtain ⟨hpa, hpb⟩ := h p mem_cons_self
    rcases eq_or_ne q 0 with rfl | hq
    · simp
    have ih := ih fun s hs => h s (mem_cons_of_mem _ hs)
    rw [sturmSeq_cons hq] at h ih ⊢
    obtain ⟨hqa, hqb⟩ := h q (mem_cons_of_mem _ mem_cons_self)
    have hsign {x y : ℝ} (hx : x ≠ 0) (hy : y ≠ 0) :
        2 * (if sign x = sign y then 0 else 1 : ℤ) = 1 - sign (x * y) := by
      rcases hx.lt_or_gt with hx | hx <;> rcases hy.lt_or_gt with hy | hy <;>
        simp [sign_mul, sign_neg, sign_pos, hx, hy]
    have : cauchyIndex ((-p % q).toRatFunc / q.toRatFunc) a b =
        -cauchyIndex (p.toRatFunc / q.toRatFunc) a b := by
      rw [← cauchyIndex_div_mod, toRatFunc, map_neg, neg_div, cauchyIndex_neg]; rfl
    have := two_mul_cauchyIndex_div_add_cauchyIndex_div hab hpa hqa hpb hqb
    simp only [map_cons, eval_mul] at *
    rw [signVariations_cons_cons_of_ne_zero _ hpa hqa,
      signVariations_cons_cons_of_ne_zero _ hpb hqb]
    push_cast
    linarith [hsign hpa hqa, hsign hpb hqb]

theorem tq_Ioo (hab : a < b) (hpa : p.eval a ≠ 0) (hpb : p.eval b ≠ 0) :
    tarskiQueryOn p q (Ioo a b) = sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
      sturmSignVariations p (derivative p * q) (sign ∘ eval b) := by
  rw [tarskiQueryOn, sum_sign_eval_eq_cauchyIndex]
  generalize derivative p * q = q
  have hne (c : ℝ) : ∀ᶠ x in 𝓝[≠] c, ∀ s ∈ sturmSeq p q, eval x s ≠ 0 :=
    ((eventually_eval_ne_zero_codiscrete (prod_ne_zero (zero_notMem_sturmSeq p q))).filter_mono
      (nhdsNE_le_codiscrete c)).mono fun x hx s hs h =>
        hx (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) h)
  obtain ⟨a', haa', hIoc⟩ := mem_nhdsGT_iff_exists_Ioc_subset.mp
    (((hne a).filter_mono (nhdsGT_le_nhdsNE a)).and (Ioo_mem_nhdsGT hab))
  have ha' := hIoc ⟨haa', le_rfl⟩
  obtain ⟨b', hb'b, hIco⟩ := mem_nhdsLT_iff_exists_Ico_subset.mp
    (((hne b).filter_mono (nhdsLT_le_nhdsNE b)).and (Ioo_mem_nhdsLT ha'.2.2))
  have hb' := hIco ⟨le_rfl, hb'b⟩
  have hden {x} (hx : ∀ s ∈ sturmSeq p q, eval x s ≠ 0) := fun h =>
    hx p (mem_sturmSeq_self (by aesop)) (eval_eq_zero_of_dvd_of_eval_eq_zero (denom_div_dvd q p) h)
  rw [signVariations_sturmSeq_congr hpa ha'.1 fun s hs hsa =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_le haa'.le] at hx
        rcases hx.1.eq_or_lt with rfl | h
        exacts [hsa, (hIoc ⟨h, hx.2⟩).1 s hs],
    signVariations_sturmSeq_congr hpb hb'.1 fun s hs hsb =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_ge hb'b.le] at hx
        rcases hx.2.eq_or_lt with rfl | h
        exacts [hsb, (hIco ⟨hx.1, h⟩).1 s hs],
    cauchyIndex_congr_of_eval_denom_ne_zero (Ioo_subset_Ioo haa'.le hb'b.le)
      (fun x hx => hden (hIoc hx).1) fun x hx => hden (hIco hx).1]
  exact (sv_ci _ hb'.2.1.le fun s hs => ⟨ha'.1 s hs, hb'.1 s hs⟩).symm

theorem tq_Ioi (ha : p.eval a ≠ 0) :
    tarskiQueryOn p q (Ioi a) = sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
      sturmSignVariations p (derivative p * q) (sign ∘ leadingCoeff) := by
  obtain ⟨c, hc⟩ := exists_max_root _ (prod_ne_zero (zero_notMem_sturmSeq p (derivative p * q)))
  obtain ⟨b, hb⟩ := exists_gt (max a c)
  rw [max_lt_iff] at hb
  have hroot {s} (hs : s ∈ sturmSeq p (derivative p * q)) x (hx : s.IsRoot x) : x < b :=
    (hc x (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) hx)).trans_lt hb.2
  have hp := hroot (mem_sturmSeq_self (by aesop))
  rw [show tarskiQueryOn p q (Ioi a) = tarskiQueryOn p q (Ioo a b) from
      Finset.sum_congr (Finset.filter_congr fun x hx => by simp [hp x (by aesop)]) fun _ _ => rfl,
    tq_Ioo q hb.1 ha fun h => (hp b h).false]
  congr 1
  refine congrArg (fun l => (signVariations l : ℤ)) (map_congr_left fun s hs => ?_)
  rcases (leadingCoeff_ne_zero.mpr (ne_zero_of_mem_sturmSeq hs)).lt_or_gt with h | h
  · simp [h, sign_neg, eval_lt_zero_of_roots_lt_of_leadingCoeff_nonpos (hroot hs) h.le]
  · simp [h, sign_pos, zero_lt_eval_of_roots_lt_of_leadingCoeff_nonneg (hroot hs) h.le]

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
    simp [derivative_comp], tarskiQueryOn_comp_neg_X_Ioi, sturmSignVariations,
    sturmSignVariations, sturmSeq_comp_neg_X, map_map, map_map] at h
  simp [tarskiQueryOn, sturmSignVariations, Function.comp_def, Left.sign_neg] at h ⊢
  linarith

theorem card_roots_univ_eq_sturmSignVariations_sub (p : ℝ[X]) :
    #p.roots.toFinset =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  rcases eq_or_ne p 0 with rfl | hp
  · simp [sturmSignVariations]
  obtain ⟨a, ha⟩ := Infinite.exists_notMem_finset p.roots.toFinset
  have hpa : p.eval a ≠ 0 := by aesop
  have h1 := card_roots_Iio_eq_sturmSignVariations_sub hpa
  have h2 := card_roots_Ioi_eq_sturmSignVariations_sub hpa
  have h3 : #{x ∈ p.roots.toFinset | x ∈ Iio a} + #{x ∈ p.roots.toFinset | x ∉ Iio a} =
      #p.roots.toFinset := by exact?
  have h4 : {x ∈ p.roots.toFinset | x ∉ Iio a} = {x ∈ p.roots.toFinset | x ∈ Ioi a} :=
    Finset.filter_congr fun x hx => by simp; grind
  rw [h4] at h3
  omega

end Polynomial
