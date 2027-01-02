-- New.IsPrimitiveMatrix: Lib/Adelic/Witt/WittTheorem.lean, lines 70-71
/-- The matrix X has entries in the subring O and a left inverse with entries in O. -/
def IsPrimitiveMatrix : Prop := IsIntMatrix O X ∧ ∃ L : Matrix k n R, IsIntMatrix O L ∧ L * X = 1

-- New.Exchange.invDifferentIdele: Lib/SiegelWeil/SingularForms/UnimodularCoefficients.lean, lines 183-185
/-- The idele ȷκκ̄, with κ = `New.WeilData.scaleIdele`; its finite part is ȷαᾱ. -/
def invDifferentIdele (E : Type) [Field E] [CMType E] [WeilData E] : (𝔸 E)ˣ :=
  Units.map (toAdele (E := E)) (Units.mk0 (j : E) j_ne_zero) * scaleIdele E * star (scaleIdele E)

-- New.toAdele: Lib/Adelic/Adeles/Basic.lean, lines 104-107
/-- The diagonal embedding of E in its adeles, given at the infinite places by the embeddings chosen
in `New.PlaceEmbedding`. -/
@[simps! apply_fst apply_snd]
def toAdele [PlaceEmbedding E] : E →+* 𝔸 E := RingHom.prod (RingHom.pi Φ) (algebraMap E (𝔸f E))

-- New.Exchange.componentsAt: Lib/SiegelWeil/SingularForms/CentreCoefficients.lean, lines 180-182
/-- The ring map sending an adele to its components at the ramified places S of 𝔠. -/
noncomputable def componentsAt : (InfinitePlace E → ℂ) × 𝔸f E →+* LocProd 𝔠.ramifiedPlaces :=
  (evalPlaces 𝔠.ramifiedPlaces).comp (RingHom.snd (InfinitePlace E → ℂ) (𝔸f E) : 𝔸 E →+* 𝔸f E)

-- New.Gf: Lib/Adelic/Unitary/Defs.lean, lines 183-187
/-- The finite adelic unitary group G_f: matrices g in GL_n(𝔸_f) with gᴴg = 1. -/
@[instance_reducible]
def Gf : Type _ := ↥(U (1 : Matrix n n (𝔸f E)))
  deriving Group, TopologicalSpace, MeasurableSpace, DistribMulAction _ (n → 𝔸f E), PolishSpace,
  CoeOut _ (GL n (𝔸f E)), CoeOut _ (Matrix n n (𝔸f E)), SecondCountableTopology

-- New.Gf.trivialOn: Lib/Adelic/Unitary/Defs.lean, lines 355-357
/-- The subgroup of G_f of elements with component 1 at every place in S (hence, being unitary,
also at the conjugate places). -/
def Gf.trivialOn : Subgroup (Gf E n) := ⨅ w ∈ S, (atPlace (n := n) w).ker

-- New.Space.Splitting.centreCoeff: Lib/Adelic/Witt/IwasawaDecomposition.lean, lines 418-422
/-- The Fourier coefficient at T of a function D at g: the mean of ψ(tr TM)·D(z(M)g) over adelic
matrices M modulo rational ones, z = `New.Space.Splitting.radicalCentre`. -/
def centreCoeff (T : Matrix p p E) (D : G E s → ℂ) (g : G E s) : ℂ :=
  quotMean (ratMatrices E p p) fun M : Matrix p p (𝔸 E) ↦
    stdAddChar E (T.map toAdele * M).trace * D (H.radicalCentre M * g)

-- New.stdColDatum: Lib/SiegelWeil/Tower/LineGaussSums.lean, lines 73-75
/-- For a matrix `s` with rows indexed by `b`, the function sending an integral `y` with `det (s y)`
a unit of `O` to `χ⁻¹ (det (s y))`, and every other `y` to zero. -/
def stdColDatum (y : Matrix n b F) : ℂ := if IsIntMatrix O y then invOnUnits χ (s * y).det else 0

-- New.Exchange.SplitTameChar.semilocalChar: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 348-351
/-- The character t ↦ ν(t/t̄) of ∏_{w∈S} E_w, t read as an idele supported on S, extended by 0
to non-invertible elements. -/
abbrev semilocalChar : MulChar ((i : 𝔠.ramifiedPlaces) → LocField (i : FinPlace E)) ℂ :=
  localChar 𝔠.ramifiedPlaces 𝔠.character.baseChange 0

-- New.Exchange.adaptedFrame: Lib/Weil/MixedModel/Slices.lean, lines 452-480
/-- For a base-adapted splitting `A`, the images under `π` of the finite parts of the adelic frame
`(k, ι, l)` and of its dual frame, as mutually inverse integral matrices over `F`. -/
def adaptedFrame (h : ReadsAt S π) (A : W'.Splitting W p) [k : IsBaseAdapted A] :
    IntegralFrame F n' n p where
  K := A.kAdelic.map (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ) (𝔸f E)))
  L := A.lAdelic.map (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ) (𝔸f E)))
  I := A.iAdelic.map (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ) (𝔸f E)))
  dualK := A.kCoord.map (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ) (𝔸f E)))
  dualL := A.lCoord.map (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ) (𝔸f E)))
  dualI := A.iCoord.map (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ) (𝔸f E)))
  isIntMatrix_and_mul_eq_one := by
                          -- The matrices are square by `A.card_eq`, so one of the two products
                          -- suffices. Three claims remain: the frame and its dual are integral, and
                          -- their product is one.
                          simp +arith [↓mul_eq_one_comm_of_card_eq _ n', A.card_eq, ← add_assoc,
                            fromCols_mul_fromRows]
                          obtain ⟨-, h_int⟩ := k.isOrthoIntegral
                          refine ⟨?_, ?_, ?_⟩
                          · -- the frame is integral
                            simp_all [IsIntMatrix, h.mem_iff, mul_mem]
                          · -- so is the dual frame, which is made of conjugate transposes of the
                            -- frame
                            simp_all [IsIntMatrix, h.mem_iff, mul_mem, kCoord, iCoord, lCoord,
                              star_mem_Ô, stdForm]
                          · -- apply `π` to the finite part of the decomposition of the identity
                            simpa [map_add, -RingHom.coe_comp] using! congrArg
                              (π.comp (RingHom.snd (NumberField.InfinitePlace E → ℂ)
                                (𝔸f E))).mapMatrix
                              A.sum_frame_mul_coord_eq_one

-- New.Exchange.SplitTameChar.readsAt: Lib/ClassField/HeckeCharacter/SplitTameCharacters.lean, lines 282-288
/-- The projection to the ramified places of `𝔠` reads the components there. -/
lemma SplitTameChar.readsAt : ReadsAt 𝔠.ramifiedPlaces (evalPlaces 𝔠.ramifiedPlaces) := by
  -- the section is extension by zero
  have h_dis : (𝔠.ramifiedPlaces : Set (FinPlace E)).IsConjDisjoint := by grind [star_notMem]
  refine ⟨h_dis, ?_, by fun_prop, adeleOfLocal 𝔠.ramifiedPlaces, continuous_adeleOfLocal _,
    evalPlaces_adeleOfLocal _, adeleOfLocal_evalPlaces _⟩
  simp [mem_O_locProd, idem_mul_mem_Ô]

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
