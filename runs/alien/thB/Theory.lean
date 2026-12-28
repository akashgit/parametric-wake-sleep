universe u

/-- Operations of the Bebe structure. -/
class BebeOps (α : Type u) where
  virva : α → α → α
  luka : α → α → α
  milri : α → α

infixl:65 " ⨳ " => BebeOps.virva
infixl:70 " ⋒ " => BebeOps.luka
prefix:max "♮" => BebeOps.milri

/-- The axioms of a Bebe. -/
class Bebe (α : Type u) extends BebeOps α where
  fuhul : ∀ x : α, ♮♮x = x
  kezo : ∀ x y : α, x ⨳ ♮y = ♮x ⋒ y
  feva : ∀ x y z : α, (♮x ⨳ y) ⋒ z = x ⋒ (z ⋒ y)
  manen : ∀ x y z : α, x ⋒ ♮(y ⨳ z) = x ⋒ (z ⨳ y)
  folda : ∀ x y z : α, ♮(x ⨳ (y ⋒ z)) = z ⋒ (x ⨳ y)
  javor : ∀ x y z : α, x ⨳ (y ⋒ ♮z) = (y ⨳ x) ⨳ z
  lisru : ∀ x y z : α, ♮(x ⨳ y) ⋒ z = (y ⨳ x) ⋒ z
  refu : ∀ x y z : α, (x ⋒ y) ⋒ ♮z = (y ⋒ x) ⨳ z
  gokmis : ∀ x y z : α, ♮((x ⋒ y) ⨳ z) = (z ⨳ x) ⋒ y
  hinda : ∀ x y z : α, x ⨳ ♮(y ⋒ z) = x ⨳ (z ⋒ y)

namespace Bebe

variable {α : Type u} [Bebe α]

end Bebe
