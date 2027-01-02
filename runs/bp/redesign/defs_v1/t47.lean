-- New.ThePrime: Lib/General/Algebra/AdicCompletion.lean, lines 58-59
/-- The statement that p is prime, as a class that fixes the prime p in scope. -/
class ThePrime (p : outParam ℕ) : Prop extends Fact p.Prime

-- New.PadicIso: Lib/General/Algebra/AdicCompletion.lean, lines 68-71
/-- For a prime ℓ, a choice of ring isomorphism ιℓ from ℂ to the algebraic closure of Q_ℓ. -/
class PadicIso (ℓ : outParam ℕ) [Fact ℓ.Prime] where
  /-- A ring isomorphism from ℂ to the algebraic closure of ℚ_ℓ. -/
  ιℓ : ℂ ≃+* PadicAlgCl ℓ

-- New.CMFieldWithRoot5040: Lib/GaloisRep/Main/SelmerModules.lean, lines 58-61
/-- `E` is a CM number field with an embedding into the algebraic closure `Ω` of `ℚ`, and it
contains a primitive root of unity of order `7! = 5040` (`New.HasPrimitiveRoot5040`). -/
class CMFieldWithRoot5040 (E : Type*) [Field E] extends EmbeddedNumberField E,
  NumberField.IsCMField E, HasPrimitiveRoot5040 E

-- New.FinPlace: Lib/Adelic/Adeles/Basic.lean, lines 90-91
/-- The set of finite places of E, that is, nonzero prime ideals of its ring of integers. -/
abbrev FinPlace : Type _ := HeightOneSpectrum (𝓞 E)

-- New.placesDividing: Lib/GaloisRep/Main/SelmerModules.lean, lines 77-78
/-- For a natural number N, the set of finite places of E whose prime ideal contains N. -/
def placesDividing (N : ℕ) : Set (FinPlace E) := {v : FinPlace E | ↑N ∈ v.asIdeal}

-- New.Ω: Lib/ClassField/Places/GaloisDefs.lean, lines 38-41
/-- The field `Ω` is an algebraic closure of `ℚ`: it has characteristic zero, is algebraically
closed and is algebraic over `ℚ`. -/
def Ω : Type := AlgebraicClosure ℚ
  deriving Field, IsAlgClosed, CharZero

-- New.instFieldΩ: Lib/ClassField/Places/GaloisDefs.lean, lines 41-41
  deriving Field, IsAlgClosed, CharZero

-- New.GaloisRep.PadicPlaceEmbedding: Lib/GaloisRep/Main/LocalConditions.lean, lines 62-71
/-- An embedding of Ω in ℚ̄_ℓ that induces the place A, together with a homomorphism with open image
from the decomposition group of A to Gal(ℚ̄_ℓ/ℚ_ℓ) that goes with it (j(g)(e x) = e(g x) for g in
the decomposition group, the valuation ring of ℚ̄_ℓ pulls back along e to A, and j is an open
embedding) in the sense of `New.GaloisRep.InducesPlace`. -/
class PadicPlaceEmbedding (A : ClosurePlace) (ℓ : outParam ℕ) [ThePrime ℓ] extends OverGp
  (decompGroup Gal(Ω/E) A) ℓ where
  /-- The embedding of Ω in ℚ̄_ℓ. -/
  e : Ω →+* PadicAlgCl ℓ
  /-- The embedding induces the place A, and the map of the decomposition group goes with it. -/
  inducesPlace : InducesPlace E A e toGp

-- New.EmbeddedNumberField: Lib/ClassField/Places/DecompositionCompletion.lean, lines 290-292
/-- A number field K together with a chosen embedding into the fixed algebraic closure `New.Ω`
of ℚ, given as an algebra structure. -/
class EmbeddedNumberField (K : Type*) [Field K] extends NumberField K, Algebra K Ω

-- New.placeOver: Lib/ClassField/GaloisCohomology/ContinuousCocycles.lean, lines 450-453
/-- For a finite prime `v` of the number field `K`, a chosen valuation subring of `New.Ω` (the
algebraic closure of `ℚ`) lying over `v`. It does lie over `v`
(`New.FinPlace.isPlaceOver_placeOver`). -/
def placeOver [Algebra K New.Ω] : ClosurePlace := Classical.epsilon fun A ↦ IsPlaceOver A v
