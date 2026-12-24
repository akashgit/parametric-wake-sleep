module

public import Mathlib.Algebra.ContinuedFractions.Determinant

public section

namespace GenContFract

variable {K : Type*} [Field K]

variable {n : ℕ} {h : K} {ρ : Stream'.Seq K} {g : GenContFract K}

def IsEuler (g : GenContFract K) : Prop :=
  ∀ (n : ℕ) (aₙ bₙ : K), g.s.get? n = some ⟨aₙ, bₙ⟩ -> if n = 0 then bₙ = 1 else aₙ + bₙ = 1

def euler (h : K) (ρ : Stream'.Seq K) : GenContFract K :=
  ⟨h, ρ.enum.map fun (n, ρ) => n.casesOn ⟨ρ, 1⟩ fun _ => ⟨-ρ, 1 + ρ⟩⟩

def toEuler (g : GenContFract K) : GenContFract K :=
  euler g.h <| g.s.enum.map fun (n, ⟨a, b⟩) =>
    n.casesOn (a / b) fun n' => - a * g.dens n' / g.dens (n' + 2)

open Stream'.Seq

@[simp]
theorem terminatedAt_euler : (euler h ρ).TerminatedAt n ↔ ρ.TerminatedAt n := by
  simp [euler, TerminatedAt, Stream'.Seq.TerminatedAt]

@[simp]
theorem isEuler_euler : IsEuler (euler h ρ) := by
  rintro (_ | n) a b hn <;> simp [euler] at hn <;> grind

theorem s_e0 : (euler h ρ).s.get? 0 = (ρ.get? 0).map fun ρ => ⟨ρ, 1⟩ := by
  simp only [euler, map_get?, get?_enum]; cases ρ.get? 0 <;> rfl

theorem s_es : (euler h ρ).s.get? (n + 1) = (ρ.get? (n + 1)).map fun ρ => ⟨-ρ, 1 + ρ⟩ := by
  simp only [euler, map_get?, get?_enum]; cases ρ.get? (n + 1) <;> rfl

theorem s_t0 : (toEuler g).s.get? 0 = (g.s.get? 0).map fun ⟨a, b⟩ => ⟨a / b, 1⟩ := by
  simp [toEuler, s_e0]; congr

theorem s_ts : (toEuler g).s.get? (n + 1) = (g.s.get? (n + 1)).map fun ⟨a, _⟩ =>
    ⟨a * g.dens n / g.dens (n + 2), 1 - a * g.dens n / g.dens (n + 2)⟩ := by
  simp only [toEuler, neg_mul, map_get?, get?_enum, Option.map_map, s_es]
  congr; ext; simp [neg_div, sub_eq_add_neg]

@[simp]
theorem terminatedAt_toEuler : g.toEuler.TerminatedAt n ↔ g.TerminatedAt n := by
  simp [toEuler, euler, TerminatedAt, Stream'.Seq.TerminatedAt]

@[simp]
theorem euler_h : (euler h ρ).h = h := rfl

@[simp]
theorem toEuler_h : g.toEuler.h = g.h := rfl

@[simp]
theorem partNum_euler_zero : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by
  rw [partNums, map_get?, s_e0]; cases ρ.get? 0 <;> rfl

@[simp]
theorem partDen_euler_zero : (euler h ρ).partDens.get? 0 = (ρ.get? 0).map (fun _ => 1) := by
  rw [partDens, map_get?, s_e0]; cases ρ.get? 0 <;> rfl

@[simp]
theorem partNum_euler_succ : (euler h ρ).partNums.get? (n + 1) = (ρ.get? (n + 1)).map (- ·) := by
  rw [partNums, map_get?, s_es]; cases ρ.get? (n + 1) <;> rfl

@[simp]
theorem partDen_euler_succ : (euler h ρ).partDens.get? (n + 1) = (ρ.get? (n + 1)).map (1 + ·) := by
  rw [partDens, map_get?, s_es]; cases ρ.get? (n + 1) <;> rfl

@[simp]
theorem isEuler_toEuler : IsEuler (toEuler g) := isEuler_euler

@[simp]
theorem IsEuler.dens_eq_one (h : g.IsEuler) : g.dens n = 1 := by
  induction n using Nat.strong_induction_on with | ind n ih
  rcases n with _ | n
  · exact zeroth_den_eq_one
  rcases hs : g.s.get? n with _ | ⟨a, b⟩
  · rw [dens_stable_of_terminated n.le_succ hs, ih n (by omega)]
  rcases n with _ | n
  · simpa [first_den_eq hs] using h 0 a b hs
  · rw [dens_recurrence hs (ih n (by omega)) (ih _ (by omega))]
    simpa [add_comm] using h _ a b hs

@[simp]
protected theorem IsEuler.toEuler (hg : g.IsEuler) : g.toEuler = g := by
  ext (_ | n) : 2
  · rfl
  · rw [s_t0]; rcases hs : g.s.get? 0 with _ | ⟨a, b⟩ <;> simp; grind [hg 0 a b hs]
  · rw [s_ts]; rcases hs : g.s.get? (n + 1) with _ | ⟨a, b⟩ <;> simp [hg.dens_eq_one]
    grind [hg _ a b hs]

private theorem IsEuler.exists_euler (h : g.IsEuler) : ∃ ρ, euler g.h ρ = g := ⟨_, h.toEuler⟩

theorem isEuler_iff_exists_euler : IsEuler g ↔ ∃ ρ, euler g.h ρ = g :=
  ⟨IsEuler.exists_euler, fun ⟨_, hρ⟩ => hρ ▸ isEuler_euler⟩

theorem convs_eq_sum_of_forall_le (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    g.convs n = g.h + ∑ i ∈ Finset.range n,
      - (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) /
        (g.dens i * g.dens (i + 1)) := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [Finset.sum_range_succ, ← add_assoc, ← ih fun m _ => hB m (by omega), ← determinant]
    simp only [convs]
    field_simp [hB n (by omega), hB _ le_rfl]
    ring

@[wikidata Q5361532]
theorem convs_euler :
    (euler h ρ).convs n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  have (o : Option K) : (o.map (-·)).getD 0 = -o.getD 0 := by cases o <;> simp
  simp [convs_eq_sum_of_forall_le, Finset.prod_range_succ', this]

theorem convs_toEuler (hB : ∀ m, g.dens m ≠ 0) : g.toEuler.convs = g.convs := by
  have (i) : ∏ j ∈ Finset.range (i + 1), -(g.toEuler.partNums.get? j).getD 0 =
      (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) / (g.dens i * g.dens (i + 1)) := by
    induction i with
    | zero =>
      rcases hs : g.s.get? 0 with _ | ⟨a, b⟩ <;> simp [partNums, s_t0, hs, first_den_eq, neg_div]
    | succ i ih =>
      rw [Finset.prod_range_succ, ih, Finset.prod_range_succ _ (i + 1)]
      rcases hs : g.s.get? (i + 1) with _ | ⟨a, b⟩ <;> simp [partNums, s_ts, hs]
      field_simp [hB]
      ring
  funext n
  simp [convs_eq_sum_of_forall_le, hB, this, neg_div]

theorem _root_.SimpContFract.convs_eq_sum_of_forall_le {s : SimpContFract K}
    (not_terminatedAt_n : ¬(↑s : GenContFract K).TerminatedAt n)
    (hB : ∀ m ≤ n, (↑s : GenContFract K).dens m ≠ 0) :
    (↑s : GenContFract K).convs n = (↑s : GenContFract K).h + ∑ i ∈ Finset.range n,
      (-1) ^ i / ((↑s : GenContFract K).dens i * (↑s : GenContFract K).dens (i + 1)) := by
  rw [GenContFract.convs_eq_sum_of_forall_le hB]
  congr 1
  refine Finset.sum_congr rfl fun i hi => ?_
  rw [Finset.prod_eq_pow_card (b := (-1 : K)) fun j hj => ?_]
  · simp [pow_succ]
  obtain ⟨_, h⟩ := Option.ne_none_iff_exists'.1
    (mt (terminated_stable (show j ≤ n by grind)) not_terminatedAt_n)
  simp [partNum_eq_s_a h, s.2 j _ (partNum_eq_s_a h)]

end GenContFract
