-- New.Patching.BaseLevel.integralEnd: Lib/GaloisRep/TaylorWiles.lean, lines 204-207
/-- The `New.Patching.EllAdicIntegers`-algebra of ℂ-linear endomorphisms of the space of forms
`New.Patching.BaseLevel.formsOfLevel` that preserve its integral forms. -/
abbrev integralEnd [ThePrime ℓ] [PadicIso ℓ] : Subalgebra EllAdicIntegers (D.FormEnd L) :=
  endPreserving (ellIntegralForms.comap ((formsOfLevel L).subtype.restrictScalars EllAdicIntegers))

-- New.Patching.TaylorWilesPlaces.place: Lib/GaloisRep/TaylorWiles.lean, lines 87-91
/-- The place `w j` of `Q`: the finite place of its Frobenius datum with index `j`. -/
abbrev TaylorWilesPlaces.place {E : Type} [Field E] [NumberField E] [IsCMField E]
    {m : ℕ} [Algebra E Ω] (Q : TaylorWilesPlaces E J m) (j : J) :
    FinPlace E :=
  (Q.frobData j).place

-- New.Patching.BaseLevel.formsOfLevel: Lib/GaloisRep/TaylorWiles.lean, lines 165-168
/-- The forms in `D.forms` that are fixed by the components off `D.places` and its conjugates of the
principal level subgroup of K₀ at the places L. -/
abbrev formsOfLevel : Submodule ℂ ↥(V.forms κ) :=
  D.forms ⊓ levelSpace D.repOff (levelOf L ⊥)

-- New.ResField: Lib/Adelic/Adeles/Basic.lean, lines 125-128
/-- The residue field of the completion E_w of E at the finite place w. -/
@[instance_reducible]
def ResField : Type _ := IsLocalRing.ResidueField (LocInt w)
  deriving Field, Algebra (𝓞 E)

-- New.Patching.BaseLevel.residueRep: Lib/GaloisRep/TaylorWiles.lean, lines 530-551
/-- The action of ∏_j GL_N(k_{w_j}), with k_{w_j} = `ResField (Q.place j)` and N = |n|, on forms of
principal level at the places `Q.place`: an element acts by `D.repOff` of a lift to `stdLevel E n`
(`liftResidue`), the translation by its components off `D.places` and its conjugates. It keeps the
integral forms. -/
def residueRep : (∀ j : J, GL (Fin (card n)) (ResField (Q.place j))) →* D.integralEnd Q.place :=
  -- `g` acts through its lift to `stdLevel`, as in the representation `R` on all forms of principal
  -- level
  let R := levelRep (H := ⊥) D.repOff 1 (reindexResidueGL Q).toMonoidHom (by simp)
  { toFun g :=
      ⟨(D.repOff (liftResidue ((reindexResidueGL Q).toMonoidHom g))).restrict fun y hy ↦
          -- the type `D.forms` is kept, as `D.repOff` commutes with the components at `D.places`
          ⟨D.map_mem_forms _ (fun _ ↦ Commute.map (Gf.ext (by aesop)) (V.formTranslation κ)) hy.1,
            (R g ⟨y, hy.2⟩).2⟩,
        -- integral forms are kept, as the lift is integral above `ℓ`
        fun y hy x hx ↦ hy _ (mul_mem hx (stdLevel_le_localLevel
          (componentOn_mem_stdLevel (by simp))))⟩
    map_one' := by
      ext y : 3
      exact (congrArg Subtype.val (LinearMap.congr_fun R.map_one ⟨_, y.2.2⟩) :)
    map_mul' g h := by
      ext y : 3
      exact (congrArg Subtype.val (LinearMap.congr_fun (R.map_mul g h) ⟨_, y.2.2⟩) :) }

-- New.Space: Lib/Adelic/Unitary/Defs.lean, lines 496-504
/-- A hermitian space with a point: a matrix J over E and x in GL_n(𝔸) with xᴴJx equal to
diag(s) at the infinite places and 1 at the finite places. -/
structure Space (n : Type*) [Fintype n] [DecidableEq n] (s : n → ℤˣ) where
  /-- The matrix over `E` of the hermitian form. -/
  J : Matrix n n E
  /-- The point, an invertible adelic matrix. -/
  x : GL n (𝔸 E)
  /-- In the basis `x` the form is `diag s` at the infinite places and `1` at the finite places. -/
  gram_point : x.1ᴴ * J.map toAdele * x.1 = stdForm E s

-- New.Weight: Lib/GaloisRep/Main/Defs.lean, lines 60-62
/-- Weights. For `κ : Weight E` and an infinite place `v` of `E`, `κ.1 v h` is the number of columns
of height `h` of a Young diagram, and `κ.2 v` is an integer exponent of the determinant. -/
abbrev Weight : Type := (InfinitePlace E → ℕ → ℕ) × (InfinitePlace E → ℤ)

-- New.Patching.BaseLevel: Lib/GaloisRep/TaylorWiles.lean, lines 97-117
/-- Base data: a finite set `places` of places; a space `forms` of forms of fixed type at `places`;
a common multiple m of the orders of all stabilisers Γ ∩ gK₀g⁻¹. Here Γ is the group of rational
points and K₀ = `stdLevel E n`. -/
structure BaseLevel where
  /-- The finite set of places of the level. -/
  places : Finset (FinPlace E)
  /-- The space of forms of weight `κ` that have the given type at `places`. -/
  forms : Submodule ℂ (V.forms κ)
  /-- `forms` is kept by every operator that commutes with the maximal level at the places of
  `places` and their conjugates. -/
  map_mem_forms (T : V.forms κ →ₗ[ℂ] V.forms κ) :
    (∀ k : stdLevel E n, Commute (V.formTranslation κ (componentOn n places k)) T) → forms ≤
      forms.comap T
  /-- Some open subgroup acts on `forms` by a character, through its components at the places of
  `places` and their conjugates. -/
  exists_level :
    ∃ (K : Subgroup (Gf E n)) (χ : K →* ℂ),
      K.IsOpen ∧ forms ≤ levelSpace ((V.formTranslation κ).comp (componentOn n places)) K χ
  /-- `m` is a multiple of the order of each stabiliser `Γ ∩ g K₀ g⁻¹`, where `Γ` is the group of
  rational points and `K₀ = stdLevel E n`. -/
  card_aut_dvd (g : Gf E n) : Nat.card (classAut V.Γf (stdLevel E n) g) ∣ m

-- New.Patching.TaylorWilesPlaces: Lib/GaloisRep/TaylorWiles.lean, lines 73-83
/-- Auxiliary places as in the Taylor–Wiles method: for each index `j` a Frobenius datum at a
finite place `w j` of `E`, such that no two of these places are equal or conjugate and `m` divides
`q_j − 1`, where `q_j` is the order of the residue field at `w j`. -/
structure TaylorWilesPlaces (E J : Type) [Field E] [NumberField E] [IsCMField E] (m : ℕ)
    [Algebra E Ω] where
  /-- For each index `j`, the Frobenius datum at the place `w j`. -/
  frobData : J → FrobeniusDatum E
  /-- No two of the places `w j` are equal or conjugate. -/
  apart : IsConjApart (frobData · |>.place)
  /-- `m` divides `q_j − 1` for each `j`. -/
  dvd_q_sub_one (j : J) : m ∣ (frobData j).place.q - 1

-- New.ThePrime: Lib/General/Algebra/AdicCompletion.lean, lines 58-59
/-- The statement that p is prime, as a class that fixes the prime p in scope. -/
class ThePrime (p : outParam ℕ) : Prop extends Fact p.Prime

-- New.PadicIso: Lib/General/Algebra/AdicCompletion.lean, lines 68-71
/-- For a prime ℓ, a choice of ring isomorphism ιℓ from ℂ to the algebraic closure of Q_ℓ. -/
class PadicIso (ℓ : outParam ℕ) [Fact ℓ.Prime] where
  /-- A ring isomorphism from ℂ to the algebraic closure of ℚ_ℓ. -/
  ιℓ : ℂ ≃+* PadicAlgCl ℓ

-- New.CMType: Lib/Adelic/Adeles/Basic.lean, lines 79-82
/-- A CM number field E together with a choice, for each infinite place w of E, of a complex
embedding of E that induces w.
So `[CMType E]` includes the hypothesis that E is a CM number field. -/
class CMType extends NumberField E, IsCMField E, PlaceEmbedding E

-- New.Ω: Lib/ClassField/Places/GaloisDefs.lean, lines 38-41
/-- The field `Ω` is an algebraic closure of `ℚ`: it has characteristic zero, is algebraically
closed and is algebraic over `ℚ`. -/
def Ω : Type := AlgebraicClosure ℚ
  deriving Field, IsAlgClosed, CharZero

-- New.instFieldΩ: Lib/ClassField/Places/GaloisDefs.lean, lines 41-41
  deriving Field, IsAlgClosed, CharZero

-- New.Patching.BaseLevel.IsOffLevel: Lib/GaloisRep/TaylorWiles.lean, lines 175-186
/-- The places off the level `L`: (a) neither `w` nor its conjugate is in `D.places`, and `w` is not
above `ℓ`; (b) for each system `x` of level `L`, the forms of `x` in `D.formsOfLevel L` lie in
`eigenformsAt V κ w (t w)`, where `t = x.heckeEigenvalues` is the chosen system of eigenvalues that
defines `x`. If `w` splits, (b) says that these forms are spherical at `w` with Hecke eigenvalues
`t w`; otherwise it is no condition. -/
def IsOffLevel [ThePrime ℓ] (w : FinPlace E) : Prop :=
  -- (a) `w` and its conjugate are off `D.places`, and `w` is not above `ℓ`
  w ∉ D.places ∧
  star w ∉ D.places ∧
  ↑ℓ ∉ w.asIdeal ∧
  -- (b) the forms of level `L` in each system have its eigenvalues at `w`
  ∀ x ∈ D.Eigensystem L, x.val ⊓ D.formsOfLevel L ≤ eigenformsAt V κ w (x.heckeEigenvalues w)
