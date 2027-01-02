-- New.PrimeSevenModEight: Lib/General/NumberTheory/ImaginaryQuadraticField.lean, lines 91-94
/-- The natural number d is a prime congruent to 7 modulo 8. -/
class PrimeSevenModEight extends Fact d.Prime where
  /-- `d ≡ 7` modulo `8`. -/
  mod_eight : d % 8 = 7

-- New.PadicPlace: Lib/General/Algebra/AdicCompletion.lean, lines 75-78
/-- A p-adic place of ℂ: a choice of ring homomorphism ιₚ from ℂ to C_p. -/
class PadicPlace (p : outParam ℕ) [Fact p.Prime] where
  /-- A ring homomorphism from ℂ to ℂ_p. -/
  ιₚ : ℂ →+* ℂ_[p]

-- New.CMLattice: Lib/CM/Sigma/Basic.lean, lines 690-713
/-- A lattice `Λ` with a point `t` of order two modulo `Λ`, scaled so that `℘''(t) = 2`, and a
square root `a₁` of `12 ℘(t)`. If `d ≠ 0`, then moreover `Λ` is stable under the ring of integers of
`ℚ(√-d)`, and neither `ω t` nor `ω̄ t` lies in `Λ`, where `ω = (1 + √-d) / 2`. For `d = 0` these two
conditions are void. -/
structure CMLattice (d : ℕ) extends periodPair : PeriodPair where
  /-- The point `t`, of order two modulo the lattice. -/
  t : ℂ
  /-- A square root of `12 ℘(t)`. -/
  a₁ : ℂ
  /-- The scaling of the lattice: `g₂ = 12 ℘(t)² - 4`, which says `℘''(t) = 2` because
  `℘'' = 6 ℘² - g₂ / 2` off the lattice. -/
  g₂_eq : periodPair.g₂ = 12 * ℘[periodPair] t ^ 2 - 4
  /-- If `d ≠ 0`, the lattice is stable under the ring of integers of `ℚ(√-d)`. -/
  mul_mem_of_quadInt [NeZero d] {a : ℂ} :
      a ∈ quadInt d → ∀ ⦃x : ℂ⦄, x ∈ periodPair.lattice → a * x ∈ periodPair.lattice
  /-- `2 t` lies in the lattice. -/
  two_t_mem : t + t ∈ periodPair.lattice
  /-- `t` does not lie in the lattice. -/
  t_notMem : t ∉ periodPair.lattice
  /-- If `d ≠ 0`, neither `ω t` nor `ω̄ t` lies in the lattice, where `ω = (1 + √-d) / 2`. -/
  quadGen_mul_t_notMem [NeZero d] :
      quadGen d * t ∉ periodPair.lattice ∧ conj (quadGen d) * t ∉ periodPair.lattice
  /-- `a₁² = 12 ℘(t)`. -/
  a₁_sq : a₁ ^ 2 = 12 * ℘[periodPair] t

-- New.chiK: Lib/General/NumberTheory/ImaginaryQuadraticField.lean, lines 56-58
/-- For a prime d, the Legendre symbol (·/d) as an integer-valued Dirichlet character modulo d; for
d ≡ 3 mod 4 it is the character χ_K of K = ℚ(√−d). -/
def chiK : DirichletCharacter ℤ d := quadraticChar (ZMod d)

-- New.primeNorm: Lib/General/NumberTheory/ImaginaryQuadraticField.lean, lines 423-425
/-- The number q: p² if (p/d) = −1, and p otherwise. For primes p and d ≡ 7 mod 8 it is the norm of
a prime of ℚ(√−d) above p. -/
abbrev primeNorm : ℕ := if chiK d p = -1 then p ^ 2 else p

-- New.CMLattice.negLogTheta: Lib/CM/Integrality/LogTheta.lean, lines 150-152
/-- The power series `g = -log θ` with `g(0) = 0`: the negative logarithm of the Taylor series of
`θ`, read in `ℂ_p`. -/
noncomputable def negLogTheta : ℂ_[p]⟦X⟧ := -logOf (taylorVia ιₚ C.θ)
