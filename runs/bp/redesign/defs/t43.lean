-- New.Selmer.IsRepOfType: New/Congruences/GaloisRepresentations/SelmerHypotheses.lean, lines 630-638
/-- A representation of a type: `R` is conjugate self-dual of twist `1 - k`, jumps `J` and level `S`
(`New.Selmer.IsConjSelfDualOfLevel`), and inertia at the place `O.chosenPlace i` acts through the
roots of the label `c i`, a polynomial over the residue field. -/
structure IsRepOfType extends IsConjSelfDualOfLevel (n := m) D k J S R where
  /-- At each place `A`, an element of inertia over `O.chosenPlace i` is killed by the polynomial
  that `IsLabelledAt` makes from the label `c i` and the tame exponent at level `(card r)!`. -/
  labelled ⦃i : O.ChosenIndex⦄ ⦃A : ClosurePlace⦄ :
      IsLabelledAt A (faithfulChar (ResField (O.chosenPlace i))) (card r).factorial
        (PolyKillsAt R A) (c i)

-- New.jumps: Lib/GaloisRep/Main/Defs.lean, lines 107-115
/-- The multiset {j − 1 − λ_j} if σ is in the CM type `Φ`, that is if σ equals `Φ v`, the embedding
that `Φ` picks at the place v of σ, else {λ_j + N − j}, 1 ≤ j ≤ N, with λ the highest weight of κ at
the place v of σ: λ_j = `κ.2 v` + Σ_{j ≤ h < N} `κ.1 v h`. The index in the code is j − 1, and `u`
is λ_j + N − j. -/
def jumps {E : Type} [Field E] [CMType E] (κ : Weight E) (N : ℕ) (σ : E →+* ℂ) : Multiset ℤ :=
  (Multiset.range N).map fun j ↦
    let u : ℤ :=
      κ.2 (InfinitePlace.mk σ) + ∑ h ∈ Finset.Ioo j N, κ.1 (InfinitePlace.mk σ) h + (N - 1 - j)
    (if σ = Φ (InfinitePlace.mk σ) then N - 1 - u else u)

-- New.Parameters: New/Reduction/Data/FieldsAndPlaces.lean, lines 58-74
/-- The fixed parameters: a multiple `q₀` of `18480 = 16 · 3 · 5 · 7 · 11` and a prime `d` with
`d ≡ q₀/2 - 1 mod q₀`. The congruence is stated as: `q₀` divides `2 (d + 1)` but not `d + 1`.
The first part forces `q₀ ≠ 0`; as `q₀` is even, it says that `q₀/2` divides `d + 1`, and the
second part says that the quotient is odd. The exponent `ε` of the scales is not a field: it enters
only the existence of admissible data (`New.eventually_exists_data`). -/
@[local grind]
structure New.Parameters where
  /-- The modulus `q₀`. -/
  q₀ : ℕ
  /-- The prime `d` with `K = ℚ(√-d)`. -/
  d : ℕ
  /-- `q₀` is a multiple of `18480 = 16 · 3 · 5 · 7 · 11`. -/
  dvd_q₀ : 18480 ∣ q₀
  /-- `d` is prime. -/
  d_prime : d.Prime
  /-- `d ≡ q₀/2 - 1 mod q₀`, stated as: `q₀` divides `2 (d + 1)` but not `d + 1`. -/
  q₀_dvd_and_not_dvd : q₀ ∣ 2 * (d + 1) ∧ ¬q₀ ∣ d + 1

-- New.Data: New/Reduction/Data/AdmissibleData.lean, lines 71-165
/-- The data for the parameters `P`: scales `x`, `x₁`, `b`, the number `m` of lifts, the rank `r`,
the exponent `s` of the field `E = P.E s`, a sparse set of `b`-places with the weights that it
determines, and primes `p₀`, `p₁`, `N` with integers of `K` and of `E` whose products with their
conjugates are `p₀ p₁` and `N`. The scales, `m` and `r` are not fixed: they lie in ranges, `m` and
`r` are powers of `2` and `3`, and `q₁ x₁` divides `b`. `New.eventually_exists_data` constructs data
with explicit `x₁`, `b`, `m`, `r` for every large integer `x`. -/
structure New.Data (P : Parameters) where
  /-- The length `x` of the prime sum, an integer. -/
  natX : ℕ
  /-- The second cut-off `x₁`, an integer. -/
  natX₁ : ℕ
  /-- The weight `b` at the `b`-places, an integer. -/
  natB : ℕ
  /-- The logarithm of `x`. -/
  logX : ℝ
  /-- The logarithm of `x₁`. -/
  logX₁ : ℝ
  /-- The logarithm of `b`. -/
  logB : ℝ
  /-- `logX = log x`. -/
  exp_logX : exp logX = natX
  /-- `logX₁ = log x₁`. -/
  exp_logX₁ : exp logX₁ = natX₁
  /-- `logB = log b`. -/
  exp_logB : exp logB = natB
  /-- `log log b ≥ 10¹² c`, where `c = P.constantBound` bounds the constants that depend on `P`
  only. -/
  constantBound_le : 1e12 * P.constantBound ≤ log logB
  /-- `(log b) ^ 100 ≤ x`. -/
  mul_log_logB_le_logX : 100 * log logB ≤ logX
  /-- `x ^ 10⁶ ≤ x₁`. -/
  logX_le_logX₁ : 1e6 * logX ≤ logX₁
  /-- `x₁ ^ 10⁶ ≤ b`. -/
  logX₁_le_logB : 1e6 * logX₁ ≤ logB
  /-- `(log x₁) ^ 6 ≤ log b`. -/
  log_logX₁_le_log_logB : 6 * log logX₁ ≤ log logB
  /-- The number `m` of lifts in the chain. -/
  m : ℕ
  /-- The rank `r` of the target, that is, of the hermitian spaces `New.Data.spaceW` over `E`. -/
  r : ℕ
  /-- The exponent `s` with `2 ^ s = m ^ 22`; the field is `P.E s`. -/
  towerExp : ℕ
  /-- `m` lies in `[√x, 2 √x]`. -/
  m_mem : (m : ℝ) ∈ Icc (exp (logX / 2)) (2 * exp (logX / 2))
  /-- `r` lies in `[x⁵, 3 x⁵]`. -/
  r_mem : (r : ℝ) ∈ Icc (exp (5 * logX)) (3 * exp (5 * logX))
  /-- `m` is a power of `2` with positive exponent, and `2 ^ s = m ^ 22`. -/
  exists_m_eq_two_pow : ∃ e : ℕ, m = 2 ^ (e + 1) ∧ towerExp = (e + 1) * 22
  /-- `r` is a power of `3` with positive exponent. -/
  exists_r_eq_three_pow : ∃ e : ℕ, r = 3 ^ (e + 1)
  /-- `s ≤ 32 log x`. -/
  towerExp_le : towerExp ≤ 32 * logX
  /-- `b` is a multiple of `q₁ x₁`. -/
  dvd_natB : P.q₁ towerExp * natX₁ ∣ natB
  /-- The set `Φ_b` of `b`-places. -/
  bPlaces : Finset (P.Φ towerExp)
  /-- The `b`-places are `≡ -1` modulo `q₀`. -/
  placeClass_of_mem_bPlaces : ∀ σ ∈ bPlaces,
    P.placeClass (P.q₀.dvd_mul_right (towerDeg towerExp)) σ = -1
  /-- There are at least `towerDeg s / log b` of them; `towerDeg s` is the number of places `≡ 1`
  modulo `q₀`. -/
  towerDeg_le_card_bPlaces_mul : towerDeg towerExp ≤ bPlaces.card * logB
  /-- The `b`-places are sparse for the primes up to `k t`, where `k = r + 1 - m` and `t = 5 r`. -/
  sparse : P.IsSparse towerExp ((r + 1 - m) * (5 * r)) bPlaces
  /-- The weight `κ(τ)` of a place. -/
  weight : P.Φ towerExp → ℕ
  /-- The weight is `b = a / x` at the `b`-places and `a / x₁` elsewhere, where `a = x b`. -/
  weight_eq (τ : P.Φ towerExp) : weight τ = if τ ∈ bPlaces then natB else natX * natB / natX₁
  /-- The two primes `p₀`, `p₁` of the principal level. -/
  levelPrime : Fin 2 → ℕ
  /-- `p₀` and `p₁` are prime. -/
  levelPrime_prime (i : Fin 2) : (levelPrime i).Prime
  /-- `p₀, p₁ ≡ 1` modulo `q₂²`, with `q₂ = P.q₂ s`. -/
  levelPrime_modEq_one_q₂_sq (i : Fin 2) : levelPrime i ≡ 1 [MOD P.q₂ towerExp ^ 2]
  /-- `p₀ ≠ p₁`. -/
  levelPrime_injective : levelPrime.Injective
  /-- `p₀` and `p₁` lie in `[b¹⁰, b¹¹]`. -/
  levelPrime_mem (i : Fin 2) : (levelPrime i : ℝ) ∈ Icc (exp logB ^ 10) (exp logB ^ 11)
  /-- An integer of `K` of norm `M = p₀ p₁`; its conjugate is written `π_M`. -/
  piMBar : 𝓞 P.K
  /-- `piMBar` times its conjugate is `p₀ p₁`. -/
  piMBar_mul_star : piMBar * star piMBar = levelPrime 0 * levelPrime 1
  /-- The level `N`. -/
  N : ℕ
  /-- `N` is prime. -/
  N_prime : N.Prime
  /-- `N ≡ 1` modulo `q₂²`. -/
  N_modEq_one_q₂_sq : N ≡ 1 [MOD P.q₂ towerExp ^ 2]
  /-- `log N₋ ≤ log N ≤ log N₋ + √(log b)`, with `N₋` as in `New.Parameters.logLevelMin`. -/
  log_N_mem : log N ∈ Icc (P.logLevelMin towerExp m weight (levelPrime 0 * levelPrime 1) logB)
    (P.logLevelMin towerExp m weight (levelPrime 0 * levelPrime 1) logB + √logB)
  /-- An integer `π_N` of `E` whose product with its complex conjugate is `N`. -/
  piN : 𝓞 (P.E towerExp)
  /-- `π_N` times its conjugate is `N`. -/
  piN_mul_star : piN * star piN = N

-- New.Data.Twist: New/Reduction/Data/LevelAndTwists.lean, lines 279-283
/-- A twist: a tame character (`New.Data.TameChar`) whose tame part is non-trivial at every place of
its set Q. -/
structure Twist extends D.TameChar where
  /-- The tame part is non-trivial at every place of `Q`. -/
  tamePart_ne_one : ∀ w ∈ Q, tamePart w ≠ 1

-- New.GalRep: Lib/GaloisRep/Main/LocalConditions.lean, lines 58-60
/-- A homomorphism from Gal(Ω/E) to the invertible matrices over ℚ̄_ℓ with rows and columns
indexed by m; continuity is not part of the definition. -/
abbrev _root_.New.GalRep : Type := Gal(Ω/E) →* GL m (PadicAlgCl ℓ)

-- New.Weight: Lib/GaloisRep/Main/Defs.lean, lines 60-62
/-- Weights. For `κ : Weight E` and an infinite place `v` of `E`, `κ.1 v h` is the number of columns
of height `h` of a Young diagram, and `κ.2 v` is an integer exponent of the determinant. -/
abbrev Weight : Type := (InfinitePlace E → ℕ → ℕ) × (InfinitePlace E → ℤ)
