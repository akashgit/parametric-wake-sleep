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

-- New.AutChar: Lib/ClassField/HeckeCharacter/Basic.lean, lines 72-74
/-- The group of continuous circle-valued characters of U(1)(𝔸), the norm-one adeles of the CM
field E, trivial on elements coming from E. -/
abbrev AutChar : Type _ := ↥(charsTrivialOnPrincipal E (unitary (𝔸 E)) Subtype.val)

-- New.𝒮: Lib/Weil/Construction/AdelicRepresentation.lean, lines 242-245
/-- The Banach space 𝒮(V) of integrable functions c on 𝔸^n with c(x) = ∫ c(y)β(y,x)e(x−y) dy,
under the L¹ norm; it depends only on the signs of V. -/
def 𝒮 (_ : Space E n s) : Type _ := Model (adelicHeisenberg E s)
  deriving NormedAddCommGroup, NormedSpace ℂ, CompleteSpace

-- New.G: Lib/Adelic/Unitary/Defs.lean, lines 236-238
/-- The adelic unitary group G = G_∞ × G_f for signs s at the infinite places and the identity
matrix at the finite places. -/
abbrev G : Type _ := GInf E s × Gf E n

-- New.PairFock: Lib/Weil/DualPair/WeilAction.lean, lines 317-320
/-- The Fock space for the signs s′_i s_j of Hom(S,T), repeated at every infinite place. -/
abbrev PairFock (E : Type) [Field E] [NumberField E] {n n' : Type} [Fintype n] [DecidableEq n]
    [Fintype n'] [DecidableEq n'] (s : n → ℤˣ) (s' : n' → ℤˣ) : Type :=
  fockSpace (realSigns E (homSigns s s'))

-- New.homSigns: Lib/Weil/DualPair/Defs.lean, lines 74-76
/-- For sign vectors s on n and s′ on n′, the sign vector on n′ × n given by the products
s′(i)s(j). -/
abbrev homSigns (s : n → ℤˣ) (s' : n' → ℤˣ) : n' × n → ℤˣ := pairSign 1 s' s

-- New.Space.hom: Lib/Weil/DualPair/Defs.lean, lines 115-131
/-- The space `Hom(S, T)` of `n' × n` matrices, indexed by pairs (row, column): its Gram matrix is
the Kronecker product `J_T ⊗ (J_S⁻¹)ᵀ`, its point is `x_T ⊗ (x_S⁻¹)ᵀ` (with inverse
`x_T⁻¹ ⊗ x_Sᵀ`), and the coordinate `(i, j)` has the sign `s' i * s j`. -/
@[simps -isSimp J]
def Space.hom : Space E (n' × n) (homSigns s s') where
  J := T.J ⊗ₖ S.J⁻¹ᵀ
  x :=
    { val := T.x ⊗ₖ S.x⁻¹.1ᵀ
      inv := ↑T.x⁻¹ ⊗ₖ S.xᵀ
      val_inv := by simp [← mul_kronecker_mul, ← transpose_mul]
      inv_val := by simp [← mul_kronecker_mul, ← transpose_mul] }
  -- The identity is the Kronecker product of `gram_point` for `T` with the inverse transpose of
  -- `gram_point` for `S`.
  gram_point := by
    simp [gram_point, map_J_inv, map_kronecker, conjTranspose_nonsing_inv, conjTranspose_kronecker,
      conjTranspose_transpose_eq_transpose_conjTranspose, transpose_map, ← mul_kronecker_mul,
      ← transpose_mul]

-- New.𝔸: Lib/Adelic/Adeles/Basic.lean, lines 98-100
/-- The product of one copy of ℂ for each infinite place of E with the finite adeles of E. It is the
adele ring of E when E is totally complex. -/
abbrev 𝔸 : Type _ := (InfinitePlace E → ℂ) × 𝔸f E

-- New.Heisenberg.IsVacuum.Model: Lib/Weil/Construction/HeisenbergModel.lean, lines 296-298
/-- The space of integrable v with v(x) = ∫ v(y) β(y,x) e(x−y) dμ(y), as a type; it carries the
L¹ norm. -/
def IsVacuum.Model : Type _ := ↥he.modelSubmodule

-- New.Fock.realHeisenberg: Lib/Weil/Fock/Basic.lean, lines 68-83
/-- For signs ε, the Heisenberg datum on ℂ^ι given by the continuous unit-modulus bicharacter
β(x,y) = exp((y*εx − x*εy)/2) = exp(i Im y*εx). -/
def realHeisenberg : Heisenberg (ι → ℂ) where
  β x y := Complex.exp ((star y ⬝ᵥ signMatrix ε *ᵥ x - star x ⬝ᵥ signMatrix ε *ᵥ y) / 2)
  add_left x x' y := by
    simp [← exp_add, mulVec_add]
    grind
  add_right x y y' := by
    simp [← exp_add, mulVec_add]
    grind
  self_eq_one x := by simp
  norm_eq_one x y := by
    -- The exponent is purely imaginary.
    simp [signMatrix, dotProduct, mulVec_diagonal, norm_exp, Finset.sum_add_distrib, sub_eq_zero]
    grind
  cont := by fun_prop

-- New.instDecidableEqInfinitePlace_lib: Lib/Adelic/Adeles/Basic.lean, lines 96-96
instance : DecidableEq (InfinitePlace E) := Classical.decEq _

-- New.realSigns: Lib/Weil/Construction/AdelicRepresentation.lean, lines 78-80
/-- The sign function on pairs (infinite place, coordinate) that returns the sign of the
coordinate, ignoring the place. -/
abbrev realSigns : InfinitePlace E × n → ℤˣ := fun p ↦ s p.2

-- New.Fock.normalizedVolume: Lib/General/Analysis/GaussianIntegral.lean, lines 118-120
/-- Lebesgue measure on `ι → ℂ` divided by `π ^ card ι`. -/
noncomputable def normalizedVolume (ι : Type*) [Fintype ι] : Measure (ι → ℂ) :=
  NNReal.pi⁻¹ ^ Fintype.card ι • volume

-- New.Fock.realVac: Lib/Weil/Fock/Basic.lean, lines 85-86
/-- The function on ℂ^ι sending x to exp(−|x|²/2). -/
def realVac : ℂ := Complex.exp (-(star x ⬝ᵥ x) / 2)

-- New.Heisenberg.instNormedAddCommGroupModel: Lib/Weil/Construction/HeisenbergModel.lean, lines 311-315
instance : NormedAddCommGroup he.Model :=
  .induced _ _ he.toL1 fun v w h ↦ Subtype.ext <| funext fun x ↦ by
    -- functions that agree almost everywhere have the same reproducing integrals
    rw [← v.prop.2 x, ← w.prop.2 x]
    exact integral_congr_ae (.mul_right (by simp_all [IsVacuum.toL1, coe]))

-- New.Heisenberg.instAddCommGroupModel: Lib/Weil/Construction/HeisenbergModel.lean, lines 300-300
deriving instance AddCommGroup, Module ℂ for (he.Model)

-- New.Heisenberg.instModuleComplexModel: Lib/Weil/Construction/HeisenbergModel.lean, lines 300-300
deriving instance AddCommGroup, Module ℂ for (he.Model)

-- New.Space.sum: Lib/Adelic/Unitary/ComponentsAndBlockSums.lean, lines 538-544
/-- For spaces V, W with signs s, t, the space with concatenated signs whose matrix and point
are the block diagonal sums of those of V and W. -/
def sum (W : Space E m t) : Space E (n ⊕ m) (s ⊕ᵥ t) where
  J := V.J.fromBlocks 0 0 W.J
  x := blockGL (V.x, W.x)
  gram_point := by
    simp [fromBlocks_conjTranspose, fromBlocks_map, fromBlocks_multiply, gram_point, stdForm]
