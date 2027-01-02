-- New.pairWeil: Lib/Weil/DualPair/Defs.lean, lines 178-183
/-- The representation (g, h) ↦ a(det h) b(det g)⁻¹ ω(x ↦ hxg⁻¹) of the product of the two adelic
unitary groups on the data space of Hom(S, T). -/
def pairWeil : G E s × G E s' →* 𝒮 (S.hom T) →L[ℂ] 𝒮 (S.hom T) where
  toFun p := pairChar a b p • (S.hom T).ω (G.onHom p)
  map_one' := by simp
  map_mul' := by simp [← smul_mul_smul]

-- New.rankTwist: Lib/Weil/DualPair/Defs.lean, lines 151-153
/-- For a character a of [U(1)] and a finite index set of size n, the character a·υ^⌊n/2⌋ of [U(1)],
where υ is restricted to the norm-one ideles (`upsilonU1`). -/
def rankTwist (n : Type*) [Fintype n] : AutChar E := a * upsilonU1 ^ (Fintype.card n / 2)

-- New.Exchange.localDatum: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 304-307
/-- The datum in 𝒮(Hom(S,T)) with real part v, the function Ψ of the components at the places A read
through π, and the vacuum elsewhere. -/
abbrev localDatum (Ψ : Matrix n' n F → ℂ) (r : ReadsAt A π) : 𝒮 (S.hom T) :=
  (S.hom T).integrated v (delta% namedVector S T Ψ r)

-- New.stdRowDatum: Lib/SiegelWeil/Tower/LineGaussSums.lean, lines 77-79
/-- The function sending `x` to `χ⁻¹` of the determinant of the square matrix with rows those of
`s` and `x`, ordered by `e`, if that matrix lies in `GL_n(O)`, and to zero otherwise. -/
def stdRowDatum (x : Matrix a n F) : ℂ := stdColDatum χ 1 ((s.fromRows x).submatrix e.symm id)

-- New.Exchange.SplitTameChar.semilocalChar: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 348-351
/-- The character t ↦ ν(t/t̄) of ∏_{w∈S} E_w, t read as an idele supported on S, extended by 0
to non-invertible elements. -/
abbrev semilocalChar : MulChar ((i : 𝔠.ramifiedPlaces) → LocField (i : FinPlace E)) ℂ :=
  localChar 𝔠.ramifiedPlaces 𝔠.character.baseChange 0

-- New.Exchange.SplitTameChar.readsAt: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 282-288
/-- The projection to the ramified places of `𝔠` reads the components there. -/
lemma SplitTameChar.readsAt : ReadsAt 𝔠.ramifiedPlaces (evalPlaces 𝔠.ramifiedPlaces) := by
  -- the section is extension by zero
  have h_dis : (𝔠.ramifiedPlaces : Set (FinPlace E)).IsConjDisjoint := by grind [star_notMem]
  refine ⟨h_dis, ?_, by fun_prop, adeleOfLocal 𝔠.ramifiedPlaces, continuous_adeleOfLocal _,
    evalPlaces_adeleOfLocal _, adeleOfLocal_evalPlaces _⟩
  simp [mem_O_locProd, idem_mul_mem_Ô]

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

-- New.Exchange.SplitTameChar: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 208-228
/-- A character ν (`character`) of [U(1)] of weight e, with e(v) > 0 for every v, and with tame part
ψ (`tamePart`) non-trivial exactly on a non-empty finite set S (`ramifiedPlaces`) of places disjoint
from its conjugate. -/
structure SplitTameChar (e : InfinitePlace E → ℤ) where
  /-- The character of the norm-one adeles. -/
  character : AutChar E
  /-- The tame part of `character`: a character of the residue field at each finite place. -/
  tamePart (w : FinPlace E) : MulChar (ResField w) ℂ
  /-- `character` has weight `e` and tame part `tamePart`. -/
  hasWeight : character.HasWeight e tamePart
  /-- The set of ramified places. -/
  ramifiedPlaces : Finset (FinPlace E)
  /-- At least one place is ramified. -/
  nonempty : ramifiedPlaces.Nonempty
  /-- The conjugate of a place of `ramifiedPlaces` is not in `ramifiedPlaces`; in particular these
  places are split. -/
  star_notMem : ∀ w ∈ ramifiedPlaces, star w ∉ ramifiedPlaces
  /-- The residue character `tamePart w` is non-trivial exactly when `w` is in `ramifiedPlaces`. -/
  ne_one_iff (w : FinPlace E) : tamePart w ≠ 1 ↔ w ∈ ramifiedPlaces
  /-- Every component of the weight `e` is positive. -/
  weight_pos (v : InfinitePlace E) : 0 < e v

-- New.PairFock: Lib/Weil/DualPair/WeilAction.lean, lines 317-320
/-- The Fock space for the signs s′_i s_j of Hom(S,T), repeated at every infinite place. -/
abbrev PairFock (E : Type) [Field E] [NumberField E] {n n' : Type} [Fintype n] [DecidableEq n]
    [Fintype n'] [DecidableEq n'] (s : n → ℤˣ) (s' : n' → ℤˣ) : Type :=
  fockSpace (realSigns E (homSigns s s'))

-- New.AutChar: Lib/ClassField/HeckeCharacter/Basic.lean, lines 72-74
/-- The group of continuous circle-valued characters of U(1)(𝔸), the norm-one adeles of the CM
field E, trivial on elements coming from E. -/
abbrev AutChar : Type _ := ↥(charsTrivialOnPrincipal E (unitary (𝔸 E)) Subtype.val)

-- New.IsIntMatrix: Lib/General/LinearAlgebra/IntegralLattices.lean, lines 461-462
/-- All entries of the matrix M lie in R. -/
def IsIntMatrix : Prop := ∀ (i : m) (j : n), M i j ∈ R

-- New.Gf: Lib/Adelic/Unitary/Defs.lean, lines 183-187
/-- The finite adelic unitary group G_f: matrices g in GL_n(𝔸_f) with gᴴg = 1. -/
@[instance_reducible]
def Gf : Type _ := ↥(U (1 : Matrix n n (𝔸f E)))
  deriving Group, TopologicalSpace, MeasurableSpace, DistribMulAction _ (n → 𝔸f E), PolishSpace,
  CoeOut _ (GL n (𝔸f E)), CoeOut _ (Matrix n n (𝔸f E)), SecondCountableTopology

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

-- New.LocProd: Lib/Adelic/Adeles/LocalFactors.lean, lines 431-432
/-- The product of the completions E_w over the places w in P. -/
abbrev LocProd : Type := ∀ w : P, LocField w.val

-- New.instGroupGf: Lib/Adelic/Unitary/Defs.lean, lines 186-186
  deriving Group, TopologicalSpace, MeasurableSpace, DistribMulAction _ (n → 𝔸f E), PolishSpace,

-- New.stdLevel: Lib/Adelic/Unitary/Defs.lean, lines 226-228
/-- The subgroup K_0 = G_f ∩ GL_n(Ô) of the finite adelic unitary group, the stabiliser of the
standard lattice Ô^n. -/
def stdLevel : Subgroup (Gf E n) := (intGL n (Ô E)).subgroupOf (U 1)

-- New.instNormedAddCommGroup𝒮: Lib/Weil/Construction/AdelicRepresentation.lean, lines 245-245
  deriving NormedAddCommGroup, NormedSpace ℂ, CompleteSpace
