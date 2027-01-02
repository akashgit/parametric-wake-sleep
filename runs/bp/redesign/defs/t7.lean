-- New.G: Lib/Adelic/Unitary/Defs.lean, lines 236-238
/-- The adelic unitary group G = G_∞ × G_f for signs s at the infinite places and the identity
matrix at the finite places. -/
abbrev G : Type _ := GInf E s × Gf E n

-- New.Exchange.thetaOnRealData: New/Determinant/Exchange/LargeTriple.lean, lines 70-79
/-- The functional v ↦ θ(ϱ(x) ω_{α,γ}(p) (v ⊗ F)) on real data v of the pair (W₁, V): the value of
the theta distribution θ at the Schwartz vector with real part v and
finite part given by a vector F, moved first by the Weil representation ω_{α,γ} = `pairWeil` with
characters α, γ at a point p of U(W₁) × U(V) and then by the Heisenberg translation ϱ by an adelic
matrix x. -/
noncomputable def thetaOnRealData (α γ : AutChar E) (F : 𝒮 (W₁.hom V)) (x : Matrix a n (𝔸 E))
    (p : G E s × G E t) :
    Heisenberg.IsVacuum.Model (Fock.realHeisenberg (realSigns E (homSigns s t))) →L[ℂ] ℂ :=
  θ (W₁.hom V) ∘L ϱ (W₁.hom V) (matrixToVec x) ∘L pairWeil W₁ V α γ p ∘L
    (integrated (W₁.hom V)).flip F

-- New.Space.sum: Lib/Adelic/Unitary/ComponentsAndBlockSums.lean, lines 538-544
/-- For spaces V, W with signs s, t, the space with concatenated signs whose matrix and point
are the block diagonal sums of those of V and W. -/
def sum (W : Space E m t) : Space E (n ⊕ m) (s ⊕ᵥ t) where
  J := V.J.fromBlocks 0 0 W.J
  x := blockGL (V.x, W.x)
  gram_point := by
    simp [fromBlocks_conjTranspose, fromBlocks_map, fromBlocks_multiply, gram_point, stdForm]

-- New.G.sum: Lib/Adelic/Unitary/ComponentsAndBlockSums.lean, lines 428-433
/-- The block diagonal embedding of the product of the adelic unitary groups for signs s and t
into the one for the concatenated signs. -/
def G.sum : G E s × G E t →* G E (s ⊕ᵥ t) :=
  .prod (.mk' (fun g w ↦ U.sum (signMatrix_sum s t) (g.1.1 w, g.2.1 w))
      (by simp [← map_mul, funext_iff]))
    ((U.sum (by simp)).comp (.prodMap (.snd (GInf E s) (Gf E n)) (.snd (GInf E t) (Gf E m))))

-- New.rankTwist: Lib/Weil/DualPair/Defs.lean, lines 151-153
/-- For a character a of [U(1)] and a finite index set of size n, the character a·υ^⌊n/2⌋ of [U(1)],
where υ is restricted to the norm-one ideles (`upsilonU1`). -/
def rankTwist (n : Type*) [Fintype n] : AutChar E := a * upsilonU1 ^ (Fintype.card n / 2)

-- New.Space.boxProd: Lib/Weil/Construction/ProductsAndTransport.lean, lines 123-148
/-- For a sign-compatible splitting of the coordinates, the bounded bilinear map 𝒮(V₁) × 𝒮(V₂) →
𝒮(V), c₁ ⊠ c₂ = ∬ c₁(y₁)c₂(y₂) ϱ(y₁,0)ϱ(0,y₂)vac dy₁dy₂, where ϱ(y)c(x) = β(y,x)c(x−y). It is the
product of the underlying functions, see `New.Space.boxProd_val`. -/
def boxProd : 𝒮 V₁ →L[ℂ] 𝒮 V₂ →L[ℂ] 𝒮 V :=
  tmul
    { -- Join two vectors into one on `n₁ ⊕ n₂`, then relabel the coordinates along `e`.
      equiv :=
        ContinuousAddEquiv.trans
          (ContinuousAddEquiv.symm
            (ContinuousAddEquiv.mk' Homeomorph.sumArrowHomeomorphProdArrow (by simp [funext_iff])))
          { toFun x := x ∘ e.symm
            invFun x := x ∘ e
            left_inv := by cat_disch
            right_inv := by cat_disch
            map_add' := by cat_disch }
      -- Both `β` and the vacuum are products over the coordinates.
      beta_equiv := by
        simp +singlePass [adelicHeisenberg_beta_eq_prod]
        simp_all [funext_iff, reindex_equiv e]
        -- What is left differs only by unfolding the joining of two vectors.
        exact fun _ _ _ _ ↦ rfl
      vac_equiv := by
        simp +singlePass [vacuumFn_eq_prod]
        simp_all [funext_iff, reindex_equiv e]
        -- As for `beta_equiv`.
        exact fun _ _ ↦ rfl }

-- New.homSigns_sum_target: Lib/Weil/DualPair/FiniteAction.lean, lines 298-306
/-- Let the bijection `e : n₁ ⊕ n₂ ≃ n` split the signs `s` into `s₁` and `s₂`. Then the induced
bijection `n₁ × n' ⊕ n₂ × n' ≃ n × n'` splits the signs `homSigns s' s` into `homSigns s' s₁` and
`homSigns s' s₂`. -/
lemma homSigns_sum_target (hs : s ∘ e = s₁ ⊕ᵥ s₂) :
    homSigns s' s ∘ (sumProdDistrib n₁ n₂ n').symm.trans (e.prodCongr (Equiv.refl n')) =
      homSigns s' s₁ ⊕ᵥ homSigns s' s₂ := by
  ext (⟨i, j⟩ | ⟨i, j⟩) : 1
  · simpa [pairSign] using congrFun hs (Sum.inl i)
  · simpa [pairSign] using congrFun hs (Sum.inr i)

-- New.signs_comp_refl: Lib/Weil/MixedModel/IsotropicSplitting.lean, lines 107-107
lemma signs_comp_refl {m : Sort*} {t : m → ℤˣ} : t ∘ Equiv.refl m = t := rfl

-- New.Exchange.namedVector: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 297-302
/-- The vector of 𝒮(Hom(S,T)) obtained from the vacuum by applying the operator
`New.Space.schrodingerOp`, for the places A, of the function y ↦ Ψ(π y) on finite adelic matrices,
π acting entrywise. The argument of type `ReadsAt A π` only records that `π` reads the components
at `A`. -/
abbrev namedVector (Ψ : Matrix n' n F → ℂ) (_h_read : ReadsAt A π) : 𝒮 (S.hom T) :=
  (S.hom T).schrodingerOp A (fun y ↦ Ψ ((vecToMatrix y).map π)) (S.hom T).vacElem

-- New.stdColDatum: Lib/SiegelWeil/Tower/LineGaussSums.lean, lines 73-75
/-- For a matrix `s` with rows indexed by `b`, the function sending an integral `y` with `det (s y)`
a unit of `O` to `χ⁻¹ (det (s y))`, and every other `y` to zero. -/
def stdColDatum (y : Matrix n b F) : ℂ := if IsIntMatrix O y then invOnUnits χ (s * y).det else 0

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

-- New.Space.quotMeasure: Lib/Adelic/Reduction/FiniteVolume.lean, lines 371-376
/-- The measure on `G E s` that computes integrals over the quotient `V.Γ \ G E s` by the rational
points of the space `V`: Haar measure weighted by a cutoff for counting measure on `V.Γ`, chosen so
that integrating `∑ γ : V.Γ, F (γ • g)` against it gives `∫⁻ F` for `volume`. -/
noncomputable abbrev Space.quotMeasure {E : Type} [Field E] [CMType E]
    (V : Space E n s) : Measure (G E s) :=
  V.Γ.quotMeasure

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
