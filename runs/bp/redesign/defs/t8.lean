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

-- New.G: Lib/Adelic/Unitary/Defs.lean, lines 236-238
/-- The adelic unitary group G = G_∞ × G_f for signs s at the infinite places and the identity
matrix at the finite places. -/
abbrev G : Type _ := GInf E s × Gf E n

-- New.LocProd: Lib/Adelic/Adeles/LocalFactors.lean, lines 431-432
/-- The product of the completions E_w over the places w in P. -/
abbrev LocProd : Type := ∀ w : P, LocField w.val

-- New.Exchange.thetaIntegral: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 309-312
/-- The function g ↦ ∫ θ^{S,T}_{a,b}(f)(g,h) dh on U(S) = G E s, for f in 𝒮(Hom(S,T)). Here h runs
over U(T) = G E s', and dh is the measure `T.quotMeasure` on [U(T)]. It is the integral of the theta
kernel `New.pairTheta` over [U(T)], for arbitrary characters a and b of U(1)(𝔸). -/
def thetaIntegral (g : G E s) : ℂ := ∫ h : G E s', pairTheta S T a b f (g, h) ∂T.quotMeasure

-- New.rankTwist: Lib/Weil/DualPair/Defs.lean, lines 151-153
/-- For a character a of [U(1)] and a finite index set of size n, the character a·υ^⌊n/2⌋ of [U(1)],
where υ is restricted to the norm-one ideles (`upsilonU1`). -/
def rankTwist (n : Type*) [Fintype n] : AutChar E := a * upsilonU1 ^ (Fintype.card n / 2)

-- New.AutChar: Lib/ClassField/HeckeCharacter/Basic.lean, lines 72-74
/-- The group of continuous circle-valued characters of U(1)(𝔸), the norm-one adeles of the CM
field E, trivial on elements coming from E. -/
abbrev AutChar : Type _ := ↥(charsTrivialOnPrincipal E (unitary (𝔸 E)) Subtype.val)

-- New.𝔸: Lib/Adelic/Adeles/Basic.lean, lines 98-100
/-- The product of one copy of ℂ for each infinite place of E with the finite adeles of E. It is the
adele ring of E when E is totally complex. -/
abbrev 𝔸 : Type _ := (InfinitePlace E → ℂ) × 𝔸f E

-- New.𝔸f: Lib/Adelic/Adeles/Basic.lean, lines 93-94
/-- The ring of finite adeles of the number field E. -/
abbrev 𝔸f : Type _ := FiniteAdeleRing (𝓞 E) E

-- New.charsTrivialOnPrincipal: Lib/ClassField/HeckeCharacter/Basic.lean, lines 60-66
/-- The group of continuous circle-valued characters of a topological monoid `G` that are trivial at
every `x` whose image under `f` lies in the diagonal copy of `E` in its adeles. -/
def charsTrivialOnPrincipal (f : G → 𝔸 E) : Subgroup (G →ₜ* Circle) where
  carrier := {χ : G →ₜ* Circle | ∀ x : G, f x ∈ toAdele.range → χ x = 1}
  mul_mem' hχ hχ' x hx := by simp [hχ x hx, hχ' x hx]
  one_mem' := by simp
  inv_mem' hχ x hx := by simp [hχ x hx]

-- New.instStarRing𝔸f: Lib/Adelic/Adeles/Basic.lean, lines 800-803
instance : StarRing (𝔸f E) :=
  -- conjugation is an involution on `E`, which is dense
  starRingOfInvolution (adeleMap (starRingEnd E))
    (denseRange_algebraMap_finAdele.eq fun x : E ↦ by simp)

-- New.Exchange.localDatum: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 304-307
/-- The datum in 𝒮(Hom(S,T)) with real part v, the function Ψ of the components at the places A read
through π, and the vacuum elsewhere. -/
abbrev localDatum (Ψ : Matrix n' n F → ℂ) (r : ReadsAt A π) : 𝒮 (S.hom T) :=
  (S.hom T).integrated v (delta% namedVector S T Ψ r)

-- New.FinPlace: Lib/Adelic/Adeles/Basic.lean, lines 90-91
/-- The set of finite places of E, that is, nonzero prime ideals of its ring of integers. -/
abbrev FinPlace : Type _ := HeightOneSpectrum (𝓞 E)

-- New.evalPlaces: Lib/Adelic/Adeles/SemilocalProducts.lean, lines 97-100
/-- The ring homomorphism sending a finite adele to its components at the places of the finite
set `P`. -/
@[simps!]
noncomputable def evalPlaces : 𝔸f E →+* LocProd P := RingHom.pi fun w ↦ evalAt w.1

-- New.GInf: Lib/Adelic/Unitary/Defs.lean, lines 232-234
/-- The archimedean unitary group G_∞ for signs s: one copy of the complex unitary group U(diag
s) = `USign s`, the g in GL_n(ℂ) with gᴴ diag(s) g = diag(s), for each infinite place of E. -/
abbrev GInf : Type _ := InfinitePlace E → USign s

-- New.USign: Lib/General/Groups/CongruenceSubgroups.lean, lines 308-309
/-- For a vector of signs ε, the unitary group U(J) of the diagonal matrix J=diag(ε). -/
abbrev USign (ε : n → ℤˣ) := U (signMatrix ε)
