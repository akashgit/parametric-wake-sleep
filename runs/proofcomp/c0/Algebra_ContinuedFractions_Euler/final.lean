/-
Copyright (c) 2026 Emlis. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Emlis
-/
module

public import Mathlib.Algebra.ContinuedFractions.Determinant

/-!
# Euler continued fraction

This file formalizes a transformation on generalized continued fractions over a field `K`.
It defines a map sending a generalized continued fraction to an equivalent Euler continued
fraction obtained by an explicit transformation of its coefficient stream.

## Main definitions

* `GenContFract.IsEuler` : predicate for a generalized continued fraction to be an Euler
  continued fraction.
* `GenContFract.euler` : constructs a generalized continued fraction from a head term `h`
  and a coefficient stream `ρ`.
* `GenContFract.toEuler` : transforms a generalized continued fraction to an Euler continued
  fraction.

## Main results

* `convs_euler` : explicit formula for convergents of an Euler continued fraction.
* `convs_toEuler` : equivalence of convergents between a generalized continued fraction
  and its corresponding Euler continued fraction.

## References

* {url}`https://en.wikipedia.org/wiki/Euler%27s_continued_fraction_formula`
* {cite "wall2018analytic"}[H. S. Wall, _Analytic Theory of Continued Fractions_]
-/

public section

namespace GenContFract

variable {K : Type*} [Field K]

variable {n : ℕ} {h : K} {ρ : Stream'.Seq K} {g : GenContFract K}

/-- An _Euler continued fraction_ is a generalized continued fraction of the form
$$`
  h + \cfrac{\rho_0}
            {1 - \cfrac{\rho_1}
                       {1 + \rho_1 - \cfrac{\rho_2}
                                           {1 + \rho_2 - \cfrac{\rho_3}
                                                               {1 + \rho_3 - \dots}}}}
` -/
def IsEuler (g : GenContFract K) : Prop :=
  ∀ (n : ℕ) (aₙ bₙ : K), g.s.get? n = some ⟨aₙ, bₙ⟩ -> if n = 0 then bₙ = 1 else aₙ + bₙ = 1

/-- `euler h ρ` constructs an Euler continued fraction whose coefficients are obtained
from the stream `ρ` with head term `h`. -/
def euler (h : K) (ρ : Stream'.Seq K) : GenContFract K :=
  ⟨h, ρ.enum.map fun (n, ρ) => n.casesOn ⟨ρ, 1⟩ fun _ => ⟨-ρ, 1 + ρ⟩⟩

/-- `toEuler g` is the Euler continued fraction equivalent to `g`, where `ρ₀` = `a₀ / b₀` and
`ρₙ` = `- aₙ * Bₙ₋₁ / Bₙ₊₁` for `n > 0`. -/
def toEuler (g : GenContFract K) : GenContFract K :=
  euler g.h <| g.s.enum.map fun (n, ⟨a, b⟩) =>
    n.casesOn (a / b) fun n' => - a * g.dens n' / g.dens (n' + 2)

section Translation

open Stream'.Seq

@[simp]
theorem terminatedAt_euler : (euler h ρ).TerminatedAt n ↔ ρ.TerminatedAt n := by
  simp [euler, TerminatedAt, Stream'.Seq.TerminatedAt]

@[simp]
theorem isEuler_euler : IsEuler (euler h ρ) := by
  intro n a b hn
  rcases n with _ | n'
  · simp [euler] at hn; simp [hn]
  · replace hn : ∃ ρₙ, ρ.get? (n' + 1) = some ρₙ ∧ -ρₙ = a ∧ 1 + ρₙ = b := by simp_all [euler]
    obtain ⟨ρ, _, rfl, rfl⟩ := hn
    simp

/--
This lemma shows that `IsEuler g` means that `g` is an Euler continued fraction in the sense
that there exists coefficients `ρ` such that `g = euler g.h ρ`.

It is not derived from `IsEuler.toEuler` because that lemma depends on `dens_eq_one`,
which itself requires this lemma to extract the coefficients.
-/
private theorem IsEuler.exists_euler (h : g.IsEuler) : ∃ ρ, euler g.h ρ = g := by
  use g.s.map fun ⟨a, b⟩ => a + 2 * b - 2
  ext n : 2; rfl
  rcases e : g.s.get? n with _ | ⟨a, b⟩ <;> cases n <;> simp [euler, e] <;> grind [h _ a b e]

theorem isEuler_iff_exists_euler : IsEuler g ↔ ∃ ρ, euler g.h ρ = g :=
  ⟨IsEuler.exists_euler, fun ⟨_, hρ⟩ => hρ ▸ isEuler_euler⟩

@[simp]
theorem isEuler_toEuler : IsEuler (toEuler g) := isEuler_euler

@[simp]
theorem terminatedAt_toEuler : g.toEuler.TerminatedAt n ↔ g.TerminatedAt n := by
  rw [toEuler, terminatedAt_euler, TerminatedAt]
  simp [Stream'.Seq.TerminatedAt]

end Translation

@[simp]
theorem euler_h : (euler h ρ).h = h := by rfl

@[simp]
theorem toEuler_h : g.toEuler.h = g.h := by rfl

@[simp]
theorem partNum_euler_zero : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by
  simp [partNums, euler, Function.comp_def]

@[simp]
theorem partDen_euler_zero : (euler h ρ).partDens.get? 0 = (ρ.get? 0).map (fun _ => 1) := by
  simp [partDens, euler];rfl

@[simp]
theorem partNum_euler_succ : (euler h ρ).partNums.get? (n + 1) = (ρ.get? (n + 1)).map (- ·) := by
  simp [euler, partNums]; rfl

@[simp]
theorem partDen_euler_succ : (euler h ρ).partDens.get? (n + 1) = (ρ.get? (n + 1)).map (1 + ·) := by
  simp [partDens, euler]; rfl

/-- The denominators of an Euler continued fraction are all 1. -/
@[simp]
theorem IsEuler.dens_eq_one (h : g.IsEuler) : g.dens n = 1 := by
  refine Nat.strongRecOn n fun n ih => ?_
  obtain _ | m := n
  rfl
  rcases e : g.s.get? m with _ | ⟨a, b⟩
  simp [dens_stable_of_terminated m.le_succ e, ih]
  obtain _ | k := m <;> simpa [first_den_eq, dens_recurrence, e, ih, add_comm a, add_assoc] using h _ a b e

/-- *Euler's continued fraction formula*: the convergents of an Euler continued fraction
are given by the formula
$$`
  \dfrac{A_n}{B_n} = h + \sum_{i = 0}^{n - 1} \prod_{j = 0}^i \rho_j
`
for example:

* `A₀ / B₀ = h`
* `A₁ / B₁ = h + ρ₀`
* `A₂ / B₂ = h + ρ₀ + ρ₀ * ρ₁`
* `Aₙ / Bₙ = h + ρ₀ + ρ₀ * ρ₁ + ρ₀ * ρ₁ * ρ₂ + ... + ρ₀ * ρ₁ * ρ₂ * ... * ρₙ₋₁` -/
@[wikidata Q5361532]
theorem convs_euler :
    (euler h ρ).convs n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  refine n.rec (by simp) fun n ih => ?_
  have := determinant (g := euler h ρ) (n := n)
  simp only [convs, isEuler_euler.dens_eq_one, mul_one, one_mul, div_one,
    Finset.prod_range_succ', partNum_euler_succ, partNum_euler_zero, mul_neg] at this ih ⊢
  rw [Finset.sum_range_succ, ← add_assoc, ← ih, ← sub_eq_iff_eq_add', ← neg_sub, this, neg_neg]
  congr; ext i
  cases ρ.get? (i + 1) <;> simp

/-- The transformation `toEuler` is idempotent. -/
@[simp]
protected theorem IsEuler.toEuler (hg : g.IsEuler) : g.toEuler = g := by
  rw [← hg.exists_euler.choose_spec]
  simp [toEuler]
  ext (_ | n) <;> simp [euler]

/-- The transformation `toEuler` preserves the convergents. -/
theorem convs_toEuler (hB : ∀ m, g.dens m ≠ 0) : g.toEuler.convs = g.convs := by
  funext m
  conv_lhs => simp [convs]
  refine Nat.strong_induction_on m ?_
  rintro (_ | m) _
  · simp
  rcases h : g.s.get? m with _ | ⟨a, b⟩
  · grind [nums_stable_of_terminated m.le_succ (terminatedAt_toEuler.2 h),
      convs_stable_of_terminated m.le_succ h]
  have e := (by simp [toEuler, euler, h] <;> rfl : g.toEuler.s.get? m = _)
  cases m
  · simp at e
    grind [first_num_eq h, first_den_eq h, convs, toEuler_h, first_num_eq e]
  · grind [nums_recurrence h rfl rfl, dens_recurrence h rfl rfl, convs, nums_recurrence e rfl rfl]

theorem D : g.nums n * g.dens (n + 1) - g.nums (n + 1) * g.dens n =
    ∏ i ∈ Finset.range (n + 1), -(g.partNums.get? i).getD 0 := by
  simp only [nums, dens, conts, Stream'.map, Stream'.tail, Stream'.get]
  induction n + 1
  · simp [contsAux]
  next n ih =>
    rw [Finset.prod_range_succ, ← ih]
    cases e : g.s.get? n <;> simp [partNums, e, contsAux, nextConts, nextNum, nextDen] <;> ring

theorem convs_eq_sum_of_forall_le (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    g.convs n = g.h + ∑ i ∈ Finset.range n,
      - (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) /
        (g.dens i * g.dens (i + 1)) := by
  induction n
  · simp
  rw [Finset.sum_range_succ, ← D]
  grind [convs]

theorem _root_.SimpContFract.convs_eq_sum_of_forall_le {s : SimpContFract K}
    (not_terminatedAt_n : ¬(↑s : GenContFract K).TerminatedAt n)
    (hB : ∀ m ≤ n, (↑s : GenContFract K).dens m ≠ 0) :
    (↑s : GenContFract K).convs n = (↑s : GenContFract K).h + ∑ i ∈ Finset.range n,
      (-1) ^ i / ((↑s : GenContFract K).dens i * (↑s : GenContFract K).dens (i + 1)) := by
  rw [GenContFract.convs_eq_sum_of_forall_le hB]
  congr!
  rw [← determinant, s.determinant (mt (terminated_stable (by grind)) not_terminatedAt_n)]
  ring

end GenContFract
