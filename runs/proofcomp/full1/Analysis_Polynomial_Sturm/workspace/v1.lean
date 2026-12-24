module

public import Mathlib.Algebra.Polynomial.Sturm.Sequence
public import Mathlib.Analysis.Polynomial.CauchyIndex

import Mathlib.Analysis.Polynomial.Order

open List RatFunc Set SignType Topology
open scoped Finset

public noncomputable section

namespace Polynomial

theorem sv_ci {a b : ℝ} {p q : ℝ[X]} (hab : a ≤ b)
    (h : ∀ s ∈ sturmSeq p q, s.eval a ≠ 0 ∧ s.eval b ≠ 0) :
    sturmSignVariations p q (sign ∘ eval a) - sturmSignVariations p q (sign ∘ eval b) =
      cauchyIndex (q.toRatFunc / p.toRatFunc) a b := by
  simp only [sturmSignVariations, ← map_map, signVariations_map_sign]
  induction p, q using sturmSeq.induct with
  | case1 q => simp
  | case2 p q hp ih =>
    rw [sturmSeq_cons hp] at h ⊢
    obtain ⟨hpa, hpb⟩ := h p mem_cons_self
    have ih' := ih fun s hs => h s (mem_cons_of_mem _ hs)
    rcases eq_or_ne q 0 with rfl | hq
    · simp
    rw [sturmSeq_cons hq] at h ih' ⊢
    obtain ⟨hqa, hqb⟩ := h q (mem_cons_of_mem _ mem_cons_self)
    have hmod : cauchyIndex ((-p % q).toRatFunc / q.toRatFunc) a b =
        -cauchyIndex (p.toRatFunc / q.toRatFunc) a b := by
      rw [← cauchyIndex_div_mod, toRatFunc, map_neg, neg_div, cauchyIndex_neg]
      rfl
    have hinv := two_mul_cauchyIndex_div_add_cauchyIndex_div hab hpa hqa hpb hqb
    have hsign {x y : ℝ} (hx : x ≠ 0) (hy : y ≠ 0) :
        2 * (if sign x = sign y then 0 else 1 : ℤ) = 1 - sign (x * y) := by
      rcases hx.lt_or_gt with hx | hx <;> rcases hy.lt_or_gt with hy | hy <;>
        simp [sign_mul, sign_neg, sign_pos, hx, hy]
    have ha := hsign hpa hqa
    have hb := hsign hpb hqb
    simp only [map_cons, eval_mul] at ih' hinv ⊢
    rw [signVariations_cons_cons_of_ne_zero _ hpa hqa,
      signVariations_cons_cons_of_ne_zero _ hpb hqb]
    push_cast
    linarith

theorem tq_Ioo {a b : ℝ} {p : ℝ[X]} (q : ℝ[X]) (hab : a < b) (hpa : p.eval a ≠ 0)
    (hpb : p.eval b ≠ 0) : tarskiQueryOn p q (Ioo a b) =
      sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
        sturmSignVariations p (derivative p * q) (sign ∘ eval b) := by
  rw [sum_sign_eval_eq_cauchyIndex]
  generalize derivative p * q = q
  have hp : p ≠ 0 := by rintro rfl; simp at hpa
  have hroot {s} (hs : s ∈ sturmSeq p q) {x} (hx : (sturmSeq p q).prod.eval x ≠ 0) :
      s.eval x ≠ 0 := fun h => hx (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) h)
  have hne (c : ℝ) : ∀ᶠ x in 𝓝[≠] c, (sturmSeq p q).prod.eval x ≠ 0 :=
    (eventually_eval_ne_zero_codiscrete (prod_ne_zero (zero_notMem_sturmSeq p q))).filter_mono
      (nhdsNE_le_codiscrete c)
  obtain ⟨m, ham, hmb⟩ := exists_between hab
  obtain ⟨a', haa', hIoc⟩ := mem_nhdsGT_iff_exists_Ioc_subset.mp
    (Filter.inter_mem (Ioo_mem_nhdsGT ham) ((hne a).filter_mono (nhdsGT_le_nhdsNE a)))
  obtain ⟨b', hb'b, hIco⟩ := mem_nhdsLT_iff_exists_Ico_subset.mp
    (Filter.inter_mem (Ioo_mem_nhdsLT hmb) ((hne b).filter_mono (nhdsLT_le_nhdsNE b)))
  have ha' (s) (hs : s ∈ sturmSeq p q) : s.eval a' ≠ 0 := hroot hs (hIoc ⟨haa', le_rfl⟩).2
  have hb' (s) (hs : s ∈ sturmSeq p q) : s.eval b' ≠ 0 := hroot hs (hIco ⟨le_rfl, hb'b⟩).2
  have hden {x : ℝ} (hx : p.eval x ≠ 0) : (q.toRatFunc / p.toRatFunc).denom.eval x ≠ 0 :=
    fun h => hx (eval_eq_zero_of_dvd_of_eval_eq_zero (denom_div_dvd q p) h)
  have hp_mem := mem_sturmSeq_self (q := q) hp
  rw [signVariations_sturmSeq_congr hpa ha' fun s hs hsa =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_le haa'.le] at hx
        rcases hx.1.eq_or_lt with rfl | hax
        exacts [hsa, hroot hs (hIoc ⟨hax, hx.2⟩).2],
    signVariations_sturmSeq_congr hpb hb' fun s hs hsb =>
      sign_eval_eq_of_forall_ne_zero fun x hx => by
        rw [uIcc_of_ge hb'b.le] at hx
        rcases hx.2.eq_or_lt with rfl | hxb
        exacts [hsb, hroot hs (hIco ⟨hx.1, hxb⟩).2],
    cauchyIndex_congr_of_eval_denom_ne_zero (Ioo_subset_Ioo haa'.le hb'b.le)
      (fun x hx => hden (hroot hp_mem (hIoc hx).2)) fun x hx => hden (hroot hp_mem (hIco hx).2)]
  exact (sv_ci ((hIoc ⟨haa', le_rfl⟩).1.2.trans (hIco ⟨le_rfl, hb'b⟩).1.1).le
    fun s hs => ⟨ha' s hs, hb' s hs⟩).symm

theorem tq_Ioi {a : ℝ} {p : ℝ[X]} (q : ℝ[X]) (ha : p.eval a ≠ 0) :
    tarskiQueryOn p q (Ioi a) = sturmSignVariations p (derivative p * q) (sign ∘ eval a) -
      sturmSignVariations p (derivative p * q) (sign ∘ leadingCoeff) := by
  have hp : p ≠ 0 := by rintro rfl; simp at ha
  have hp_mem : p ∈ sturmSeq p (derivative p * q) := mem_sturmSeq_self hp
  have hprod : (sturmSeq p (derivative p * q)).prod ≠ 0 :=
    prod_ne_zero (zero_notMem_sturmSeq _ _)
  obtain ⟨c, hc⟩ := (insert a (sturmSeq p (derivative p * q)).prod.roots.toFinset).bddAbove
  set b := c + 1
  have hab : a < b := (hc (by simp)).trans_lt (lt_add_one c)
  have hroot {s : ℝ[X]} (hs : s ∈ sturmSeq p (derivative p * q)) (x : ℝ) (hx : s.IsRoot x) :
      x < b := by
    refine (hc ?_).trans_lt (lt_add_one c)
    exact Finset.mem_coe.mpr <| Finset.mem_insert_of_mem <| Multiset.mem_toFinset.mpr <|
      (mem_roots hprod).mpr (eval_eq_zero_of_dvd_of_eval_eq_zero (dvd_prod hs) hx)
  have hpb : p.eval b ≠ 0 := fun h => (hroot hp_mem b h).false
  have hsign {s : ℝ[X]} (hs : s ∈ sturmSeq p (derivative p * q)) :
      sign (s.eval b) = sign s.leadingCoeff := by
    rcases (leadingCoeff_ne_zero.mpr (ne_zero_of_mem_sturmSeq hs)).lt_or_gt with h | h
    · rw [sign_neg h, sign_neg (eval_lt_zero_of_roots_lt_of_leadingCoeff_nonpos (hroot hs) h.le)]
    · rw [sign_pos h, sign_pos (zero_lt_eval_of_roots_lt_of_leadingCoeff_nonneg (hroot hs) h.le)]
  have hV : sturmSignVariations p (derivative p * q) (sign ∘ eval b) =
      sturmSignVariations p (derivative p * q) (sign ∘ leadingCoeff) :=
    congrArg (fun l => (signVariations l : ℤ)) (map_congr_left fun s hs => hsign hs)
  have hT : tarskiQueryOn p q (Ioi a) = tarskiQueryOn p q (Ioo a b) := by
    refine Finset.sum_congr (Finset.filter_congr fun x hx => ?_) fun _ _ => rfl
    simp [hroot hp_mem x (mem_roots'.mp (Multiset.mem_toFinset.mp hx)).2]
  rw [hT, tq_Ioo q hab ha hpb, hV]

theorem tq_Iio {b : ℝ} {p : ℝ[X]} (q : ℝ[X]) (hb : p.eval b ≠ 0) :
    tarskiQueryOn p q (Iio b) =
      sturmSignVariations p (derivative p * q) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p * q) (sign ∘ eval b) := by
  have h := tq_Ioi (p := p.comp (-X)) ((-q).comp (-X)) (a := -b) (by simpa using hb)
  have hd : derivative (p.comp (-X)) * (-q).comp (-X) = (derivative p * q).comp (-X) := by
    simp [derivative_comp, mul_comp]
  have hT : tarskiQueryOn p (-q) (Iio b) = -tarskiQueryOn p q (Iio b) := by
    simp [tarskiQueryOn, Left.sign_neg]
  rw [hd, tarskiQueryOn_comp_neg_X_Ioi, hT, neg_eq_iff_eq_neg, neg_sub, sturmSignVariations,
    sturmSignVariations, sturmSeq_comp_neg_X, List.map_map, List.map_map] at h
  simpa [Function.comp_def] using h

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
  simpa [tarskiQueryOn] using tq_Iio 1 hpb

theorem card_roots_univ_eq_sturmSignVariations_sub (p : ℝ[X]) :
    #p.roots.toFinset =
      sturmSignVariations p (derivative p) (fun s => sign ((-1) ^ s.natDegree * s.leadingCoeff)) -
        sturmSignVariations p (derivative p) (sign ∘ leadingCoeff) := by
  rcases eq_or_ne p 0 with rfl | hp
  · simp [sturmSignVariations]
  obtain ⟨a, ha⟩ := Infinite.exists_notMem_finset p.roots.toFinset
  have hpa : p.eval a ≠ 0 := fun h => ha (Multiset.mem_toFinset.mpr ((mem_roots hp).mpr h))
  have h1 := card_roots_Iio_eq_sturmSignVariations_sub hpa
  have h2 := card_roots_Ioi_eq_sturmSignVariations_sub hpa
  have h3 := Finset.filter_card_add_filter_neg_card_eq_card (s := p.roots.toFinset) (· ∈ Iio a)
  have h4 : {x ∈ p.roots.toFinset | x ∉ Iio a} = {x ∈ p.roots.toFinset | x ∈ Ioi a} :=
    Finset.filter_congr fun x hx => by grind
  rw [h4] at h3
  omega

end Polynomial
