-- New.realImage: Lib/Weil/Construction/ThetaJets.lean, lines 170-172
/-- The archimedean image of γ in E^n in Fock's coordinates: the complex vector with the entry √(2π
Im τ(ȷ))·τ(γ_i) at (τ, i), where τ(c) is written `Φ τ c`. -/
noncomputable def realImage (p : InfinitePlace E × n) : ℂ := realCoord (toAdele ∘ γ) p

-- New.Parameters.E: New/Reduction/Data/FieldsAndPlaces.lean, lines 193-196
/-- The field E = K(ζ) obtained from K by adjoining a primitive root of unity ζ of order q₁ = 3^c
2^s q₀. -/
def E : Type := CyclotomicField (P.q₁ s) P.K
  deriving Field, Algebra P.K, NumberField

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

-- New.Parameters.instFieldE: New/Reduction/Data/FieldsAndPlaces.lean, lines 196-196
  deriving Field, Algebra P.K, NumberField

-- New.Parameters.instCMTypeE: New/Reduction/Data/FieldsAndPlaces.lean, lines 298-302
/-- The CM type of E: the embedding at the place v is a fixed embedding of E over K composed with
the automorphism `New.Parameters.galOfPlace` s v. -/
instance : CMType (P.E s) where
  Φ v := (lift.comp (P.galOfPlace s v).toAlgHom).toRingHom
  mk_Φ := (P.galOfPlace s).left_inv

-- New.Parameters.instWeilDataE: New/Derivatives/Field/WeilData.lean, lines 418-429
/-- `-1/√(-d)`, the idele `α` and a splitting character `υ` are Weil data for `E`. The character
`υ` exists because every root of unity is `δ / δ̄` for a unit `δ` of norm `1` over `K`. -/
noncomputable instance instWeilDataE : WeilData (P.E s) :=
  letI : SplittingChar (P.E s) :=
    (nonempty_splittingChar exists_unit_prod_phi_eq_one_and_mul_star_eq).some
  { j := -(P.sqrtNegDInE s).val⁻¹
    star_j := by simp [← map_star_CM]
    im_pos := by simp [pos]
    α := P.α s
    self_dual := v_neg_inv_sqrtNegDInE_mul_alpha_mul_star
    isIntegral_traceOne := by simp [sqrtNegDInE, map_ofNat, isIntegral_coe]
    υ_inert := Cohomology.upsilon_atUniformizer_eq_neg_one }

-- New.PlaceEmbedding: Lib/Adelic/Adeles/Basic.lean, lines 64-69
/-- A choice, for each infinite place w of E, of a complex embedding Φ w of E that induces w. -/
class PlaceEmbedding where
  /-- For each infinite place w, a complex embedding of E. -/
  Φ : InfinitePlace E → E →+* ℂ
  /-- The embedding Φ w induces the place w. -/
  mk_Φ (w : InfinitePlace E) : InfinitePlace.mk (Φ w) = w

-- New.CMType: Lib/Adelic/Adeles/Basic.lean, lines 79-82
/-- A CM number field E together with a choice, for each infinite place w of E, of a complex
embedding of E that induces w.
So `[CMType E]` includes the hypothesis that E is a CM number field. -/
class CMType extends NumberField E, IsCMField E, PlaceEmbedding E
