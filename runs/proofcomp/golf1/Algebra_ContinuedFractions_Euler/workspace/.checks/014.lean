module

public import Mathlib.Algebra.ContinuedFractions.Determinant

public section

namespace GenContFract

open Function Finset Stream' Option

variable {K : Type*} [Field K] {n : ℕ} {h : K} {ρ : Seq K} {g : GenContFract K}

def IsEuler (g : GenContFract K) : Prop :=
  ∀ (n : ℕ) (aₙ bₙ : K), g.s.get? n = some ⟨aₙ, bₙ⟩ -> if n = 0 then bₙ = 1 else aₙ + bₙ = 1

def euler (h : K) (ρ : Stream'.Seq K) : GenContFract K :=
  ⟨h, ρ.enum.map fun (n, ρ) => n.casesOn ⟨ρ, 1⟩ fun _ => ⟨-ρ, 1 + ρ⟩⟩

def toEuler (g : GenContFract K) : GenContFract K :=
  euler g.h <| g.s.enum.map fun (n, ⟨a, b⟩) =>
    n.casesOn (a / b) fun n' => - a * g.dens n' / g.dens (n' + 2)

@[simp]
lemma terminatedAt_euler : (euler h ρ).TerminatedAt n ↔ ρ.TerminatedAt n := by
  simp [euler, TerminatedAt, Seq.TerminatedAt]

lemma exists_euler_s_of_not_terminatedAt_zero
    (not_terminatedAt_zero : ¬ρ.TerminatedAt 0) :
    ∃ a, (euler h ρ).s.get? 0 = some ⟨a, 1⟩ := by
  simpa [euler] using ne_none_iff_exists'.1 ‹_›

lemma exists_euler_s_of_not_terminatedAt_succ
    (not_terminatedAt_n_succ : ¬ρ.TerminatedAt (n + 1)) :
    ∃ a, (euler h ρ).s.get? (n + 1) = some ⟨-a, 1 + a⟩ := by
  simpa [euler] using ne_none_iff_exists'.1 ‹_›

@[simp]
lemma isEuler_euler : IsEuler (euler h ρ) := by
  rintro (_ | n) a b e <;> simp [euler] at e <;> grind

@[simp]
lemma isEuler_toEuler : IsEuler (toEuler g) := isEuler_euler

@[simp]
lemma terminatedAt_toEuler : g.toEuler.TerminatedAt n ↔ g.TerminatedAt n := by
  simp [toEuler, euler, TerminatedAt, Seq.TerminatedAt]

lemma euler_s_zero : (euler h ρ).s.get? 0 = (ρ.get? 0).map fun ρ => ⟨ρ, 1⟩ := by
  simp [euler]; rfl

lemma euler_s_succ : (euler h ρ).s.get? (n + 1) = (ρ.get? (n + 1)).map fun ρ => ⟨-ρ, 1 + ρ⟩ := by
  simp [euler]; rfl

lemma toEuler_s_zero : (toEuler g).s.get? 0 = (g.s.get? 0).map fun ⟨a, b⟩ => ⟨a / b, 1⟩ := by
  simp [toEuler, euler]; rfl

lemma toEuler_s_succ :
    (toEuler g).s.get? (n + 1) =
      (g.s.get? (n + 1)).map
        fun ⟨a, _⟩ => ⟨a * g.dens n / g.dens (n + 2), 1 - a * g.dens n / g.dens (n + 2)⟩ := by
  simp [toEuler, euler, comp_def, neg_div, sub_eq_add_neg]

@[simp]
lemma euler_h : (euler h ρ).h = h := by rfl

@[simp]
lemma toEuler_h : g.toEuler.h = g.h := by rfl

@[simp]
lemma partNum_euler_zero : (euler h ρ).partNums.get? 0 = ρ.get? 0 := by
  simp [partNums, euler, comp_def]

@[simp]
lemma partDen_euler_zero : (euler h ρ).partDens.get? 0 = (ρ.get? 0).map (fun _ => 1) := by
  simp [partDens, euler, comp_def]

@[simp]
lemma partNum_euler_succ : (euler h ρ).partNums.get? (n + 1) = (ρ.get? (n + 1)).map (- ·) := by
  simp [partNums, euler, comp_def]

@[simp]
lemma partDen_euler_succ : (euler h ρ).partDens.get? (n + 1) = (ρ.get? (n + 1)).map (1 + ·) := by
  simp [partDens, euler, comp_def]

@[simp]
lemma IsEuler.dens_eq_one (h : g.IsEuler) : g.dens n = 1 := by
  refine Nat.strong_induction_on n fun n ih => ?_
  rcases n with _ | n
  · simp
  cases e : g.s.get? n
  · grind [dens_stable_of_terminated n.le_succ e]
  have := h _ _ _ e
  cases n
  · grind [first_den_eq e]
  · grind [dens_recurrence e rfl rfl]

private lemma dens_euler_one : (euler h ρ).dens 1 = 1 := by simp

private lemma nums_euler_aux : (euler h ρ).nums (n + 1) - (euler h ρ).nums n =
    ∏ j ∈ Finset.range (n + 1), (ρ.get? j).getD 0 := by
  have := @determinant _ _ (euler h ρ) n
  have e (x : Option K) : -(x.map (-·)).getD 0 = x.getD 0 := by cases x <;> simp
  simp [prod_range_succ', e] at this ⊢
  grind

lemma nums_euler :
    (euler h ρ).nums n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  rw [eq_sum_range_sub (euler h ρ).nums]; simp [nums_euler_aux]

@[wikidata Q5361532]
lemma convs_euler :
    (euler h ρ).convs n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  simp [convs, nums_euler]

@[simp]
protected lemma IsEuler.toEuler (hg : g.IsEuler) : g.toEuler = g := by
  ext n : 2; rfl
  rcases e : g.s.get? n with _ | ⟨a, b⟩ <;> cases n <;>
    simp [toEuler_s_zero, toEuler_s_succ, e, hg] <;> grind [hg _ a b e]

private lemma IsEuler.exists_euler (h : g.IsEuler) : ∃ ρ, euler g.h ρ = g := ⟨_, h.toEuler⟩

lemma isEuler_iff_exists_euler : IsEuler g ↔ ∃ ρ, euler g.h ρ = g :=
  ⟨IsEuler.exists_euler, fun ⟨_, h⟩ => h ▸ isEuler_euler⟩

lemma convs_eq_sum_of_forall_le (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    g.convs n = g.h + ∑ i ∈ Finset.range n,
      - (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) /
        (g.dens i * g.dens (i + 1)) := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [sum_range_succ, ← determinant]
    grind [convs, hB n, hB (n + 1), ih fun m _ => hB m (by lia)]

lemma convs_toEuler_of_forall_le (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    ∀ m ≤ n, g.toEuler.convs m = g.convs m := by
  intro m hm
  rw [convs_eq_sum_of_forall_le (hB · <| ·.trans hm), toEuler, convs_euler]
  congr 1
  refine sum_congr rfl fun i hi => ?_
  simp at hi
  induction i with
  | zero => cases e : g.s.get? 0 <;> simp [e, partNums, first_den_eq]
  | succ i ih =>
    rw [prod_range_succ, ih (by lia)]
    cases e : g.s.get? (i + 1) <;> simp [e, partNums, prod_range_succ]
    grind [hB i, hB (i + 1), hB (i + 2)]

lemma convs_toEuler (hB : ∀ m, g.dens m ≠ 0) : g.toEuler.convs = g.convs :=
  funext fun m => convs_toEuler_of_forall_le (fun _ _ => hB _) m le_rfl

lemma _root_.SimpContFract.convs_eq_sum_of_forall_le {s : SimpContFract K}
    (not_terminatedAt_n : ¬(↑s : GenContFract K).TerminatedAt n)
    (hB : ∀ m ≤ n, (↑s : GenContFract K).dens m ≠ 0) :
    (↑s : GenContFract K).convs n = (↑s : GenContFract K).h + ∑ i ∈ Finset.range n,
      (-1) ^ i / ((↑s : GenContFract K).dens i * (↑s : GenContFract K).dens (i + 1)) := by
  rw [GenContFract.convs_eq_sum_of_forall_le hB]
  congr 1
  refine sum_congr rfl fun i hi => ?_
  rw [prod_eq_pow_card (b := -1)]
  · simp [pow_succ]
  intro j hj
  obtain ⟨gp, e⟩ := ne_none_iff_exists'.1 <|
    mt (terminated_stable (show j ≤ n by grind)) ‹_›
  simp [partNum_eq_s_a e, s.2 j _ (partNum_eq_s_a e)]

example (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    g.convs n = g.h + ∑ i ∈ Finset.range n,
      - (∏ j ∈ Finset.range (i + 1), -(g.partNums.get? j).getD 0) /
        (g.dens i * g.dens (i + 1)) := by
  induction n
  · simp
  rw [sum_range_succ, ← determinant]
  grind [convs]

example (hB : ∀ m ≤ n, g.dens m ≠ 0) :
    ∀ m ≤ n, g.toEuler.convs m = g.convs m := by
  intro m hm
  rw [convs_eq_sum_of_forall_le (hB · <| ·.trans hm), toEuler, convs_euler]
  congr 1
  refine sum_congr rfl fun i hi => ?_
  simp at hi
  induction i
  · cases e : g.s.get? 0 <;> simp [e, partNums, first_den_eq]
  next i ih =>
  rw [prod_range_succ, ih (by lia)]
  cases e : g.s.get? (i + 1) <;> simp [e, partNums, prod_range_succ]
  grind

example {s : SimpContFract K}
    (not_terminatedAt_n : ¬(↑s : GenContFract K).TerminatedAt n)
    (hB : ∀ m ≤ n, (↑s : GenContFract K).dens m ≠ 0) :
    (↑s : GenContFract K).convs n = (↑s : GenContFract K).h + ∑ i ∈ Finset.range n,
      (-1) ^ i / ((↑s : GenContFract K).dens i * (↑s : GenContFract K).dens (i + 1)) := by
  rw [GenContFract.convs_eq_sum_of_forall_le hB]
  congr 1
  refine sum_congr rfl fun i hi => ?_
  rw [prod_eq_pow_card (b := -1)]
  simp [pow_succ]
  intro j hj
  obtain ⟨gp, e⟩ := ne_none_iff_exists'.1 <|
    mt (terminated_stable (show j ≤ n by grind)) ‹_›
  grind [partNum_eq_s_a e, s.2 j]

example : (euler h ρ).nums n =
      h + ∑ i ∈ Finset.range n, ∏ j ∈ Finset.range (i + 1), (ρ.get? j).getD 0 := by
  simp [eq_sum_range_sub (euler h ρ).nums n, nums_euler_aux]

example (h : g.IsEuler) : g.dens n = 1 := by
  refine n.strong_induction_on fun n ih => ?_
  rcases n with _ | n
  · simp
  cases e : g.s.get? n
  · grind [dens_stable_of_terminated n.le_succ e]
  have := h _ _ _ e
  cases n
  · grind [first_den_eq e]
  · grind [dens_recurrence e rfl rfl]
