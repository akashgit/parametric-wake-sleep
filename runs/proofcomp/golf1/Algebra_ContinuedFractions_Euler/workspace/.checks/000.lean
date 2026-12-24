module

public import Mathlib.Algebra.ContinuedFractions.Determinant

public section

namespace GenContFract

variable {K : Type*} [Field K] {n : ℕ} {h : K} {ρ : Stream'.Seq K} {g : GenContFract K}

def IsEuler (g : GenContFract K) : Prop :=
  ∀ (n : ℕ) (aₙ bₙ : K), g.s.get? n = some ⟨aₙ, bₙ⟩ -> if n = 0 then bₙ = 1 else aₙ + bₙ = 1

def euler (h : K) (ρ : Stream'.Seq K) : GenContFract K :=
  ⟨h, ρ.enum.map fun (n, ρ) => n.casesOn ⟨ρ, 1⟩ fun _ => ⟨-ρ, 1 + ρ⟩⟩

def toEuler (g : GenContFract K) : GenContFract K :=
  euler g.h <| g.s.enum.map fun (n, ⟨a, b⟩) =>
    n.casesOn (a / b) fun n' => - a * g.dens n' / g.dens (n' + 2)

@[simp]
theorem terminatedAt_euler : (euler h ρ).TerminatedAt n ↔ ρ.TerminatedAt n := by
  simp [euler, TerminatedAt, Stream'.Seq.TerminatedAt]

theorem exists_euler_s_of_not_terminatedAt_zero
    (not_terminatedAt_zero : ¬ρ.TerminatedAt 0) :
    ∃ a, (euler h ρ).s.get? 0 = some ⟨a, 1⟩ := by
  simpa [euler] using Option.ne_none_iff_exists'.1 ‹_›

theorem exists_euler_s_of_not_terminatedAt_succ
    (not_terminatedAt_n_succ : ¬ρ.TerminatedAt (n + 1)) :
    ∃ a, (euler h ρ).s.get? (n + 1) = some ⟨-a, 1 + a⟩ := by
  simpa [euler] using Option.ne_none_iff_exists'.1 ‹_›

@[simp]
theorem isEuler_euler : IsEuler (euler h ρ) := by
  rintro (_ | n) a b e <;> simp [euler] at e <;> grind

@[simp]
theorem isEuler_toEuler : IsEuler (toEuler g) := isEuler_euler

@[simp]
theorem terminatedAt_toEuler : g.toEuler.TerminatedAt n ↔ g.TerminatedAt n := by
  simp [toEuler, TerminatedAt, Stream'.Seq.TerminatedAt]

theorem euler_s_zero : (euler h ρ).s.get? 0 = (ρ.get? 0).map fun ρ => ⟨ρ, 1⟩ := by
  simp only [euler, Stream'.Seq.map_get?, Stream'.Seq.get?_enum]; cases ρ.get? 0 <;> rfl

theorem euler_s_succ : (euler h ρ).s.get? (n + 1) = (ρ.get? (n + 1)).map fun ρ => ⟨-ρ, 1 + ρ⟩ := by
  simp only [euler, Stream'.Seq.map_get?, Stream'.Seq.get?_enum]; cases ρ.get? (n + 1) <;> rfl

theorem toEuler_s_zero : (toEuler g).s.get? 0 = (g.s.get? 0).map fun ⟨a, b⟩ => ⟨a / b, 1⟩ := by
  simp [toEuler, euler_s_zero]
  congr

theorem toEuler_s_succ :
    (toEuler g).s.get? (n + 1) =
      (g.s.get? (n + 1)).map
        fun ⟨a, _⟩ => ⟨a * g.dens n / g.dens (n + 2), 1 - a * g.dens n / g.dens (n + 2)⟩ := by
  rcases e : g.s.get? (n + 1) with _ | ⟨a, b⟩ <;>
    simp [toEuler, euler_s_succ, e, neg_div, sub_eq_add_neg]

@[simp]
theorem euler_h : (euler h ρ).h = h := rfl

@[simp]
theorem toEuler_h : g.toEuler.h = g.h := rfl

@[simp]
theorem partNum_euler_zero : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by
  simp [partNums, euler_s_zero, Function.comp_def]

@[simp]
theorem partDen_euler_zero : (euler h ρ).partDens.get? 0 = (ρ.get? 0).map (fun _ => 1) := by
  simp [partDens, euler_s_zero, Function.comp_def]

@[simp]
theorem partNum_euler_succ : (euler h ρ).partNums.get? (n + 1) = (ρ.get? (n + 1)).map (- ·) := by
  simp [partNums, euler_s_succ, Function.comp_def]

@[simp]
theorem partDen_euler_succ : (euler h ρ).partDens.get? (n + 1) = (ρ.get? (n + 1)).map (1 + ·) := by
  simp [partDens, euler_s_succ, Function.comp_def]

@[simp]
theorem IsEuler.dens_eq_one (h : g.IsEuler) : g.dens n = 1 := by
  induction n using Nat.strong_induction_on with | ind n ih
  rcases n with _ | n
  · simp
  rcases e : g.s.get? n with _ | ⟨a, b⟩
  · rw [dens_stable_of_terminated n.le_succ e, ih n n.lt_add_one]
  rcases n with _ | n
  · simpa [first_den_eq e] using h 0 a b e
  · grind [h _ a b e, dens_recurrence e (ih n (by omega)) (ih (n + 1) (by omega))]

private theorem dens_euler_one : (euler h ρ).dens 1 = 1 := by simp

private theorem nums_euler_aux : (euler h ρ).nums (n + 1) - (euler h ρ).nums n =
    ∏ j ∈ Finset.range (n + 1), (ρ.get? j).getD 0 := by
  have := determinant (g := euler h ρ) (n := n)
  simp only [isEuler_euler.dens_eq_one, mul_one, one_mul] at this
  rw [← neg_sub, this, Finset.prod_range_succ', Finset.prod_range_succ']
  simp only [partNum_euler_succ, partNum_euler_zero, mul_neg, neg_neg]
  congr; ext j; cases ρ.get? (j + 1) <;> simp

theorem nums_euler :
    (euler h ρ).nums n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  rw [Finset.eq_sum_range_sub (euler h ρ).nums]; simp [nums_euler_aux]

@[wikidata Q5361532]
theorem convs_euler :
    (euler h ρ).convs n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  simp [convs, nums_euler]

@[simp]
protected theorem IsEuler.toEuler (hg : g.IsEuler) : g.toEuler = g := by
  ext n : 2; rfl
  rcases e : g.s.get? n with _ | ⟨a, b⟩ <;> cases n <;>
    simp [toEuler_s_zero, toEuler_s_succ, e, hg] <;> grind [hg _ a b e]

private theorem IsEuler.exists_euler (h : g.IsEuler) : ∃ ρ, euler g.h ρ = g := ⟨_, h.toEuler⟩

theorem isEuler_iff_exists_euler : IsEuler g ↔ ∃ ρ, euler g.h ρ = g :=
  ⟨IsEuler.exists_euler, fun ⟨_, h⟩ => h ▸ isEuler_euler⟩

theorem convs_eq_sum_of_forall_le (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    g.convs n = g.h + ∑ i ∈ Finset.range n,
      - (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) /
        (g.dens i * g.dens (i + 1)) := by
  induction n with
  | zero => simp [convs]
  | succ n ih =>
    rw [Finset.sum_range_succ, ← add_assoc, ← ih fun m _ => hB m (by omega), ← determinant]
    have := hB n (by omega); have := hB (n + 1) le_rfl
    grind [convs]

theorem convs_toEuler_of_forall_le (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    ∀ m ≤ n, g.toEuler.convs m = g.convs m := by
  intro m hm
  rw [convs_eq_sum_of_forall_le fun k h => hB k (h.trans hm), toEuler, convs_euler]
  congr 1
  refine Finset.sum_congr rfl fun i hi => ?_
  simp at hi
  induction i with
  | zero =>
    rcases e : g.s.get? 0 with _ | ⟨a, b⟩
    · simp [e, partNums]
    · simp [e, partNums, first_den_eq e]
  | succ i ih =>
    have := hB i (by omega); have := hB (i + 1) (by omega); have := hB (i + 2) (by omega)
    rw [Finset.prod_range_succ, ih (by omega)]
    rcases e : g.s.get? (i + 1) with _ | ⟨a, b⟩ <;> simp [e, partNums, Finset.prod_range_succ]
    field_simp
    ring

theorem convs_toEuler (hB : ∀ m, g.dens m ≠ 0) : g.toEuler.convs = g.convs :=
  funext fun m => convs_toEuler_of_forall_le (fun _ _ => hB _) m le_rfl

theorem _root_.SimpContFract.convs_eq_sum_of_forall_le {s : SimpContFract K}
    (not_terminatedAt_n : ¬(↑s : GenContFract K).TerminatedAt n)
    (hB : ∀ m ≤ n, (↑s : GenContFract K).dens m ≠ 0) :
    (↑s : GenContFract K).convs n = (↑s : GenContFract K).h + ∑ i ∈ Finset.range n,
      (-1) ^ i / ((↑s : GenContFract K).dens i * (↑s : GenContFract K).dens (i + 1)) := by
  rw [GenContFract.convs_eq_sum_of_forall_le hB]
  congr 1
  refine Finset.sum_congr rfl fun i hi => ?_
  rw [Finset.prod_eq_pow_card (b := -1), Finset.card_range, pow_succ]
  · ring
  intro j hj
  obtain ⟨gp, e⟩ := Option.ne_none_iff_exists'.1 <|
    mt (terminated_stable (show j ≤ n by grind)) ‹_›
  simp [partNum_eq_s_a e, s.2 j _ (partNum_eq_s_a e)]

/- exploration -/
#check @determinant
#check @Finset.eq_sum_range_sub
#check @first_den_eq
#check @dens_recurrence

example : (euler h ρ).TerminatedAt n ↔ ρ.TerminatedAt n := by simp [euler, TerminatedAt]
example : g.toEuler.TerminatedAt n ↔ g.TerminatedAt n := by simp [toEuler, TerminatedAt]
example : g.toEuler.TerminatedAt n ↔ g.TerminatedAt n := by simp [toEuler]
example : (euler h ρ).s.get? 0 = (ρ.get? 0).map fun ρ => ⟨ρ, 1⟩ := by simp [euler]
example : (euler h ρ).s.get? 0 = (ρ.get? 0).map fun ρ => ⟨ρ, 1⟩ := by simp [euler]; rfl
example : (euler h ρ).s.get? (n + 1) = (ρ.get? (n + 1)).map fun ρ => ⟨-ρ, 1 + ρ⟩ := by
  simp [euler]; rfl
example : (toEuler g).s.get? 0 = (g.s.get? 0).map fun ⟨a, b⟩ => ⟨a / b, 1⟩ := by
  simp [toEuler, euler_s_zero]; rfl
example : (toEuler g).s.get? 0 = (g.s.get? 0).map fun ⟨a, b⟩ => ⟨a / b, 1⟩ := by
  simp [toEuler, euler]; rfl
example : (toEuler g).s.get? 0 = (g.s.get? 0).map fun ⟨a, b⟩ => ⟨a / b, 1⟩ := by
  rcases e : g.s.get? 0 with _ | ⟨a, b⟩ <;> simp [toEuler, euler, e]
example : (toEuler g).s.get? (n + 1) = (g.s.get? (n + 1)).map
    fun ⟨a, _⟩ => ⟨a * g.dens n / g.dens (n + 2), 1 - a * g.dens n / g.dens (n + 2)⟩ := by
  rcases e : g.s.get? (n + 1) with _ | ⟨a, b⟩ <;> simp [toEuler, euler, e, neg_div, sub_eq_add_neg]
example : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by simp [partNums, euler_s_zero]
example : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by simp [partNums, euler]
example : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by
  rw [partNums, Stream'.Seq.map_get?, euler_s_zero]; cases ρ.get? 0 <;> rfl
example : (euler h ρ).partDens.get? 0 = (ρ.get? 0).map (fun _ => 1) := by
  simp [partDens, euler_s_zero]
example : (euler h ρ).partNums.get? (n + 1) = (ρ.get? (n + 1)).map (- ·) := by
  simp [partNums, euler_s_succ]
example : (euler h ρ).partNums.get? (n + 1) = (ρ.get? (n + 1)).map (- ·) := by
  simp [partNums, euler]
example : IsEuler (euler h ρ) := by
  rintro (_ | n) a b e <;> simp_all [euler] <;> grind
example (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    g.convs n = g.h + ∑ i ∈ Finset.range n,
      - (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) /
        (g.dens i * g.dens (i + 1)) := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [Finset.sum_range_succ, ← add_assoc, ← ih fun m _ => hB m (by omega), ← determinant]
    have := hB n (by omega); have := hB (n + 1) le_rfl
    simp only [convs]; field_simp; ring
example : (euler h ρ).nums n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  simp only [← nums_euler_aux (h := h)]
  erw [Finset.sum_range_sub, zeroth_num_eq_h, euler_h, add_sub_cancel]
