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

-- New.𝔸: Lib/Adelic/Adeles/Basic.lean, lines 98-100
/-- The product of one copy of ℂ for each infinite place of E with the finite adeles of E. It is the
adele ring of E when E is totally complex. -/
abbrev 𝔸 : Type _ := (InfinitePlace E → ℂ) × 𝔸f E

-- New.G: Lib/Adelic/Unitary/Defs.lean, lines 236-238
/-- The adelic unitary group G = G_∞ × G_f for signs s at the infinite places and the identity
matrix at the finite places. -/
abbrev G : Type _ := GInf E s × Gf E n

-- New.Fock.realBoxProd: Lib/Weil/Fock/Basic.lean, lines 807-811
/-- For signs ε : ι → ℤˣ and coordinates split by a bijection e : ι₁ ⊕ ι₂ ≃ ι under which ε becomes
the signs ε₁ : ι₁ → ℤˣ on ι₁ and ε₂ : ι₂ → ℤˣ on ι₂ (`he`), the bounded bilinear map sending two
Fock vectors c₁, c₂ to their external product x ↦ c₁(x ∘ e ∘ inl) c₂(x ∘ e ∘ inr) in the Fock
space of ε. -/
def realBoxProd : fockSpace ε₁ →L[ℂ] fockSpace ε₂ →L[ℂ] fockSpace ε := (realCoordSum he).tmul

-- New.realSigns_comp_split: Lib/Weil/Construction/ProductsAndTransport.lean, lines 113-119
/-- The splitting of the coordinates induces a sign-compatible splitting of the real coordinates,
which are indexed by pairs (infinite place, coordinate). -/
lemma realSigns_comp_split :
    realSigns E s ∘
        (Equiv.prodSumDistrib (InfinitePlace E) n₁ n₂).symm.trans
          (Equiv.prodCongr (Equiv.refl (InfinitePlace E)) e) =
      realSigns E s₁ ⊕ᵥ realSigns E s₂ := by simp_all [funext_iff]

-- New.Space.θ: Lib/Weil/Construction/AdelicRepresentation.lean, lines 928-931
/-- The theta functional of `V`. It equals `New.Space.rawTheta` (`New.Space.theta_eq_rawTheta`),
since `ϱ 0` is the identity. The factor `ϱ 0` makes `V.θ f = f 0` hold by definition, where
`f x = V.rawTheta (ϱ x f)` is the theta function of `f`. -/
def θ : 𝒮 V →L[ℂ] ℂ := V.rawTheta ∘L V.ϱ 0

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

-- New.Space.ϱ: Lib/Weil/Construction/AdelicRepresentation.lean, lines 252-253
/-- The Heisenberg operator of an adelic vector `y` on `𝒮 V`. -/
abbrev ϱ : 𝒮 V →L[ℂ] 𝒮 V := V.heisenbergRep.ρ y

-- New.matrixToVec: Lib/Weil/DualPair/Defs.lean, lines 78-79
/-- A matrix x read as the function (i, j) ↦ x_{ij} on pairs (row, column). -/
def matrixToVec (x : Matrix m' m R) (p : m' × m) : R := x p.1 p.2

-- New.pairWeil: Lib/Weil/DualPair/Defs.lean, lines 178-183
/-- The representation (g, h) ↦ a(det h) b(det g)⁻¹ ω(x ↦ hxg⁻¹) of the product of the two adelic
unitary groups on the data space of Hom(S, T). -/
def pairWeil : G E s × G E s' →* 𝒮 (S.hom T) →L[ℂ] 𝒮 (S.hom T) where
  toFun p := pairChar a b p • (S.hom T).ω (G.onHom p)
  map_one' := by simp
  map_mul' := by simp [← smul_mul_smul]

-- New.Space.integrated: Lib/Weil/Construction/AdelicRepresentation.lean, lines 960-963
/-- The bounded bilinear map (v, f) ↦ v ⊗ f = ∫ v(y) ϱ(y)f dy, for v in the Fock space, f in
𝒮(V), y over real vectors in Fock coordinates. -/
def integrated : Model (realHeisenberg (realSigns E s)) →L[ℂ] 𝒮 V →L[ℂ] 𝒮 V :=
  (V.heisenbergRep.left (adelicSum E s)).integrated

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

-- New.instDecidableEqInfinitePlace_lib: Lib/Adelic/Adeles/Basic.lean, lines 96-96
instance : DecidableEq (InfinitePlace E) := Classical.decEq _
