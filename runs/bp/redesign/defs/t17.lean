-- New.Exchange.IsPeriodIdentity: New/Determinant/Exchange/LargeTriple.lean, lines 762-790
/-- The identity of periods over `[U W₁]` for a tame character `𝔠` of weight `μ` (an integer for
each infinite place) and real data `v` of `(X, V' ⊕ W₁)` and `v'` of `(X, V')`, with weight function
`ρ` and period `I₀`. For each real point `h` there is `p` in `U V' × U W₁` with the following
property for all invertible `B`, characters `β`, vectors `f`, matrices `x` and points `g`, `y`. Take
the slice of `v` at `(p h)⁻¹ (B, 0)`, where `p` is read at the infinite places, and move it by `p h`
in the real Weil representation `realPairWeil`, in which `p h` acts by its Fock operator times
`∏_w det ^ (⌊n / 2⌋ - μ w)`. Integrate over `u ∈ [U W₁]` its theta functional for the vector
`f ⊠ (χ⁻¹ ∘ det)` at `(x, 0)` and `(g, y ⊕ u)`, with characters `γ` and `γ β`. The result is
`ρ h * I₀ / (ν(z / z̄) |z|^(n/2))` times the theta functional for `f` at `x` and `(g, y)`, with
characters `γ` and `β`, of the slice of `v'` at `B`. Here `z` is the idele equal to `det B` at the
infinite places and to `1` at the finite places, `ν` is `𝔠.character`, `n` is the rank of `W₁`, and
`γ = rankTwist ν⁻¹ n` is `ν⁻¹ υ ^ ⌊n / 2⌋` with `υ` the splitting character of the Weil data. -/
def IsPeriodIdentity (v : PairFock E r (t' ⊕ᵥ s)) (v' : PairFock E r t')
    (ρ : GInf E (t' ⊕ᵥ s) → ℝ) (I₀ : ℂ) : Prop :=
  let γ : AutChar E := rankTwist 𝔠.character⁻¹ n
  ∀ h : GInf E (t' ⊕ᵥ s), ∃ p : G E t' × G E s,
    ∀ (B : GL b (𝔸 E)) (β : AutChar E) (f : 𝒮 (W₁.hom V')) (x : Matrix b n (𝔸 E)) (g : G E s)
      (y : G E t'),
      ∫ u : G E s, thetaOnRealData W₁ (V'.sum W₁) γ (γ * β)
          (Space.boxProd (homSigns_sum_target signs_comp_refl) f
            (namedVector W₁ W₁ (stdColDatum 𝔠.semilocalChar 1) 𝔠.readsAt))
          (fromRows x 0) (g, G.sum (y, u))
          (realPairWeil (fun w : NumberField.InfinitePlace E ↦ card n / 2 - μ w) 0
            (1, (G.sum p).1 * h) (realSlice D (V'.sum W₁)
              (G.adeleMatrix ((G.sum p).1 * h, 1)⁻¹ * fromRows B.val (0 : Matrix n b (𝔸 E))) v))
          ∂W₁.quotMeasure =
        ρ h * I₀ / (𝔠.character.baseChange.val (realIdele (infiniteDet B)) *
            √(ideleAbs (realIdele (infiniteDet B))) ^ card n) *
          thetaOnRealData W₁ V' γ β f x (g, y) (realSlice D V' B v')

-- New.GInf: Lib/Adelic/Unitary/Defs.lean, lines 232-234
/-- The archimedean unitary group G_∞ for signs s: one copy of the complex unitary group U(diag
s) = `USign s`, the g in GL_n(ℂ) with gᴴ diag(s) g = diag(s), for each infinite place of E. -/
abbrev GInf : Type _ := InfinitePlace E → USign s

-- New.Exchange.thetaLarge: Lib/Weil/DualPair/ThetaIntegrals.lean, lines 391-399
/-- The theta integral over [U(T)] of the datum `localDatum` with real part `v`, the function `Φ`
at the ramified places `𝔠.ramifiedPlaces` of the split tame character `𝔠`, and the vacuum elsewhere;
both characters are `rankTwist 𝔠.character⁻¹ n`, that is ν⁻¹υ^⌊n/2⌋ with n = rk S and υ restricted
to the norm-one ideles. -/
noncomputable abbrev thetaLarge
    (v : Heisenberg.IsVacuum.Model (Fock.realHeisenberg (realSigns E (homSigns s s'))))
    (Φ : Matrix n' n (LocProd 𝔠.ramifiedPlaces) → ℂ) : G E s → ℂ :=
  thetaIntegral S T (rankTwist 𝔠.character⁻¹ n) (rankTwist 𝔠.character⁻¹ n)
    (localDatum S T v Φ 𝔠.readsAt)

-- New.stdColDatum: Lib/SiegelWeil/Tower/LineGaussSums.lean, lines 73-75
/-- For a matrix `s` with rows indexed by `b`, the function sending an integral `y` with `det (s y)`
a unit of `O` to `χ⁻¹ (det (s y))`, and every other `y` to zero. -/
def stdColDatum (y : Matrix n b F) : ℂ := if IsIntMatrix O y then invOnUnits χ (s * y).det else 0

-- New.Exchange.SplitTameChar.semilocalChar: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 348-351
/-- The character t ↦ ν(t/t̄) of ∏_{w∈S} E_w, t read as an idele supported on S, extended by 0
to non-invertible elements. -/
abbrev semilocalChar : MulChar ((i : 𝔠.ramifiedPlaces) → LocField (i : FinPlace E)) ℂ :=
  localChar 𝔠.ramifiedPlaces 𝔠.character.baseChange 0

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

-- New.signMatrix: Lib/General/Groups/CongruenceSubgroups.lean, lines 158-159
/-- The diagonal complex matrix whose entries are the signs s_i = ±1. -/
def signMatrix (s : n → ℤˣ) : Matrix n n ℂ := Matrix.diagonal fun i : n ↦ (s i : ℂ)
