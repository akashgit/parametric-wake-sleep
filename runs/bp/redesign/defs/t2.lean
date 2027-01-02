-- New.Data.MFoldTwist: New/Reduction/Data/LevelAndTwists.lean, lines 370-374
/-- An m-fold twist: a twist ϑ whose tame part has `tamePart w ^ n ≠ 1` for all w in Q and
1 ≤ n ≤ m. -/
structure MFoldTwist extends D.Twist where
  /-- For `1 ≤ n ≤ m` the `n`-th power of the tame part is non-trivial at every place of `Q`. -/
  pow_ne_one : ∀ n ∈ D.LiftIndex, ∀ w ∈ Q, tamePart w ^ n ≠ 1

-- New.Data.EdgeDatum: New/Determinant/Chain/TriangleLifts.lean, lines 556-558
/-- Finite data for an edge from a node in column `n` to a node in column `n'`. -/
abbrev EdgeDatum (n' : ℕ) : Type :=
  Matrix (D.GridIndex z 0 n') (D.GridIndex z 0 n) (triangleModulus z ϑ).ResidueRing → ℂ

-- New.Data.EdgePoly: New/Determinant/Chain/TriangleLifts.lean, lines 552-554
/-- Polynomial data at infinity for an edge from a node in column `n` to a node in column `n'`. -/
abbrev EdgePoly (n' : ℕ) : Type :=
  MvPolynomial (NumberField.InfinitePlace D.E × D.GridIndex z 0 n' × D.GridIndex z 0 n) ℂ

-- New.G: Lib/Adelic/Unitary/Defs.lean, lines 236-238
/-- The adelic unitary group G = G_∞ × G_f for signs s at the infinite places and the identity
matrix at the finite places. -/
abbrev G : Type _ := GInf E s × Gf E n

-- New.Data.E: New/Reduction/Data/AdmissibleData.lean, lines 180-181
/-- The field `E = K(ζ)`, with `ζ` a primitive root of unity of order `q₁`. -/
@[reducible] def E : Type := P.E D.towerExp deriving NumberField, CharZero, IsCMField

-- New.Data.gridSigns: New/UpperBound/Objects/Parameters.lean, lines 85-90
/-- The signs at the node `(i, j)` with offset `o`; the grids are the case `o = 0`, the triangles
the case `i = 0`. The base index with number `n` has the sign `entrySign o j (n + 1 - k)`, and the
added blocks have the sign `+1`. -/
def gridSigns (j : ℕ) (x : D.GridIndex z i j) : ℤˣ :=
  (D.gridBlockEquiv x).elim
    (Sum.elim (fun n : Fin (D.r + z.toNat) ↦ entrySign o j (n.val + 1 - D.k)) 1) 1

-- New.modKernel: Lib/Weil/DualPair/Defs.lean, lines 270-277
/-- The theta kernel `(g, h) ↦ θ (ω_{a,b} (g, h) f)` on the product of the adelic unitary groups
of `S` and `T`, for the datum `f = modDatum S T 𝔪 Ψ v` given by a function `Ψ` on matrices modulo
`𝔪` and the Fock vector `v` of the polynomial `P`; `a` and `b` are the characters that twist
the action. -/
def modKernel (a b : AutChar E) (𝔪 : Modulus E) (Ψ : Matrix n' n 𝔪.ResidueRing → ℂ)
    (P : MvPolynomial (InfinitePlace E × n' × n) ℂ) : G E s → G E s' → ℂ :=
  fun g h ↦
    pairTheta S T a b (modDatum S T 𝔪 Ψ (Fock.polyVector (realSigns E (homSigns s s')) P)) (g, h)

-- New.Data.gridSpace: New/Determinant/AuxiliaryForms/PathData.lean, lines 148-158
/-- The hermitian spaces at the nodes `(z, i, j)` with offset `o`: the triangles are `i = 0` and the
grids `o = 0`. For `o = 0` they are `Y_j` along the first column of grid `Y` and `Y₀` plus a line
at the corner of grid `Ỹ`. At `i = j = 0` offset `o` multiplies the space by `(-1) ^ o`. All other
spaces are orthogonal sums of lines with the signs `gridSigns`. -/
def gridSpace : ∀ (o : ℕ) (z : Bool) (i j : ℕ), Space D.E (D.GridIndex z i j) (D.gridSigns z o i j)
  | 0, true, 0, 0 =>
    ((D.spaceY 0).sum (signedSpace D.E 1)).reindex (Equiv.refl (D.Y 0 ⊕ Unit))
      D.gridSigns_true_zero.symm
  | 0, false, 0, j => D.spaceY j
  | o + 1, z, 0, 0 => (gridSpace o z 0 0).neg
  | o, z, i, j => signedSpace D.E (D.gridSigns z o i j)

-- New.Data.leftPairChar: New/Determinant/Chain/TriangleLifts.lean, lines 546-550
/-- The character of the left pairs that add the block `i + 1`, on a space with index type `M`: the
inverse of the character `gridChar ϑ (!z) (0 + i)` of the first lift `triangleLift z ϑ i 0` of row
`i`, times `upsilonU1` (the splitting character on the norm-one ideles) to the rank of the space. -/
abbrev leftPairChar (M : Type) [Fintype M] : AutChar D.E :=
  (D.gridChar ϑ (!z) (0 + i) M)⁻¹ * upsilonU1 ^ card M

-- New.Data.GridIndex: New/UpperBound/Objects/Parameters.lean, lines 49-55
/-- The index set of the node `(i, j)`. For `z = false` (grid `Y`) it is `D.RowIndex` with `i`
and then `j` blocks of length `t`. For `z = true` (grid `Ỹ`) it is `D.RowIndex ⊕ Unit` with `i`
blocks of length `t + 1` and `j` blocks of length `t - 1`. -/
protected def GridIndex (j : ℕ) : Type :=
  BlockIndex (BlockIndex (BlockIndex D.RowIndex Unit z.toNat) (Fin (D.t + z.toNat)) i)
    (Fin (D.t - z.toNat)) j
  deriving Fintype, DecidableEq

-- New.Data.triangleModulus: New/Determinant/AuxiliaryForms/PathData.lean, lines 91-95
/-- The modulus at the nodes `(0, b)` of grid `z` (the triangle of that grid), used for the
transposed lifts `New.Data.pointTransposedLift` between them: `𝔪₀ = ϖ Q`, with `Q` the product of
the places of `ϑ`, if `z` is false, and `𝔟 = ϖ ^ D.natB` if `z` is true. Here `ϖ = D.piM`. -/
abbrev triangleModulus (z : Bool) (ϑ : D.MFoldTwist) : Modulus D.E :=
  D.twistModulus (triangleTwist ϑ z) (D.triangleExponent z)

-- New.Modulus.ResidueRing: Lib/Weil/DualPair/Defs.lean, lines 219-220
/-- The residue ring O_E/𝔪 of the modulus 𝔪. -/
abbrev ResidueRing : Type _ := 𝓞 E ⧸ 𝔪.ideal

-- New.Data.fourierDatum: New/Determinant/Chain/TriangleLifts.lean, lines 624-627
/-- The Fourier transform of the complex conjugate of a finite datum, a datum for the edge read
backwards. -/
abbrev fourierDatum {n' : ℕ} (Ψ : D.EdgeDatum z ϑ n n') : D.EdgeDatum z ϑ n' n :=
  matrixFourier (triangleModulus z ϑ).primAddChar (star Ψ)

-- New.flipPoly: Lib/Weil/DualPair/Flip.lean, lines 288-292
/-- The ℂ-algebra map on polynomials sending the variable X_(τ,i,j) to −s_i t_j X_(τ,j,i):
transposition with signs. -/
def flipPoly (t : a → ℤˣ) (s : n → ℤˣ) :
    MvPolynomial (InfinitePlace E × n × a) ℂ →ₐ[ℂ] MvPolynomial (InfinitePlace E × a × n) ℂ :=
  bind₁ fun p : InfinitePlace E × n × a ↦ (homSigns (-t) s p.2 : ℂ) • X (R := ℂ) (p.1, p.2.swap)

-- New.Parameters: New/Reduction/Data/FieldsAndPlaces.lean, lines 58-74
/-- The fixed parameters: a multiple `q₀` of `18480 = 16 · 3 · 5 · 7 · 11` and a prime `d` with
`d ≡ q₀/2 - 1 mod q₀`. The congruence is stated as: `q₀` divides `2 (d + 1)` but not `d + 1`.
The first part forces `q₀ ≠ 0`; as `q₀` is even, it says that `q₀/2` divides `d + 1`, and the
second part says that the quotient is odd. The exponent `ε` of the scales is not a field: it enters
only the existence of admissible data (`New.eventually_exists_data`). -/
@[local grind]
structure New.Parameters where
  /-- The modulus `q₀`. -/
  q₀ : ℕ
  /-- The prime `d` with `K = ℚ(√-d)`. -/
  d : ℕ
  /-- `q₀` is a multiple of `18480 = 16 · 3 · 5 · 7 · 11`. -/
  dvd_q₀ : 18480 ∣ q₀
  /-- `d` is prime. -/
  d_prime : d.Prime
  /-- `d ≡ q₀/2 - 1 mod q₀`, stated as: `q₀` divides `2 (d + 1)` but not `d + 1`. -/
  q₀_dvd_and_not_dvd : q₀ ∣ 2 * (d + 1) ∧ ¬q₀ ∣ d + 1

-- New.Parameters.instFieldE: New/Reduction/Data/FieldsAndPlaces.lean, lines 196-196
  deriving Field, Algebra P.K, NumberField

-- New.Data.instNumberFieldE: New/Reduction/Data/AdmissibleData.lean, lines 181-181
@[reducible] def E : Type := P.E D.towerExp deriving NumberField, CharZero, IsCMField

-- New.Data.instFintypeGridIndex: New/UpperBound/Objects/Parameters.lean, lines 55-55
  deriving Fintype, DecidableEq

-- New.Data.instDecidableEqGridIndex: New/UpperBound/Objects/Parameters.lean, lines 55-55
  deriving Fintype, DecidableEq

-- New.Data.instIsCMFieldE: New/Reduction/Data/AdmissibleData.lean, lines 181-181
@[reducible] def E : Type := P.E D.towerExp deriving NumberField, CharZero, IsCMField

-- New.Parameters.instCMTypeE: New/Reduction/Data/FieldsAndPlaces.lean, lines 298-302
/-- The CM type of E: the embedding at the place v is a fixed embedding of E over K composed with
the automorphism `New.Parameters.galOfPlace` s v. -/
instance : CMType (P.E s) where
  Φ v := (lift.comp (P.galOfPlace s v).toAlgHom).toRingHom
  mk_Φ := (P.galOfPlace s).left_inv

-- New.instGroupGf: Lib/Adelic/Unitary/Defs.lean, lines 186-186
  deriving Group, TopologicalSpace, MeasurableSpace, DistribMulAction _ (n → 𝔸f E), PolishSpace,
