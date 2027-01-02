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

-- New.Parameters.Φ: New/Reduction/Data/FieldsAndPlaces.lean, lines 198-200
/-- The infinite places of the field E = K(ζ) at level s; they carry the group structure of
Gal(E/K) (`New.Parameters.galOfPlace`). -/
protected abbrev Φ : Type := InfinitePlace (P.E s)

-- New.Parameters.K: New/Reduction/Data/FieldsAndPlaces.lean, lines 170-171
/-- The imaginary quadratic field K = ℚ(i√d), as a subfield of ℂ. -/
abbrev K : IntermediateField ℚ ℂ := QuadField P.d

-- New.Parameters.E: New/Reduction/Data/FieldsAndPlaces.lean, lines 193-196
/-- The field E = K(ζ) obtained from K by adjoining a primitive root of unity ζ of order q₁ = 3^c
2^s q₀. -/
def E : Type := CyclotomicField (P.q₁ s) P.K
  deriving Field, Algebra P.K, NumberField

-- New.Parameters.instFieldE: New/Reduction/Data/FieldsAndPlaces.lean, lines 196-196
  deriving Field, Algebra P.K, NumberField

-- New.Parameters.instAlgebraSubtypeComplexMemIntermediateFieldRatKE: New/Reduction/Data/FieldsAndPlaces.lean, lines 196-196
  deriving Field, Algebra P.K, NumberField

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

-- New.Parameters.instCMTypeE: New/Reduction/Data/FieldsAndPlaces.lean, lines 298-302
/-- The CM type of E: the embedding at the place v is a fixed embedding of E over K composed with
the automorphism `New.Parameters.galOfPlace` s v. -/
instance : CMType (P.E s) where
  Φ v := (lift.comp (P.galOfPlace s v).toAlgHom).toRingHom
  mk_Φ := (P.galOfPlace s).left_inv

-- New.Parameters.instCommGroupΦ: New/Reduction/Data/FieldsAndPlaces.lean, lines 262-274
/-- The infinite places of E form a commutative group. The law is transported from Gal(E/K) along
the bijection that sends g to the place of a fixed embedding of E over K composed with g. -/
instance : CommGroup (P.Φ s) :=
  (Equiv.ofBijective (fun g : Gal(P.E s/P.K) ↦ InfinitePlace.mk (lift.comp g.toAlgHom).toRingHom)
    (by
      refine ⟨fun g g' h ↦ AlgEquiv.ext fun x ↦ ?_, fun w ↦ ?_⟩
      · exact lift.injective (AlgHom.congr_fun (P.algHom_eq_of_mk_eq s h) x)
      · -- All infinite places of `E` lie above the one infinite place of `K`, so they are
        -- conjugate, and `g` sends the place of an embedding `φ` to that of `φ ∘ g⁻¹`.
        obtain ⟨g, hg⟩ : ∃ g : Gal(P.E s/P.K),
            g • InfinitePlace.mk (lift : P.E s →ₐ[P.K] ℂ).toRingHom = w :=
          exists_smul_eq_of_comap_eq (k := P.K) (by subsingleton)
        exact ⟨g⁻¹, hg⟩)).symm.commGroup
