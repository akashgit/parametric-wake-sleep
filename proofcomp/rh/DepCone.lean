import Main
open Lean

/-- Declarations the five main theorems depend on (types and values, transitively), with their modules;
plus every declaration of the development's own modules, so we can see what is never used. -/
#eval show CoreM Unit from do
  let env ← getEnv
  let roots := [`riemannHypothesis, `riemannZeta_eq_zero_re, `LFunction_ne_zero_of_half_lt_re,
                `LFunction_eq_zero_re, `LFunction_eq_zero_re_of_isPrimitive]
  let mut seen : NameSet := {}
  let mut stack := roots
  while !stack.isEmpty do
    let n := stack.head!
    stack := stack.tail!
    if seen.contains n then continue
    seen := seen.insert n
    if let some ci := env.find? n then
      for c in ci.getUsedConstantsAsSet do
        if !seen.contains c then stack := c :: stack
  let modOf (n : Name) : String :=
    match env.getModuleIdxFor? n with
    | some idx => (env.header.moduleNames[idx.toNat]!).toString
    | none => "?"
  let own (m : String) : Bool := !(m.startsWith "Mathlib" || m.startsWith "Init" || m.startsWith "Std" || m.startsWith "Lean" || m.startsWith "Batteries" || m.startsWith "Aesop" || m.startsWith "Qq" || m.startsWith "Plausible" || m.startsWith "ImportGraph" || m.startsWith "LeanSearchClient" || m.startsWith "ProofWidgets" || m == "?")
  let mut h ← IO.FS.Handle.mk "/home/akasriva/depcone_all.tsv" IO.FS.Mode.write
  let mut nown := 0
  let mut nused := 0
  for (n, ci) in env.constants.toList do
    let m := modOf n
    if own m && !n.isInternal then
      nown := nown + 1
      let u := seen.contains n
      if u then nused := nused + 1
      let kind := match ci with
        | .thmInfo _ => "thm" | .defnInfo _ => "def" | .inductInfo _ => "ind" | .ctorInfo _ => "ctor"
        | .recInfo _ => "rec" | .axiomInfo _ => "ax" | .opaqueInfo _ => "opaque" | .quotInfo _ => "quot"
      h.putStrLn s!"{n}\t{m}\t{kind}\t{if u then 1 else 0}"
  IO.println s!"cone {seen.size} constants; development declarations {nown}, used by the main theorems {nused}"
