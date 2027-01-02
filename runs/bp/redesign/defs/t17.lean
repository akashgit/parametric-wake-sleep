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

-- New.Space.Splitting: Lib/Weil/MixedModel/IsotropicSplitting.lean, lines 287-309
/-- A Witt decomposition `V = (l E^p ⊕ k E^p) ⊥ i V₀` over `E`: isotropic frames `l`, `k` with
`lᴴ J k = 1`, an isometry `i` from `V₀` orthogonal to both, and `rk V = rk V₀ + 2 p`. -/
structure Space.Splitting (p : Type*) [Fintype p] [DecidableEq p] where
  /-- The frame k, whose columns span one isotropic subspace. -/
  k : Matrix n p E
  /-- The frame l, whose columns span the dual isotropic subspace. -/
  l : Matrix n p E
  /-- The matrix i of the embedding of V₀ into V. -/
  i : Matrix n n₀ E
  /-- `k` is isotropic: `kᴴ J k = 0`. -/
  gram_kk : kᴴ * V.J * k = 0
  /-- `l` is isotropic: `lᴴ J l = 0`. -/
  gram_ll : lᴴ * V.J * l = 0
  /-- `l` and `k` are dual: `lᴴ J k = 1`. -/
  gram_lk : lᴴ * V.J * k = 1
  /-- `i` is an isometry: `iᴴ J i` is the Gram matrix `V₀.J` of `V₀`. -/
  gram_ii : iᴴ * V.J * i = V₀.J
  /-- The image of i is orthogonal to k. -/
  gram_ik : iᴴ * V.J * k = 0
  /-- The image of i is orthogonal to l. -/
  gram_il : iᴴ * V.J * l = 0
  /-- The rank of V is the rank of V₀ plus twice the number of columns of k. -/
  protected card_eq : card n = card n₀ + 2 * card p

-- New.Exchange.IsBaseAdapted: Lib/Weil/MixedModel/AdaptedSplitting.lean, lines 88-96
/-- The splitting `D` of `V'` over `V` (with `card p` hyperbolic planes) is adapted: the adelic
matrix with column blocks `lAdelic`, `kAdelic`, `iAdelic` has orthonormal columns at every infinite
place and integral entries at every finite place. -/
class IsBaseAdapted {E : Type} [Field E] [CMType E] {n m p : Type} [Fintype n]
    [DecidableEq n] [Fintype m] [DecidableEq m] [Fintype p] [DecidableEq p] {s : n → ℤˣ}
    {t : m → ℤˣ} {V' : Space E m t} {V : Space E n s} (D : V'.Splitting V p) : Prop where
  /-- The block matrix of the three adelic frames is orthonormal at the infinite places and integral
  at the finite places. -/
  isOrthoIntegral : IsOrthoIntegral ((D.lAdelic.fromCols D.kAdelic).fromCols D.iAdelic)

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

-- New.Exchange.IsSchwartzVector: Lib/Weil/Fock/WeightedNorms.lean, lines 106-107
/-- The Fock vector v is a Schwartz vector: all its moments `fockMoment N v` are finite. -/
def _root_.New.Exchange.IsSchwartzVector : Prop := ∀ N : ℕ, fockMoment N v ≠ ⊤

-- New.U: Lib/General/Groups/CongruenceSubgroups.lean, lines 300-306
/-- The unitary group U(J) of a matrix J over a commutative ring with involution: the g in
GL_n(R) with gᴴJg = J. -/
def U (J : Matrix n n R) : Subgroup (GL n R) where
  carrier := {g : GL n R | g.1ᴴ * J * g.1 = J}
  mul_mem' := gram_mul_of_gram_eq
  one_mem' := by simp
  inv_mem' := gram_inv_of_gram_eq

-- New.signMatrix: Lib/General/Groups/CongruenceSubgroups.lean, lines 158-159
/-- The diagonal complex matrix whose entries are the signs s_i = ±1. -/
def signMatrix (s : n → ℤˣ) : Matrix n n ℂ := Matrix.diagonal fun i : n ↦ (s i : ℂ)

-- New.instDecidableEqInfinitePlace_lib: Lib/Adelic/Adeles/Basic.lean, lines 96-96
instance : DecidableEq (InfinitePlace E) := Classical.decEq _

-- New.realSigns: Lib/Weil/Construction/AdelicRepresentation.lean, lines 78-80
/-- The sign function on pairs (infinite place, coordinate) that returns the sign of the
coordinate, ignoring the place. -/
abbrev realSigns : InfinitePlace E × n → ℤˣ := fun p ↦ s p.2

-- New.homSigns: Lib/Weil/DualPair/Defs.lean, lines 74-76
/-- For sign vectors s on n and s′ on n′, the sign vector on n′ × n given by the products
s′(i)s(j). -/
abbrev homSigns (s : n → ℤˣ) (s' : n' → ℤˣ) : n' × n → ℤˣ := pairSign 1 s' s

-- New.GInf: Lib/Adelic/Unitary/Defs.lean, lines 232-234
/-- The archimedean unitary group G_∞ for signs s: one copy of the complex unitary group U(diag
s) = `USign s`, the g in GL_n(ℂ) with gᴴ diag(s) g = diag(s), for each infinite place of E. -/
abbrev GInf : Type _ := InfinitePlace E → USign s

-- New.USign: Lib/General/Groups/CongruenceSubgroups.lean, lines 308-309
/-- For a vector of signs ε, the unitary group U(J) of the diagonal matrix J=diag(ε). -/
abbrev USign (ε : n → ℤˣ) := U (signMatrix ε)
