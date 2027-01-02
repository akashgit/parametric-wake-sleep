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

-- New.LocProd: Lib/Adelic/Adeles/LocalFactors.lean, lines 431-432
/-- The product of the completions E_w over the places w in P. -/
abbrev LocProd : Type := ∀ w : P, LocField w.val

-- New.SemilocalField: Lib/Adelic/Adeles/LocalFactors.lean, lines 345-368
/-- Conditions met by a finite product of non-archimedean local fields: a locally compact ring with
Haar measure, compact open subring O of volume one, an element ϖ of O that is invertible in F and
topologically nilpotent, and `New.IsValuationPair O`. -/
class SemilocalField (F : Type*) extends CommRing F, TopologicalSpace F, MeasureSpace F,
  IsTopologicalRing F, PolishSpace F, LocallyCompactSpace F, BorelSpace F,
  volume.IsAddHaarMeasure where
  /-- The ring of integers. -/
  O : Subring F
  /-- The element called the uniformiser: a unit of `F`, only required to be integral and
  topologically nilpotent. -/
  ϖ : Fˣ
  /-- The uniformiser is integral. -/
  ϖ_mem : ↑ϖ ∈ O
  /-- The ring of integers is compact. -/
  isCompact_O : IsCompact (O : Set F)
  /-- The Haar measure gives the ring of integers volume one. -/
  volume_O : volume O = 1
  /-- The ring of integers is open. -/
  isOpen_O : _root_.IsOpen O.carrier
  /-- The powers of the uniformiser tend to zero. -/
  isTopologicallyNilpotent_ϖ : IsTopologicallyNilpotent ϖ.1
  /-- As in a product of valuation rings, for `a, b` in `F` there is an idempotent `e` of `O` such
  that `a` and `b` are `O`-multiples of `(1 - e) a + e b`. -/
  isValuationPair : IsValuationPair O

-- New.instGroupGf: Lib/Adelic/Unitary/Defs.lean, lines 186-186
  deriving Group, TopologicalSpace, MeasurableSpace, DistribMulAction _ (n → 𝔸f E), PolishSpace,

-- New.stdLevel: Lib/Adelic/Unitary/Defs.lean, lines 226-228
/-- The subgroup K_0 = G_f ∩ GL_n(Ô) of the finite adelic unitary group, the stabiliser of the
standard lattice Ô^n. -/
def stdLevel : Subgroup (Gf E n) := (intGL n (Ô E)).subgroupOf (U 1)

-- New.𝒮: Lib/Weil/Construction/AdelicRepresentation.lean, lines 242-245
/-- The Banach space 𝒮(V) of integrable functions c on 𝔸^n with c(x) = ∫ c(y)β(y,x)e(x−y) dy,
under the L¹ norm; it depends only on the signs of V. -/
def 𝒮 (_ : Space E n s) : Type _ := Model (adelicHeisenberg E s)
  deriving NormedAddCommGroup, NormedSpace ℂ, CompleteSpace

-- New.homSigns: Lib/Weil/DualPair/Defs.lean, lines 74-76
/-- For sign vectors s on n and s′ on n′, the sign vector on n′ × n given by the products
s′(i)s(j). -/
abbrev homSigns (s : n → ℤˣ) (s' : n' → ℤˣ) : n' × n → ℤˣ := pairSign 1 s' s

-- New.instNormedAddCommGroup𝒮: Lib/Weil/Construction/AdelicRepresentation.lean, lines 245-245
  deriving NormedAddCommGroup, NormedSpace ℂ, CompleteSpace

-- New.instNormedSpaceComplex𝒮: Lib/Weil/Construction/AdelicRepresentation.lean, lines 245-245
  deriving NormedAddCommGroup, NormedSpace ℂ, CompleteSpace

-- New.G: Lib/Adelic/Unitary/Defs.lean, lines 236-238
/-- The adelic unitary group G = G_∞ × G_f for signs s at the infinite places and the identity
matrix at the finite places. -/
abbrev G : Type _ := GInf E s × Gf E n

-- New.𝔸f: Lib/Adelic/Adeles/Basic.lean, lines 93-94
/-- The ring of finite adeles of the number field E. -/
abbrev 𝔸f : Type _ := FiniteAdeleRing (𝓞 E) E
