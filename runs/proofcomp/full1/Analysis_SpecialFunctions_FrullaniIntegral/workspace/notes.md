# Frullani integral: proof compression notes

Score: 10298 → 2656 (`pcx check final.lean`: OK).

## Redundancy found and how it was removed

- **Repeated integrability proofs.** `task.lean` proved interval integrability of
  `x ↦ x⁻¹ • f (c * x)` several times (h1/h5/h6 and copies inside the two limit proofs).
  These are now one lemma `I`, which takes the locally-integrable function as an argument.
  `I` is reused for the change-of-variables pieces (`c = 1`) and, applied to a constant
  function, for the dominating bound in the dominated convergence step.
- **Repeated change of variables.** The substitution `∫ₐᵇ x⁻¹ f(cx) = ∫_{ca}^{cb} y⁻¹ f(y)`
  was redone inline each time. It is now one lemma `J`. Its right-hand side is written as
  `f (1 * x)` so that it matches the shape `I` expects.
- **Two near-identical limit arguments.** The `ε → 0⁺` and `r → ∞` limits were separate
  epsilon/delta proofs (the h2/h3/h4 estimates appeared twice). They are now one local
  lemma `B`. It works for any countably generated filter `F` with `TendstoIxxClass Icc F F`
  that is preserved by scaling `t ↦ t * c` and on which `t > 0` eventually. The proof is
  dominated convergence (`tendsto_integral_filter_of_dominated_convergence`), with a
  uniform bound from `Tendsto.uIcc` and `tendsto_smallSets_iff` replacing the hand-written
  estimates. `B` is then used once with `𝓝[>] 0` and once with `atTop`.
- **Interval bookkeeping.** The splitting identity for the four interval integrals is a
  single `integral_interval_sub_interval_comm`. Its three integrability side goals are
  closed uniformly with `<;> apply I hf one_pos <;> apply mul_pos <;> assumption`.
- **`integral_Ioi_eq`.** The manual `ε/2` argument is replaced by a closed-neighbourhood
  basis argument (`closed_nhds_basis`, `Eventually.curry`, `IsClosed.mem_of_tendsto`),
  combined with continuity of `t ↦ ∫ x in Ioi t, g x`. The two limits are then compared
  with `tendsto_nhds_unique`.
- **Syntax-level savings:**
  - merged `open` and `variable` lines, and dropped the trailing `end`;
  - inferred binder types where Lean can work them out (`{E}`, `{L R}`, `{F L}`);
  - single-letter names for local hypotheses and helpers;
  - `lemma` instead of `theorem`;
  - inlined the one-use scaling lemma for `𝓝[>] 0`, using `MapsTo.tendsto`;
  - applied `Tendsto` terms directly to set memberships, e.g.
    `Eventually.curry (tendsto_intervalIntegral … m)`;
  - left the dominating-bound function as `_` so Lean infers it.
