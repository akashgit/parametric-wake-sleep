universe u

/-- Operations of the Dulsis structure. -/
class DulsisOps (α : Type u) where
  bada : α → α → α
  zobu : α → α → α
  vuvi : α → α

infixl:65 " ⨳ " => DulsisOps.bada
infixl:70 " ⊝ " => DulsisOps.zobu
prefix:max "⌁" => DulsisOps.vuvi

/-- The axioms of a Dulsis. -/
class Dulsis (α : Type u) extends DulsisOps α where
  zinde : ∀ x : α, ⌁⌁x = x
  forur : ∀ x y : α, ⌁(x ⊝ y) = x ⨳ y
  raska : ∀ x y z : α, x ⊝ ⌁(y ⊝ z) = y ⊝ (x ⨳ z)
  hospu : ∀ x y z : α, ⌁x ⨳ (y ⨳ z) = (y ⊝ x) ⨳ z
  senhu : ∀ x y z : α, (x ⨳ y) ⊝ ⌁z = z ⊝ (x ⊝ y)
  donuk : ∀ x y z : α, (⌁x ⨳ y) ⊝ z = x ⊝ (z ⊝ y)
  lupe : ∀ x y z : α, x ⨳ (y ⊝ ⌁z) = y ⊝ (x ⊝ z)
  punil : ∀ x y z : α, ⌁x ⊝ (y ⊝ z) = y ⨳ (z ⊝ x)
  gisak : ∀ x y z : α, (x ⊝ y) ⨳ ⌁z = z ⨳ (x ⨳ y)
  korge : ∀ x y z : α, (x ⊝ y) ⊝ ⌁z = x ⊝ (z ⨳ y)

namespace Dulsis

variable {α : Type u} [Dulsis α]

end Dulsis
