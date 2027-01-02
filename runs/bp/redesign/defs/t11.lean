-- New.Modulus.ResidueRing: Lib/Weil/DualPair/Defs.lean, lines 219-220
/-- The residue ring O_E/𝔪 of the modulus 𝔪. -/
abbrev ResidueRing : Type _ := 𝓞 E ⧸ 𝔪.ideal

-- New.Space.Form: Lib/Adelic/AutomorphicForms/Basic.lean, lines 228-232
/-- The complex vector space of forms of type e for V, namely the type of elements of
`New.Space.formSubmodule`. -/
def Form : Type :=
  V.formSubmodule e
  deriving AddCommGroup, Module ℂ

-- New.Exchange.modTransposedLift: Lib/Weil/Seesaw.lean, lines 92-96
/-- The transposed lift of forms of type e′ on T to forms of type e on S, for the same kernel and
datum as `New.Exchange.modLift`. No complex conjugation enters. -/
abbrev modTransposedLift (e' : GInf E s' → ℂ) (e : GInf E s → ℂ) : T.Form e' →ₗ[ℂ] S.Form e :=
  formLift (pairThetaKer S T (a n) (a n')).swap e' e
    (modDatum S T 𝔪 Ψ (polyVector (realSigns E (homSigns s s')) P))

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

-- New.Modulus: Lib/Weil/DualPair/Defs.lean, lines 205-213
/-- A modulus: a nonzero ideal of O_E prime to its complex conjugate, that is, no prime w divides
it together with its conjugate w̄. -/
structure Modulus where
  /-- The ideal `𝔪` of the ring of integers of `E`. -/
  ideal : Ideal (𝓞 E)
  /-- The ideal is not zero. -/
  ne_bot : ideal ≠ ⊥
  /-- No prime `w` divides the ideal together with its complex conjugate `star w`. -/
  not_le_star (w : FinPlace E) : ideal ≤ w → ¬ideal ≤ star w

-- New.CMType: Lib/Adelic/Adeles/Basic.lean, lines 79-82
/-- A CM number field E together with a choice, for each infinite place w of E, of a complex
embedding of E that induces w.
So `[CMType E]` includes the hypothesis that E is a CM number field. -/
class CMType extends NumberField E, IsCMField E, PlaceEmbedding E

-- New.WeilData: Lib/Weil/Construction/WeilData.lean, lines 69-89
/-- Weil data on E, which contains a primitive 5040th root of unity (`New.HasPrimitiveRoot5040`;
then E/E⁺ is unramified at the finite places): ȷ = −ȷ̄ in E with Im τȷ > 0 and (1 − ȷ⁻¹)/2 integral,
a finite idele α making Ô self-dual for the pairing (z, u) ↦ ψ_f(ȷαᾱzu) of finite adeles z, u, and a
splitting character υ equal to −1 at uniformisers of places w = w̄. -/
class WeilData extends HasPrimitiveRoot5040 E, SplittingChar E where
  /-- The element ȷ of E. -/
  j : E
  /-- ȷ is purely imaginary: its conjugate is −ȷ. -/
  star_j : star j = -j
  /-- ȷ has positive imaginary part under each embedding of the CM type. -/
  im_pos (w : InfinitePlace E) : 0 < (Φ w j).im
  /-- The finite idele α of E. -/
  α : (𝔸f E)ˣ
  /-- At every finite place w, the order of ȷαᾱ is minus the order of the different of E. -/
  self_dual (w : IsDedekindDomain.HeightOneSpectrum (𝓞 E)) :
      v ((algebraMap E (𝔸f E) j * α.1 * star α.1) w) =
        .exp (multiplicity w.asIdeal (differentIdeal ℤ (𝓞 E)))
  /-- c₀ = (1 − ȷ⁻¹) / 2 is an algebraic integer. -/
  isIntegral_traceOne : IsIntegral ℤ ((1 - j⁻¹) / 2)
  /-- At a finite place w fixed by conjugation, υ is −1 on the chosen uniformiser. -/
  υ_inert (w : FinPlace E) : star w = w → υ.atUniformizer w = -1

-- New.AutChar: Lib/ClassField/HeckeCharacter/Basic.lean, lines 72-74
/-- The group of continuous circle-valued characters of U(1)(𝔸), the norm-one adeles of the CM
field E, trivial on elements coming from E. -/
abbrev AutChar : Type _ := ↥(charsTrivialOnPrincipal E (unitary (𝔸 E)) Subtype.val)

-- New.GInf: Lib/Adelic/Unitary/Defs.lean, lines 232-234
/-- The archimedean unitary group G_∞ for signs s: one copy of the complex unitary group U(diag
s) = `USign s`, the g in GL_n(ℂ) with gᴴ diag(s) g = diag(s), for each infinite place of E. -/
abbrev GInf : Type _ := InfinitePlace E → USign s

-- New.Space.instAddCommGroupForm: Lib/Adelic/AutomorphicForms/Basic.lean, lines 232-232
  deriving AddCommGroup, Module ℂ

-- New.Space.instModuleComplexForm: Lib/Adelic/AutomorphicForms/Basic.lean, lines 232-232
  deriving AddCommGroup, Module ℂ
