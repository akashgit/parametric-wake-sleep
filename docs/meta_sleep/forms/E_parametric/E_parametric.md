# Form E: parametric memory (weights)

*Source: ~180 queries to the memory model. A claim without a mark came back consistently from at least two differently worded questions. (?) means one source only, or answers that conflicted. All numbers are approximate.*

## 1. What we learned

**A. Wake alone (Opus, one file at a time) shortens RH-proof Lean modestly.**
- Opus ran per-file sessions with about 4 compile checks per file. On a ~199k-character subtree of 11–22 GRH/Bessel files it reached about **0.71–0.84×**, depending on run and arm. The best single files reached about 0.45–0.55×.
- These files appear to come from Sernau's *already-distilled* `grh-lean` / `New.Spanning` code, not the raw certificate (?).
- The edits were **local**:
  - inlining single-use helpers
  - deleting dead helpers
  - merging duplicate lemmas
  - golfing repeated `simp`/`nlinarith` calls
  - **renaming lemmas to short names**, which the character metric rewards
- First full rewrites usually failed to compile. Four checks were close to saturation (?).
- **Scale mismatch.** Sernau's distillation is about **57×** (17M → 300k lines); per-file wake gets at most about 2–3×. So most of the redundancy must sit **above the file level**: cross-file duplication, global dead code, missing abstractions. We never measured that split ("15% cross-file, 85% in-proof" (?)).

**B. Sleep never measurably helped compression at the scales we tested.**
- **Text notes** (`library.md`) vs no memory on the Frames files: about 0.67–0.72 vs 0.72–0.82 across runs. The log calls it a wash; the notes were often not consulted.
- **H12/H13 skills memory:** a 7–8B Lean prover (Goedel-Prover-V2-8B?), slept on Opus's compressions and used as a tool. Every result tied, within about 1% noise. The memory was built on Frames and tested on Bessel, which may be unrelated material (?), so a null was nearly guaranteed.
- **wake / wsp / wsp+:** wsp+ was best (about 0.73–0.79 vs 0.79–0.84 for wake). But it was one seed, not compute-matched, and a replication lost the gain (?).
- The record's own explanation: **the test material fit in Opus's context.** The largest experiment covered about 200k characters, roughly 1.4% of the readable edition. **The founding hypothesis was never tested in its regime.**

**C. Sleeping into a small prover transfers some skill, but Opus stays far ahead.**
The ranking came out the same three times:

| Model | Ratio | Files shortened |
|---|---|---|
| Opus | ≈0.66× | 11/22 |
| 7–8B prover after sleep | ≈0.78× | 6/22 |
| base 7–8B prover | ≈1.0× | 1/22 |

The small prover cannot check its own rewrites.

**D. Writing into weights (tiny networks up to Qwen3.5-0.8B).**
- **E0a:** Opus, probing a frozen network, solved all 19 classes in about 230 of 300 queries. Random search failed.
- **E0b/E0c:** Opus added a new arithmetic operation (subtraction or multiplication (?)) to a small addition transformer by **carving**:
  - measure activations
  - protect the subspace that addition uses
  - edit the MLPs and unembedding

  The new operation hit 100% and addition stayed at 100%, with almost no examples (?). **Static construction** from reading weights alone, without running the network, got **0%**. You must run the network.
- **Facts world** (80 people, 160 facts): Opus's closed-form edits and CD-LoRA (context distillation) both reach about 0.97–0.99 direct recall with no document. Two-hop answers varied from 30% to 98% between queries. I trust only the shape: **recall is easy, composition is hard.**
- **Composition:**
  - The first consolidated rule (`cons_v6`, a ⊛ b = 2a+b) did **not** compose with a new in-context definition built on it: about 1% vs 79% for the base model given both definitions (?).
  - A later stacked edit kept ⊛ at about 70% and got ◇ (built on ⊛) to 31–79% (?), at a cost of about 2–3 GSM8K points.
  - Stacking skills in weights is possible but fragile.
- **Division of labour** (consistent): use gradients to *store*; use Opus to *design* what to consolidate, the objective and the interface.

**E. Correctness.** The checker required statements and axioms to stay verbatim and the file to compile. No cheating was found. Downstream files were **not** re-checked, and the full certificate was never built.

## 2. What we missed

1. **Scale.** We never ran a stream longer than the context window, which is the only regime where the founding idea predicts sleep helps.
2. **Wrong unit of work.** We shortened files one at a time while the 57× lives across files. We never built the declaration dependency graph, never measured global dead code or duplicate-lemma clusters, and never compared against Sernau's compact edition on the same files ("no budget").
3. **Metric.** Character count rewards short names and golfing. Understandability was never measured: no readability score, reuse count or proof depth.
4. **Memory built on the wrong material.** Sleep should consolidate earlier parts of the *same* development and be tested on later parts, in dependency order.
5. **Statistics.** One seed per arm, run-to-run noise of about 1%, arms not compute-matched. Effects of 1–5% were never resolvable.
6. **We tested compressors, not generators.** The founding idea is about the *writer*. We never had a reasoner prove a branch from its statements with vs without sleep (the answers conflict on this (?)).
7. **The two threads never met.** Carving and stacked consolidation never fed the Lean work. We never tried a model holding the RH *lemma library* in its weights and using lemmas by name.
8. **Untested assumption** that the redundancy is "the same idea re-derived". Some of it may be automation residue that no memory can fix. We never sampled the raw certificate to check.

## 3. How I would attack the original problem now

**End state.** An RH proof the size of Sernau's compact edition (~100k lines) or smaller, organised as a **layered library** of named, documented, reused lemmas plus a short blueprint. It should be produced by a loop:
1. **wake:** Opus proves the next chunk of the dependency DAG using the current library;
2. **sleep:** generalise lemmas into the Lean library, and train a small model to recall and apply them;
3. repeat.

Success means the sleep arm's size advantage over no-sleep *grows with stream length*.

**Experiment 1: Where is the redundancy? (no learning)**
- Build the declaration-level dependency graph of the certificate, or at least all of `New.Spanning` (~12k files?).
- Measure:
  - (a) declarations unreachable from the RH theorem;
  - (b) near-duplicate lemma clusters, with statements normalised up to renaming;
  - (c) inlined re-derivations of facts proved elsewhere;
  - (d) automation residue.
- Map the clusters onto Sernau's compact edition.
- *Shows:* how much of the 57× consolidation can capture versus what needs new mathematics.
- *Decision:* if (b)+(c) are under 20%, the founding idea is weak and I pivot to Experiment 3 as plain re-proving.
- It also produces the dependency order Experiment 2 needs.

**Experiment 2: Sleep in its regime (sequential, beyond context)**
- Take a dependency-ordered slice of 2–5M characters, at least 10× the context.
- Arms:
  - **wake-only:** fresh context per chunk;
  - **text-sleep:** Opus moves generalised lemmas into a shared Lean library that later chunks import;
  - **weight-sleep:** text-sleep plus an 8B prover fine-tuned on the library and its uses, as the recall channel.
- Three seeds per arm, compute-matched.
- Metrics:
  - total tokens *including the library*, with names canonicalised;
  - lemmas reused at least 3 times;
  - whole-slice compile, downstream included;
  - a sampled readability rating.
- *Shows:* the **slope** of sleep's advantage against position in the stream. The founding idea predicts wake-only stays flat while the sleep arms keep improving. Flat slopes everywhere would falsify it at this scale.

**Experiment 3: A sleeping generator (the founding claim, tested directly)**
- Take one branch, for example GRH/Bessel. Give Opus only its statement skeleton (from Experiment 1 or from Sernau's theorem DAG), with no proofs.
- Opus proves the statements in dependency order, sleeping between chunks with the best arm from Experiment 2, against no sleep with matched compute.
- Compare length, compile success and reuse with the certificate's branch and Sernau's.
- *Shows:* whether a reasoner that sleeps *writes* a short, structured proof from scratch.
- If it beats Sernau on that branch, scale out branch by branch with the library carried forward. Weights are consolidated by gradients while Opus designs what goes in.
