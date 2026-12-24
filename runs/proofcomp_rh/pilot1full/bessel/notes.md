# Compression notes

Original subtree size (non-whitespace, comments stripped): **198 878**.
Final passing size: **157 423** (check 25; −20.8 %).

Comments and docstrings do not count towards the score, so all savings come from
code. The redundancy found, and how it was removed:

## 1. Single-use helper lemmas (inlined / merged)

Much of the original development was split into many small lemmas with long
statements that were used exactly once. Their statement (binders + conclusion)
is pure overhead when the lemma is only applied once, so they were inlined as
`have`s, or their proof was pasted into the caller:

* Basic: `linearIndependent_orthoFrame` inlined into `gramSchmidtMatrix_besselS_mul`;
  `continuous_orthoFrame` / `continuous_gramSchmidtMatrix` became local `have`s in
  `measurable_gramSchmidtMatrix`; `besselLength_le_of_norm_orthoFrame` merged into
  the dual-frame bound (`baD`), sharing a single `obtain` of the Gram–Schmidt
  unipotent.
* GramSection: `frameColsᴴ J₁ frameCols` and `frameColsᴴ J₁ dualFrameCols` (two
  lemmas with identical proofs) merged into one conjunction `gsE`; the
  single-use `gsZ` inlined into `gsb`; a `have` that just restated `gsb hZ`
  removed.
* SobolevBound: the derivative lemma for convolutions (`soD`) and the
  Sobolev-trace lemma for the gram section (`soH`) were both inlined into their
  only caller `soG` (the long hypothesis lists – `HasDerivWords`, measurability,
  `FixesLeft`, `L²` bounds – are now just the caller's local facts; `clear_value`
  makes the convolved family opaque exactly as the old lemma variable was).
* OpenCellBound: the kernel-bound lemma (`ocK`) was merged into `ocX`, its only
  user: the `IsKernelBound` statement is stated once in a `suffices`, and the
  eight hypotheses become local `have`s.
* SchurBound: the convolution-family construction (`sbK`) was inlined into its
  only user `sbH`, which now builds the smoothed family directly.
* CutTailBound: `ctJ` and `ctH` were inlined into `ctX`; an `obtain ⟨c, hc⟩ :
  ∃ c : ℝ, … := ctE …` lost its (redundant) type ascription.
* LargeFunction: the two flag lemmas (`lfL`, `lfO`) became lambda arguments of
  `period_lower_bound_of_surjective` inside `lfZ`.  Each lambda starts with a
  `show <old statement>` because the expected type is stated differently
  (a `rw` that matched the lemma statement did not match the raw goal).
  The norm bound `lfN` was inlined into `lfX` and the graph-lift lemma `lfC`
  into `lfE`.
* SobolevBound: the change-of-variables lemma (`soR`) and the quotient-integral
  bound (`soQ`) were inlined into `soG`.  `soR`'s body is pasted at its use site,
  and `soQ` became a local `have hS`.  Their hypotheses on `P`/`Q` are just
  `soG`'s local facts now.
* Lemmas whose single use site already spells out the expected type were
  inlined there:
  * `gsB` (bounds on the gram-section matrix and its derivative): its use in
    `soG` is an `obtain ⟨…⟩ : <type> :=`, so its proof was pasted there
    (moving it from GramSection to SobolevBound).
  * `sbM` (norm of a conjugated matrix unit): its use was
    `rw [show ‖M‖ = 1 from sbM …]`, so the `show … from` became
    `show … by simp only [M]; …`.
  * `ocM` (the `L²` bound of the uncut function on a compact set): its use is
    a `grw` inside a `have` with an explicit statement.  It is now a direct call
    to `soL` with `(R := P ^ 20 * P ^ 20)`, and `ocM`'s frame-matrix bound
    became a lambda argument.
  * `gsM` (the `P ^ 12` bound for `sectionMatrix Z W`) was pasted into the
    only `have` of `gsF` that used it.  `gsF`'s own centre variable was renamed
    so that `gsM`'s body could stay verbatim.
  * `ctS` (the decay bound of the average) was pasted into `ctX` after a
    `gcongr`.  A `simp only [Φ, φ, M]` first unfolds `ctX`'s local `let`s into
    the form `ctS`'s statement had.
  * `ocN` (the norm bound of the shifted point) was pasted into `ocX` as the
    `by` argument of `hT.mul_mem`.  Its hypotheses `h1 … h5` are just `ocX`'s
    local facts, and several of its `have`s (`hϱ`, `hM`, `hMR`) were already
    in `ocX`.
  * `ocC` (the contraction bound for the uncut function) was pasted into the
    first bullet of `ocX`.  The goal there is already its statement, written
    out for the concrete shift.  Its Sobolev step is a direct call to `soG`.
  * `gsH` (the bound on the cell at a nearby point) moved from GramSection
    into `ocD`, its only user.  A `set T := P / 2` lets its body stay verbatim.
  * `ctD` (the cut function vanishes far out) became the
    `inCut_of_ne_zero` field of the `IsCutPair` structure in `ctX`.
  * `lff` (the average's `L²` mass equals its value at `x`) and `lfM` (a
    measure-preserving map) became local `have`s in `lfp`.  `lfp` now takes
    `‖v‖ = 1` as a hypothesis instead of re-deriving it.  The caller in
    FillingData already had that fact as `he`, so the old ~100-character
    derivation inside `lfp` was a duplicate.
  * `sbF` (an induction over words) became a local `have key (w) : … := by
    induction w` in `sbH`.  `sbN` (norm of a discrete-series vector) became a
    `show … by` inside the `rw` that used it.
  * `fdW` (the Weyl dimension bound) became a `show … by` inside the `grw`
    that used it.
  * `soW` (the weight bound, proved by induction) was inlined into `soG`'s
    `h11`.  Before the original induction runs, `simp only [ψ]` unfolds the
    local `let`, and `generalize P ^ 20 = R` puts back the generic radius.
    The generalize step matters: with the concrete `P ^ 20`, `simp` would
    rewrite `|P ^ 20|` before `abs_of_pos` could fire.
  * `gsR` (an `=ᶠ[nhds Z]` fact) was replaced by its one-line proof term at
    its only use in `soG`.
* MeanValue / FillingData / Basic: numerous similar inlinings done earlier
  (see the per-file helper prefixes below).

Attempts that did not work and were reverted:
* `ocR` (an `ENNReal.toReal` inequality proved by `simp [field]`) could not be
  inlined.  On the concrete terms of `ocX` the `simp` normal form no longer
  closed the goal, so the generic lemma stays.
* Lemmas used in `rw`/`grw` with long statements (`ocV`, `ocP`, `ocS`, `ctA`,
  `soC`, `baR`, `baB`, `baC`, `mvU`, `mvI`), or proved by an induction over a
  generic statement (`baG`), were kept.  Inlining them would mean restating
  the whole statement at the use site, so it would not save characters.
* Helpers whose statement fixes implicit arguments of the caller (`fdP`, `fdL`,
  `fdK`, used as `(hb := D.fdL v)` etc.) were left alone.

## 2. Trivial lemmas removed

Lemmas whose proof is `Iff.rfl` / `rfl` and that only unfolded a definition
(e.g. `mem_openCell`, `convolutionWeight_nil`, `mem_fixerBall`) were deleted;
the callers use the definitional unfolding directly (`.1`, `.2`, `exact h`,
`simp [def]`).

## 3. Long names

* Every free (non-fixed) helper lemma was renamed to a 3-letter name with a
  per-file prefix (`ba` Basic, `lf` LargeFunction, `ct` CutTailBound,
  `sb` SchurBound, `fd` FillingData, `ob` Orthonormality, `gs` GramSection,
  `mv` MeanValue, `so` SobolevBound, `oc` OpenCellBound, `op` OpenCellPairing),
  so names such as `besselLength_le_norm_inv_mul_mul_besselLength` (used
  several times) became `baI`.
* Long hypothesis names (`h_gap`, `h_cont`, `h_isometry`, `hb_rank`, `F_conv`,
  `h_irred`, …) in free lemmas and in proofs of fixed theorems were shortened
  to two-letter names, including the named arguments `(hA := …)` at call
  sites.  Names inside *definition / instance bodies* were left untouched: the
  checker compares those bodies verbatim (a first attempt that renamed locals
  inside two `instance` proofs and the `filling` structure was rejected).
* Free `theorem`s were turned into `lemma`s (2 characters each); this also
  applies to `sectionMatrix_isometry`, which is referenced from a definition
  body, so its name and statement stay but the keyword is free.

## 4. Repeated long type expressions → file-local notation

Some files spell out the same long term dozens of times, for example
`𝔰.besselGraph`, `𝔰.besselGraphMeasure` and
`Matrix 𝔰.BesselIndex 𝔰.BesselIndex ℂ` (the last one 10–14 times per file).
In LargeFunction and SobolevBound these became file-local notations
(−1 080 characters in check 25):

```lean
set_option hygiene false in
local notation "𝔾" => 𝔰.besselGraphMeasure
```

Details:
* `hygiene false` makes `𝔰` resolve to whatever `𝔰` is in scope where the
  notation is used.
* The right-hand side is wrapped in parentheses when it starts with a
  constant (`(Matrix …)`).  This stops Lean from auto-generating an
  unexpander, so no extra declarations appear.
* The notations are only used in free lemmas.  Def, structure and class
  bodies and fixed statements keep the original text.  Each notation
  command sits between two free declarations or after a `variable` line,
  never right before or after a fixed one.  This is because the checker
  locates declarations textually.
* A letter-like token followed by a dot is read as part of one identifier
  (`𝔾.real` would not parse), so such uses either keep the original text or
  need parentheses.

A second, larger batch was prepared but never verified, so it was reverted
byte-for-byte to the check-25 files: `𝔉`/`𝔣` for `𝔰.FrameMatrix` and
`Fin (𝔰.ϱ + 1)` in GramSection/MeanValue/SobolevBound, `𝔮` for
`besselQuotMeasure`, and `𝔩`/`𝔫` for `D.(nat_)le_of_hasLogBound` in
FillingData.  It would have saved roughly 2 k more characters.  `rcx` began
counting every entry in `.checks/`, including the marker files described
under Bookkeeping, and reported the budget as exhausted.

## 5. Other small redundancies

* `omit [StarRing R] in` prefixes that only removed an unused instance
  argument were dropped.
* Duplicate local facts (`have h : … := lemma args` used once) were replaced by
  the term itself at the use site.

## 6. Things that had to stay

* All fixed declarations: statements, attributes and the bodies of
  definitions/instances/structures are verbatim, and fixed theorems stay in
  their file.
* The docstring of `gramSection` (which follows `open scoped Classical in`)
  must be kept – removing it made the checker fail to locate the definition.
* Lemmas referenced from definition bodies (`exists_besselSystem`,
  `natCast_levelPrime_dvd_iff`, `sectionMatrix_isometry`,
  `fromBlocks_one_mul_eq_one`, …) keep their names and statements.

## Bookkeeping

`rcx` numbers its result directories by the number of entries in `.checks`.
After each check (up to check 22) a `marker-checkN.json` file was added there,
so that later checks would not overwrite earlier passing candidates
(`.checks/NNN/cand`); these served as restore points.  In total 25 checks
actually ran.  The last one (check 25, OK, 157 423) is in `.checks/022/cand`,
and `src/` is byte-identical to it (verified with `cmp`).  The current `rcx`
counts the marker files too, so it reports 43/30 and refuses further checks.
