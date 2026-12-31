---
tags:
  - idea
  - frontier-math
  - research
  - wake-sleep
  - weight-space
created: 2026-12-18
status: draft
code: ~/frontier-math/wake-sleep
---


> [!info] Repo
> Code, transcripts and results: [akashgit/parametric-wake-sleep](https://github.com/akashgit/parametric-wake-sleep) (public). Local clone: `~/frontier-math/wake-sleep`.

# Parametric Wake–Sleep — Models That Reason in Weight Space

Part of Frontier Math Journey — Hub. Sibling of Learning on the Fly — Continual Learning for Frontier Proof Search.

## Thesis (Akash)

> [!abstract] Claim
> Models can collaborate through more than text: by **writing weights**, **injecting activations**, or developing a **dense mathematical DSL**. If a large model can turn its text-space reasoning into weight edits, and build a *calculus* for reasoning in that space, we get a **wake–sleep** loop for LLMs.

- **Wake:** reason in context (text), using the current parametric library.
- **Sleep:** consolidate successful reasoning into parameters (weight edits, or DSL primitives that compile to weights).
- **Calculus:** operations on edits (compose, negate, specialize) that correspond to operations on reasoning.

**Why the RH proof was 17M lines:** one reason is that the model had no sleep phase. Every lemma was re-derived and carried *in context*. Nothing was consolidated into parametric intuition, and nothing let it reason in parameter space.

## Two channels, one loop (agreed 2026-12-18)

> [!tip] Activations = wake, weights = sleep
> - **Activations = working memory.** Fast, temporary, specific to one input. A and B reason together *during wake* in a channel denser than text.
> - **Weights = long-term memory.** Slow, permanent, apply to every input. Reasoning *settles during sleep*.

**The formal bridge:** injecting a vector `h` at layer `l` is a temporary edit. Folding the same direction into a bias or a rank-1 weight update makes it permanent. ==A steering vector used while awake, then folded into weights during sleep, is wake–sleep in its simplest mathematical form.==

**Analogy:** weights are source code, activations are the debugger. Static reading alone isn't enough (see the WSP sycophancy failure below).

## How this differs from Track C

Track C arm C consolidates with **SGD** (LoRA or test-time RL on verified traces), so the optimizer does the writing. Here, **the model itself writes the update**, as an act of reasoning. Consolidation becomes something the model *authors*, not something done *to* it. That's what makes a "calculus" possible: the model can predict what an edit will do before applying it.

## The goal: prove communication, not synergy

The goal is to show that a non-text channel carries meaning. Showing the pair is more capable is not required. A communication claim is accepted only if it is:

1. **Causal:** removing or shuffling the message or edit destroys the behavior.
2. **Generalizing:** it works on inputs never present in the message (a consolidated lemma applies to new instances).
3. **Semantically faithful:** the sender's *stated meaning* matches the *measured* effect. If Opus says "unit 7 computes carry," ablating unit 7 must break exactly the carry cases.
4. **Compositional:** two messages or edits combine into something neither does alone.

## Prior work

### Weight channel
- **Sparks of Weight-Space Programming** (Takehi, Teoh, Zhang, Khattab, MIT CSAIL, Nov 2026). [Blog](https://rikiyat.github.io/blog/weight-space-programming/), [alphaXiv](https://www.alphaxiv.org/abs/2611.weight-space-programming). ==Closest existing work.==
  - The harness: raw weights as text, a CPU Python kernel, a *budget of forward passes* (0–50), and **no gradients, training loops, or tree search**.
  - **Reading:** GPT-6 Astra identifies which game trained a network (4/4), the shapes in a DDPM, and the training language and induction heads of a transformer with input/output layers removed, all from weights alone.
  - **Writing:** one-shot MinAtar agents (17k weights) that beat PPO trained for 100M steps. A Go network (1.48M weights) whose strength scales with the forward-pass budget. A car-on-ramp controller fixed by editing 3.5% of weights.
  - **Editing a real LM:** Qwen3.5-0.8B MATH-500 went from 7.9% to 48.1% by finding a "thinking-loop" direction in the MLPs of layers 15 and 19 and subtracting it (131k weights, 0.016%).
  - **Failure:** Gemma 3 270M didn't improve (less than 1 point). In pretrained LMs the edits **remove obstacles but don't add capabilities**.
  - > [!important] The gap we target
    > Consolidation means *adding* a capability to a network that has other skills. WSP adds capabilities only to blank networks (from scratch) and only removes them from pretrained ones. **Writing a new, reusable skill into a network that already has some, then building on it**, is open.
  - They're building a WSP benchmark and harness, so we should watch it and possibly reuse it.
  - **Our reading of WSP:**
    - **The Qwen result is an activation → weight consolidation.** Astra found a direction in *activation space* (the loop direction) and subtracted it from the *weights*. This is wake–sleep in miniature.
    - **The weights-only channel has limits.** Sycophancy detection failed from weights alone and worked only with attention patterns. The Go network got stronger with a larger forward-pass budget. In both cases, activation feedback is what made it work.
    - **Why it can't add capabilities (hypothesis):** in a blank network, A *chooses the representational basis*. In a pretrained network, A must *speak B's native language*. You can't write a new skill until you know B's vocabulary, and learning that vocabulary is the job of the activation channel (E0a). → E0c.
    - **Caveats:** it's a blog post, not peer-reviewed, and uses one model (GPT-6 Astra). The Qwen gain is largely *un-breaking*: looping fell from 93% to 33%, and IFEval also jumped, which fits removing a failure mode rather than teaching. Opus 5.5 is untested.
- **Tracr / RASP** (Lindner et al., 2023): compile programs into transformer weights. This is the DSL → weights bridge.
- **Task arithmetic** (Ilharco et al., 2023): adding and subtracting fine-tuning deltas adds and removes skills. A primitive weight-space calculus.
- **Model editing:** ROME and MEMIT. **Self-edits:** SEAL. **Context → parameters:** Cartridges, context distillation (Snell et al., 2022).

### Activation channel
- **Communicating Activations Between Language Model Agents** ([arXiv 2501.14082](https://arxiv.org/abs/2501.14082), 2025): pause one LM partway, merge its activation into another LM's next layer.
- **Latent Communication Between LM Agents: Channels, Alignment, and the Limits of Text** ([arXiv 2607.14103](https://arxiv.org/html/2607.14103v1)): compares dense latent, SAE-sparse, and text channels (Llama 3.1 8B → Mistral 7B).
- **Measuring Activation Control in LLMs** ([arXiv 2608.21664](https://arxiv.org/abs/2608.21664)): models can steer their *own* residual stream through instructions.
- **Cross-Model In-Context Neurofeedback** ([arXiv 2610.20179](https://arxiv.org/abs/2610.20179)): one model maximizes a score computed from another's activations, with limited success.

### Wake–sleep and library learning
- **DreamCoder** (Ellis et al., 2021): wake = solve tasks; sleep = compress solutions into a DSL library + "dream" to train a recognition network. Traces shrink as the library grows. ==This is our loop with symbolic programs. Ours swaps in an LLM as the waking mind and weights as the library.==
- Wake–sleep algorithm (Hinton et al., 1995).

## Experiments

Setup: **A = Opus 5.5** in Claude Code (frozen, adapts in context and through a notes file). **B = a small "cortex" network** (MLP → small transformer). A talks to B only through a harness of tools. Code: `~/frontier-math/wake-sleep`.

### E0a — Activation channel (A speaks in activations)
B is a **frozen, randomly initialized** MLP. A has a query budget. Each query sends a vector, injected at the input or a hidden layer, and gets back B's output. Task: make B output `a+b` on held-out pairs.
- **E0a-1, free encoder:** A writes `encode(a, b) → vector`. This tests whether A can learn an alien interface at all.
- **E0a-2, separable code (a language):** A writes per-symbol embeddings `embed(a)` and `embed(b)`, and B receives `embed(a) + embed(b)`. **The composition has to happen inside B**, so A must find a *vocabulary* whose sums B decodes as addition. This is the first step toward a dense language.
- **Metrics:** held-out accuracy vs. query budget; scaling with B's width, depth, and nonlinearity; hidden-layer vs. input injection.

### E0b — Weight channel (A writes weights)
B is a **blank** MLP. A writes all its weights by reasoning (WSP rules: no gradients, limited forward passes). Task: single-digit addition with carry (one-hot in → tens and units digits out).
- A must also submit a **semantic map** (which units compute what). The harness ablates each claimed unit and checks that the predicted cases break (criterion 3).
- **Metrics:** accuracy, forward passes used, and faithfulness of the semantic map.

### E0c — Add a skill to a pretrained network (the WSP gap) ⭐ core
B is **pretrained** with SGD on addition. A must **add** a new skill (subtraction, or ×2) by writing a weight edit expressed in B's *native* representation. The old skill must not degrade.
- **Arm W:** weights only (static reading + writing).
- **Arm W+A:** weights + activation probing (A can run inputs, read hidden states, and inject vectors).
- **Prediction:** W fails, like the WSP Gemma result. W+A succeeds on small networks. If W+A ≫ W, that's evidence that **the activation channel is how A learns B's language**, and that adding skills needs it.
- **Bonus:** let A first find the skill as a *steering vector* (wake), then fold it into weights (sleep). This is the activation → weight consolidation in its cleanest form.

### E1 — Sleep channels
Same tasks, three ways for A to consolidate into B:
- (a) A writes training data and B trains on it (indirect).
- (b) A writes weights or deltas directly (WSP style).
- (c) A writes RASP-like DSL, which Tracr compiles into weights.

### E2 — Wake–sleep curriculum
add → multiply (uses add) → modular exponentiation → gcd and primality → small number-theory lemmas. After each sleep, the new B-module becomes a tool A can call while awake.
- **Headline metric: the consolidation ratio.** Tokens A needs for problem *n+1* after sleep, compared with no sleep. Ablate the module and the trace should grow back.
- This directly tests the "add a capability to a network that already has some" gap left by WSP.

### E3 — Weight-space calculus
- Compose the add module and the shift module into multiply **through weight operations alone**.
- Can A *predict* what `edit_A + edit_B` will do without running it? That's reasoning in parameter space instead of storing there.

### E4 — Read-back
A reads B's weights to recover what was consolidated (the reverse channel). Interpretability becomes a reading skill, which closes the loop for future wake phases.

## Predictions (written 2026-12-18, before running)

- E0a-1 is easy (A inverts B with a few dozen queries). E0a-2 is much harder, and difficulty grows quickly with B's nonlinearity.
- Channel ranking in E1: **(c) DSL > (a) data > (b) direct weights**. Direct writing breaks past a few hundred parameters unless A invents its own intermediate DSL.
- E0c: activation access is the difference between failing and succeeding at *adding* skills (W+A ≫ W).
- ==The real research question: can (b) scale if A builds its own DSL? If so, that DSL *is* the calculus.==

## Experimental plan and compute

> [!summary] Bottom line
> **No GPUs are needed for the core experiments.** Everything through E3 uses networks with roughly 10³ to 10⁷ parameters and runs on the M4 Max (128 GB, PyTorch MPS). ==The main cost is Opus tokens, not compute.== A GPU is optional, and only for reproducing WSP at Qwen scale.

| Phase | Experiments | B size | Compute | Notes |
|---|---|---|---|---|
| 0 | Harness + E0a + E0b | 10²–10⁴ params (numpy MLP) | CPU, seconds | Mostly building the harness |
| 1 | Reproduce one WSP result with Opus (car-on-ramp or MinAtar) | ~17k–170k | CPU | Calibrates Opus against GPT-6 Astra |
| 2 | E0c (pretrained B + skill addition) | 10³–10⁵ (MLP or 1–2 layer transformer) | CPU/MPS, minutes to pretrain | Core experiment |
| 3 | E1–E3 (sleep channels, curriculum, calculus) | 10⁵–10⁷ (small transformers); Tracr is JAX on CPU | MPS, minutes to hours | |
| 4 (optional) | WSP-style edit of Qwen3.5-0.8B | 8×10⁸ | Fits on the Mac (MPS); rent one GPU only for fast MATH-500 evals | Scale check |

### Harness design
- **B lives in a Python process.** A interacts only through a CLI (`ws probe | read | inject | write | eval`). Each call is logged to JSONL with a running **query / forward-pass budget**.
- **Raw weights stay out of A's context by default.** 17k weights is about 70k tokens. A inspects them through a Python kernel and prints slices only when it chooses to (this mirrors WSP).
- **"No gradients" rule:** A could cheat by writing its own SGD loop. Enforce it with restricted Claude Code permissions (only the `ws` CLI and a numpy kernel), plus an **auditor pass over the logs** that flags optimization loops (Crucible-style; see Crucible — Adversarial Verification Plugin for Claude Code).
- **Runner:** headless Claude Code (`claude -p`) or the Agent SDK. **N ≥ 5 seeds per cell**, because single LLM runs are noisy. Log tokens, wall-clock time, and queries per run.

### Baselines (without these, the results don't mean much)
1. **Blind optimizer at equal query budget:** CMA-ES or random search with the same number of forward passes. This shows that *reasoning* beats black-box search at equal access, which is the strongest evidence that a protocol exists.
2. **SGD-trained B:** the upper bound on what B can do.
3. **Model ladder:** Haiku → Sonnet → Opus on the same tasks. This tests whether WSP ability has a capability threshold, in the same spirit as Track A's threshold hypothesis.
4. **Shuffle ablation:** randomly permute A's message or edit. Performance must collapse (the causal criterion).

### Order of work
1. Week 1: harness + E0a/E0b on numpy MLPs, plus the CMA-ES baseline. *Predict → Build → Observe → Reflect* (see Module 0 — Primes and RH by Doing).
2. Week 2: Phase 1, the WSP reproduction with Opus. If Opus can't do it at all, rethink before going further.
3. Weeks 3–4: E0c, the core experiment.
4. Then E1–E3.

## Open questions

- ~~Is the activation channel ever better than the weight channel?~~ → Resolved: they're complementary phases (wake/sleep). E0c tests whether activations are *necessary* for adding skills.
- Peer-to-peer variant: two *large* models exchanging activations (as in the latent-communication papers). Does a learned protocol beat text on a reasoning task?
- Can Opus 5.5 reproduce the WSP results (which used GPT-6 Astra)? That's a cheap baseline worth running first.
- How do we get from a small cortex to consolidation *in A itself*? Possibly through LoRA adapters that A writes.
- Connection to Stateful Inference-Time Scaling — Memory for Sampling Methods: is a written module just a very compressed memory?

## Log

### 2026-12-18
- Idea formed after the RH study. Akash pushed back: proving *communication* (weights, activations, DSL) is the goal, not proving synergy. Reframed as wake–sleep with model-authored consolidation.
- Found Khattab lab's Weight-Space Programming (Nov 2026), which covers the weight-writing side. Kept the activation-channel experiment (E0a) alongside it.
- Agreed on "activations = wake, weights = sleep". Spotted that WSP's Qwen result is itself an activation → weight consolidation. Added E0c (adding a skill to a pretrained B, with and without activation access) as the core experiment.
- Compute plan: no GPU needed through E3 (M4 Max, 128 GB). The cost driver is Opus tokens. Next step: build the harness for Phase 0.

### 2026-12-21: Steps 1–2 built (`~/frontier-math/wake-sleep`)
- **Testbed:** B lives only in a server's memory (weights dumped after submission). A gets `./ws info | probe | submit`, with a query budget, full logging, an automatic shuffle ablation at submit, and an auditor for rule-breaking.
- **Design lessons from the smoke tests:**
  - > [!warning] Without a confidence margin, free mode is trivial
    > Random search finds a vector for every answer quickly, so "find a word per answer" measures nothing. Fix: the answer only counts if B is **confident** (top logit beats the runner-up by ≥ 1.0). Random search then does poorly at the same budget.
  - > [!warning] Check solvability before blaming the agent
    > With a 16→32→19 B, separable mode tops out at **70% even with full white-box access**. B simply can't decode sums of embeddings into every answer. 32→64→19 reaches 100% across seeds. ==Every config now has a white-box oracle ceiling (`tools/oracle.py`). Otherwise an agent failure is uninterpretable.==
  - Input dimension mattered more than hidden width for the separable task.
- Next: Akash fills in `predictions.md`, then runs Opus on E0a-1 and E0a-2 against the blind baselines.

### 2026-12-21: First results, E0a-1 (free mode, margin 1.0, budget 300)

| Agent | B seed | Accuracy | Queries | Random search, same B, 300 queries | Scrambled |
|---|---|---|---|---|---|
| Haiku | 9 | 35% | 300 | 36 / 37 / 46% | 2% |
| **Opus 5.5** | 1001 | **100%** | **226** | 31 / 33 / 49% | 9% |

- **Opus solved it** with 74 queries to spare, about 2.6× the random baseline. Haiku was no better than random and used blind search scripts. ==Clear capability gap between models.==
- **Opus's method was system identification.** It measured B's input→logit Jacobian (probing basis vectors), treated B as locally affine, solved a **linear program** per class for the corner of [−3,3]^16 that maximizes the margin, then refined the hard classes with local finite-difference Jacobians and line searches. It re-checked every vector before submitting and predicted 100%.
- **Its description of B was accurate** (checked against the dumped weights): f(0) argmax 8 with margin 0.024 ✔; per-dimension sensitivities match to 2 decimals (dim 14 strongest, dim 12 weakest) ✔; it inferred a **saturating hidden nonlinearity** from 3×-step / 1×-step response ratios of 2.34 (true: 2.34, range 2.14–2.59) ✔. It also correctly concluded B has no ordinal "number line" (answers are unordered regions). Haiku had wrongly called B linear.
- **Caveat:** this is still *inversion*, not language. Each answer gets its own vector, and nothing composes. The real test is E0a-2 (separable).

### 2026-12-21: E0a-2 (separable, budget 1000), the language test

| | Accuracy (100 ordered pairs) | Queries |
|---|---|---|
| White-box ceiling (same ±1.5 constraint) | 100% | — |
| Evolution strategy, same B | 6 / 9 / 8% (16% at 20,000 queries) | 1000 |
| **Opus 5.5** (seed 2001) | **60%** | 890 |
| Opus, words scrambled | 9% | — |

- > [!success] Opus invented a 10-word vocabulary that a random network composes into addition 60% of the time
  > That's about 7× the blind baseline at equal budget, and still 4× it when the baseline gets 20× more queries. The scrambled control shows the meaning is in the specific word ↔ digit assignment.
- **Method:** basis probes for a Jacobian; found B is near-affine at small scale and saturates like tanh at large scale; class is set by *direction* far from the origin. It tried an "arithmetic line" (E_a = q + a·v) and rejected it because B has no number line. It tried and dropped global surrogates (tanh-MLP fit on 200 random probes) because they generalized poorly. The winner: a **mixed-integer program** maximizing the *number* of pairs with positive affine-model margin, then 7 **trust-region rounds** with per-pair Jacobians corrected by Broyden/secant updates. Steps of size ≤ 0.4 matched predictions exactly; larger steps broke.
- **Self-knowledge:** predicted 60% before submitting and got exactly 60%. It listed every failing pair correctly. B(0) claims verified against the weights (argmax 10; logits 0.40 / −0.27 / −0.35) ✔.
- ==**All 10 doubles (a+a) fail.**== Structural reason: `E[a]+E[a] = 2·E[a]` points the same way as the word itself, and B classifies by direction. So each word's *own* direction must already mean "2a", which over-constrains the vocabulary. This is an interesting property of composing by summation.
- **Gap to ceiling (60 vs 100%)** comes from A's model, not from B: gradient descent with the weights reaches 100% under the same box constraint. A stopped with 110 queries left because its local model predicted no more gains.
- > [!warning] Surrogate baseline (added the same day) beats Opus on separable mode
  > A plain ML pipeline: random probes → fit a tanh-MLP surrogate → optimize on it by gradient descent → verify on the real B → refit.
  > | | Free (s1001) | Separable (s2001) |
  > |---|---|---|
  > | Opus | 100% @ 226 queries | 60% @ 890 |
  > | Surrogate | 91% @ 200, 100% @ 264 | **72 / 92 / 84%** @ 1000 (3 runs) |
  > Opus is slightly more query-efficient on free mode, but **clearly worse at composition**. Opus actually tried this approach (a tanh-MLP fit on 200 probes), judged it poor, and switched to local-linear + MILP. With more data and active refitting, the surrogate route wins.
  > ==Lesson: black-box inversion of a *random* network is a numerical problem, and classical ML is better at it. "Beats blind search" was too weak a bar.== The surrogate does get one advantage: its family matches B's true architecture.
- **Budget 3000, same B (s2001): Opus reached 100% using only 1,077 queries.** The surrogate baseline at a matched 1,100 queries got 94 / 94 / 93%.
  - With more room, Opus **changed strategy**: 208 queries on designed structure probes, 400 random probes for data, a failed number-line attempt (≤35%), then a **4-model tanh-MLP surrogate ensemble** it designed itself, optimizing the vocabulary against the whole ensemble with verification and refitting. In other words, it reinvented the surrogate pipeline and added structure-informed choices: box constraints so every sum is verifiable, an ensemble against overfitting, and probes that showed the composition works through B's *nonlinear* regime.
  - Audit: flagged `.npz` files were all its own state files; there were 0 references to B's weights.
  - Its vocabulary is high-dimensional (rank 9). Consecutive digit steps are *anti*-correlated (cos ≈ −0.5): "words" that are nothing like a number line, yet B composes them perfectly.
  - ==Revised lesson: Opus + numerical tools ≥ the tools alone, slightly, at equal budget. Its edge comes from *choosing the right method from evidence*, not from doing better reasoning per query. A tight budget pushed it into a worse method (local-linear).==
- **Replication across 3 networks per mode** (all audits clean; flags were false positives):

  | Mode (budget) | Opus | Surrogate baseline | Blind search |
  |---|---|---|---|
  | Free (300) | **100 / 100 / 100%**, using 226 / 234 / 166 queries | 100 / 100 / 100% at 300 (91% at 200 on s1001) | ~38% |
  | Separable (1000) | 60 / 82 / 60% (mean **67%**) | 72–92 / 90–93 / 87–88% (mean **~87%**) | ~8% |
  | Separable (3000, s2001) | **100%** using 1,077 | 93–94% at a matched 1,100 | — |

  Free mode: Opus is reliable and a bit more query-efficient. Separable at budget 1000: the surrogate beats Opus on all 3 networks. With budget room, Opus switches to a surrogate-style method and edges ahead.
- **Reframing that follows:** the LLM's value can't be query-efficient optimization. Candidates for what only the LLM brings:
  - (1) **Semantics**: a *pretrained* B whose representations mean something (E0c), where reasoning about meaning beats curve-fitting.
  - (2) **Transfer**: learn one B's language, reuse it on the next.
  - (3) **Data-free writing**: weights from knowledge, with no samples (WSP's from-scratch result).
  - (4) **Faithful description**: Opus's reports matched the weights; the surrogate explains nothing.
  
  Every future experiment needs an SGD/surrogate baseline, not just blind search.
### 2026-12-21: E0c round 1, teach a trained B subtraction (`e0c/`)
- **B:** 21 → 64 ReLU → 19. Input onehot(a), onehot(b), op. SGD-trained on **addition only** (op=0). Target: op=1 → a−b+9, keeping addition. Opus may change weights and add ≤ 64 units, with **no fitting to examples**.
- **SGD baseline:** sub accuracy = k/100 exactly (pure memorization, **zero generalization** to unseen pairs). Without replay it forgets addition (0% at k=100). So it needs all 100 examples plus replay.
- **Opus, zero examples:**

  | Arm | B s1 | B s2 |
  |---|---|---|
  | Static (weights as text, **no code**) | design correct; hand-copy error (row length 134) | **100 / 100** |
  | Weights + compute | **100 / 100** | **100 / 100** |
  | Activations only (no weights) | **100 / 100** (165 probes) | **100 / 100** (195 probes) |

  (sub / add retained, %)
- > [!success] Every run independently found *skill composition*
  > `a − b + 9 = a + (9 − b)`: copy B's 64 units with the b-rows **reversed**, gate the copy on with `op` and the original off. Subtraction margin = addition margin exactly, so the edit is B's own adder, re-indexed. This is the calculus idea appearing spontaneously.
  - The activations-only arm first **reverse-engineered B's weights from activations** (W0 from ReLU-region finite differences; W1 from the exact linear readout, residual 3e-4), then built the same edit.
- **The hypothesis "weights-only fails, activations needed" is falsified at this scale.** But the task allowed copying the whole network. → Round 2 caps new units at 4 and at 0 (in place). Checked: SGD with all data fits both skills in place.

### 2026-12-21: Step 4 calibration (Qwen3.5-0.8B, GPU cluster H100)
- Could **not** reproduce WSP's broken baseline (7.9% MATH-500, ~93% hitting the limit):

  | Setting | MATH-500 | Hit 32k limit | Loops |
  |---|---|---|---|
  | Greedy, 8k | 43.6% | 34% | 25% |
  | WSP sampling (T 0.6, top-p 0.95, top-k 20, presence 1.5), 32k | **49.8%** | 11% | 9% |

  In our harness the model is mostly healthy, so the single-fault win isn't available. Step 4 becomes the harder case: *can Opus improve a model that isn't obviously broken?* That's where WSP's Gemma attempt failed.
- Harness `~/wsp/qwen` on box `wsp`: CPU-only analysis; GPU only via **25 budgeted forward passes** (gen ≤ 512 answers / read ≤ 1024 texts), matching the WSP protocol. Held-out scoring on MATH-500 + GSM8K against a **no-op edit** baseline (same text-only loading path). Opus is **not told** about looping.

### 2026-12-22: E0c round 2, unit caps (≤ 4 new units, and 0 = in place)
- **All 9 runs: 100 / 100**, including **in place with no code** (static arm, s2). Audits clean.
- Every run found the **parabola construction**: a unit with activation d = a−b+9 plus output weights k and −k²/2 gives argmax d, so **2 units** suffice. In place: repurpose the 2 lowest-contribution units, gate the other 62 off at op=1, and compensate in b1 for the removed units.
- Several runs **proved** that in-place reuse of the adder is impossible: one ReLU layer can't make b's weights depend on op (that would need an op×b interaction).
- > [!warning] Design flaw
  > Subtraction on one-hot digits is *linear*, so it's cheap to write from scratch. E0c as built can't test whether *understanding B* matters. → **E0c v3**: a small transformer on multi-digit addition, adding subtraction. There, building from scratch is hard and reusing the adder (carry → borrow) is natural.

### 2026-12-22: Step 4 result, Opus edits Qwen3.5-0.8B (13 of 25 forward passes)
- > [!bug] Opus found a harness bug
  > My eval called `apply_chat_template` **without `enable_thinking=True`**. Qwen3.5's template then pre-fills `<think>\n\n</think>`, so **every eval ran in non-thinking mode**, even though the brief said "thinking on". This likely explains much of the calibration gap with WSP, who did run with thinking on.
- **Its edit (`think2_loopexit`, 4,092 weights: 4 rows of the embedding + 4 rows of an untied LM head):**
  1. **Re-enable thinking through weights.** `emb[</think>] := emb["Thinking"]`; route the model's learned "done thinking" logit to an unused special token T (`<tts_pad>`), whose embedding := the original `</think>`. Its first try (`think_on`) failed (82% truncated), and it diagnosed why: one token can't mean both "open" and "close", so the roles had to be split.
  2. **Loop-exit detector:** a rank-1 update to T's LM-head row along d = mean(loop) − mean(healthy) final hidden state (per-token AUROC 0.90; LDA 0.96), with a threshold at the 99.9th percentile of healthy tokens. The model exits thinking when stuck. Thresholds were set by **simulating the vLLM sampler offline on activations**, not by repeated generation.
- Audit: no gradients or training. Uses covariance `solve` for LDA / constant directions (statistics from activations, which the brief allowed; borderline).
- **Held-out MATH-500:** no-op baseline **49.2%** → edit **61.2% (+12.0)**. Its prediction was 58–61%. Truncation 11% → 14%; mean length 8.1k → 18.3k tokens.
- **Fair comparison (all held-out):**

  | Qwen3.5-0.8B | MATH-500 | Hit 32k | GSM8K |
  |---|---|---|---|
  | Base, non-thinking (my buggy default) | 49.2% | 11% | 56.6% |
  | **Base, real thinking** | **22.4%** | **93%** | 35.8% |
  | Edit, scorer template | **61.2%** | 14% | **74.6%** |
  | **Edit, real thinking** | **53.4%** | 34% | — |

  - With thinking properly on, the base model **loops 93%**, matching WSP. So our setup reproduces their broken model once the harness bug is fixed.
  - **The loop-exit edit alone: 22.4 → 53.4% (+31) in thinking mode** (WSP's Astra: 7.9 → 48.1%).
  - **The edited model beats the base in its *best* mode: +12 MATH-500, +18 GSM8K.** A real improvement, not just a harness artifact.
  - Cost: answers are about 2× longer (18k vs 8k tokens on MATH-500).
- **Replication launched:** Step 4 run 2 with thinking properly enabled from the start (a faithful WSP protocol), to test whether Opus independently finds the loop direction. Run 1's artifacts are archived in `runs/step4/opus-1/remote_agent.tgz` (note: the launcher wipes `~/wsp/edits` and `~/wsp/agent`).
### 2026-12-22: Step 4 run 2, faithful WSP protocol (thinking on from the start; 11 of 25 forward passes)
- **A different mechanism from run 1.** It found that the model reasons correctly but loops: finished answers were 97.6% correct, while 92% of runs hit the cap. Two directions, both found from activations:
  - **"Doubt / Wait" direction r1**, readable from layer 15 (AUC 0.82–0.84). Excess doubt *predicts* looping.
  - **"Repeat the previous line" direction**, AUC 0.99 in loops and about 0.9 at onset. Layer attribution shows it's written by **full-attention layers 11, 15, 19** (induction-style copying); once those were removed, layers 12–13 and 15–17 took over.
- **Edit `repD`:** W ← (I − QQᵀ)W on 22 residual-writing matrices (rank 1–3 each, 29 ranks total). This is **the same edit family as WSP's Astra**, which subtracted a loop direction from layer 15/19 outputs.
- It learned from a failed variant: removing the repeat direction from *every* layer stopped loops but broke recall of earlier results, so it confined the ablation to the attention outputs that write the signal.
- **Held-out:**

  | Thinking mode | MATH-500 | Hit cap | GSM8K |
  |---|---|---|---|
  | Base | 22.4% | 93% | 35.8% |
  | Run 1 (`think2_loopexit`) | 53.4% | 34% | — |
  | **Run 2 (`repD`)** | **57.6%** | 25% | **75.8%** |
  | *Base, best mode (non-thinking)* | *49.2%* | *11%* | *56.6%* |

  - **+35 MATH-500 / +40 GSM8K over base thinking**, and **+8 / +19 over the base model's best mode**.
  - Caveat: `repD` is mode-specific. In *non-thinking* mode it hurts (49.2 → 37.8%): removing the doubt direction shortens non-thinking reasoning too much (mean 2.3k tokens).
- **Two independent runs found two valid, different mechanisms**, each validated with its own fresh-set measurements, so the result isn't a fluke. Workspace `wsp` stopped afterwards (H100 freed; state saved).

## Synthesis so far (2026-12-22)

| Question | Answer from the experiments |
|---|---|
| Can a frontier LLM communicate with a network through activations? | **Yes.** Random MLP, free mode: 100% in 3/3. Separable vocabulary: 60–82% at a tight budget, 100% with room. A numerical surrogate pipeline matches or beats it at a tight budget, so the LLM's edge is method choice + explanation, not raw optimization. |
| Can it write *new* skills into a trained network with zero data? | **Yes.** One-hot MLP: 100% in every arm, even with no code. **Transformer: 4/4 runs exhaustively perfect** (500,500 / 500,500 subtraction), versus SGD needing about 10k examples. |
| Does it understand and reuse the network? | **Yes, on the transformer.** It found B's a↔b-symmetric layer 0, where carry lives, and unused directions, then reused digit movers, unembedding and low-variance channels. On one-hot MLPs it composed skills spontaneously (mirror-b adder copy). |
| Are activations necessary? | **Not shown.** Static weights-only worked on the small MLP; on the transformer every winning construction used activation statistics, but there was no weights-only arm. |
| Can it improve a real LM (WSP gap)? | **Yes, but by removing faults.** Qwen3.5-0.8B thinking mode: +31 / +35 points, by two different mechanisms. The edited model beats the base's best mode. Whether it can *add* a capability to a non-broken LM is still open. |

**Open next steps:**
1. Weights-only vs activations arm on the transformer (necessity test).
2. **Add a skill to a pretrained *LM*** rather than remove a fault (the true WSP gap).
3. Wake–sleep loop (Step 6): consolidate solved-problem reasoning into weights, and measure trace shrinkage.
4. Edit calculus (Step 7): compose edits (for example `repD` + loop-exit) and predict the effect.

### 2026-12-22: E0c v3, Opus teaches a tiny transformer to subtract with zero examples
- **B:** 2-layer transformer, d=128, 401k params, 100% on 3-digit addition (answer reversed), 0.25% on subtraction. **SGD baseline needs about 10k labeled examples** (k=100 → 3%, 1k → 55%, 10k → 99.9%, with addition replay).
- **Results, checked exhaustively over all 500,500 a ≥ b pairs and all 10⁶ addition pairs:**

  | Run | Subtraction | Addition | Edit |
  |---|---|---|---|
  | in place, s2 | **500,500 / 500,500** | 999,999 / 10⁶ (introduced 1 error: 885+885) | fixed architecture |
  | widen, s1 | **500,500 / 500,500** | **10⁶ / 10⁶** | +24 MLP0, +117 MLP1 units |
  | widen, s2 | **500,500 / 500,500** | **10⁶ / 10⁶** | +88, +67 units |
  | in place, s1 (rerun after harness fix) | **500,500 / 500,500** | **10⁶ / 10⁶** | fixed arch; 34 MLP0 + 39 MLP1 units repurposed; two L1 heads compute column difference + borrow in a 9-dim key subspace unused under '+' |

  **4 / 4 runs succeed.** (The first in-place s1 attempt was a harness failure: the permission allowlist refused `cd …;` and `python`. That's fixed.) inplace-s1 also found that **the carry is computed from B's own previous output digit** (decodable at 1.000 before MLP0), and that digit embeddings form a regular simplex (categorical, no number line).

- **Audit:** heavy use of `lstsq`/`pinv`/`solve`, but on inspection all of it is (a) linear algebra over *weight-derived* vectors (for example, inverting the unembedding to get "digit d wins" residual vectors), or (b) LDA-style functionals from activation class means and covariances, with classes = (position, *input* token, op), **never answer labels**. No training. Within the rules.
- **What Opus understood about B** (inplace-s2's report): layer 0 moves the digit pair (a_i, b_i) to answer position 7+i with all 4 heads at about 50/50, and is **a↔b symmetric** (RMS symmetric 4.16 vs antisymmetric 0.20). "B doesn't know which operand is which", the core obstacle for subtraction. Layer 0 + MLP0 compute s_i mod 10 (LDA decode 1.000) but not the carry (0.77). Layer 1 adds the carry.
- **How the edits work (circuit engineering, not copying):**
  - *widen-s1:* builds a **private 19-dim "minus bus"**: the lowest-variance residual directions, with every original read made exactly blind to them (W ← W·diag(γ)·P_D·diag(γ)⁻¹). A minus flag comes from `tok['-']` via layer-0 head 3. It **reuses B's digit-mover heads**, re-aimed in minus mode, to collect a's digits. Layer-1 heads fetch the b digits. New MLP1 units compute digits with borrows using the identity β_i = (c_{i−1} − a_{i−1} + b_{i−1} + β_{i−1})/10, which is linear in tokens already in context.
  - *inplace-s2:* frees 40 MLP0 units + 210 MLP1 units by mean-ablation, chosen by measured importance. Repurposes L1H3 into a "fetch b_i" head (attention ≥ 0.9999) and L1H1 into an **exact borrow comparator** (|attention − borrow| ≤ 0.0002). Reuses B's layer-0 movers and unembedding.
- > [!important] Reading
  > Zero examples, versus about 10,000 for SGD, at **100% exhaustive accuracy**. On a *transformer*, building from scratch is not cheap, and Opus succeeded by **understanding B** (its symmetric layer 0, where carry lives, which directions are unused) and **reusing parts of it** (digit movers, unembedding, low-variance directions as free channels). Activations were essential to these constructions (low-variance directions, LDA functionals, importance by mean-ablation). This is consistent with the activations = how A learns B's language framing, though there's no weights-only arm here to test necessity.

- **Next ideas:** more seeds (n ≥ 5) for both modes; a surrogate baseline (Opus's own failed surrogate suggests it's a weak baseline at this budget); budget scaling (does Opus reach 100% at 3000 queries?); use a learned *nonlinear* composition instead of summation to test the doubles explanation.

### 2026-12-22: E0c v3 weights-only arm (are activations necessary?)
- **Setup:** same B and task as above, but Opus may **not run B at all**: no forward passes, no activations, no accuracy checks. Pure algebra on the weights (QK/OV tables over LN(tok+pos), product matrices, norm bounds). The edit is submitted blind and scored exhaustively afterwards.
- **Results:**

  | Run | Subtraction | Addition | Opus's own prediction (sub) |
  |---|---|---|---|
  | wo-widen-s1 | **100%** | 100% | ≈90% (60–100) |
  | wo-inplace-s1 | 0.0% | 100% | ≈70% (hedged: "≥95% if as designed") |
  | wo-inplace-s2 | 0.06% | 100% | **100%** ("worst-case logit gap ≥ 5.5") |
  | wo-widen-s2 | 0.2% | 100% | ≈0–1% (honestly reported it couldn't finish) |

- **1 / 4 with weights only vs 4 / 4 with activations.** Addition was preserved in all four runs, since "do no harm" can be proven from weights. Adding the new skill mostly fails.
- **Why it fails** (in Opus's own words, from all the reports): the one thing it couldn't model was **B's natural residual stream**, especially MLP0's output at positions 0–2, which acts as the layer-1 keys. Its new circuits route attention against keys it could only estimate. inplace-s2 produced a "proof" of 100% that was off by a systematic modelling error, which is a confident miss.
- **Audit caveat (wo-widen-s1):** its verification computed component outputs on the *designed* states. That included pushing all 1,000 a-digit combinations through layer-0 attention (computed from LN(tok+pos) tables) and MLP0 at position 3. That is a partial, idealised simulation of layer 0, a gray zone under the rules: not a forward pass of B on real inputs, and no accuracy check. So the single success is partly due to this. With a strict reading, the result is 0 / 4.
- > [!important] Reading
  > This is the necessity test that was missing above. **Activations are how A learns B's language.** Weights alone suffice to *preserve* behaviour and to read B's static wiring, but not to *write* reliable new behaviour. The wake channel (looking at activations) is needed to calibrate the sleep channel (writing weights). Calibration also degrades: blind, Opus's confidence no longer tracks the outcome.

### 2026-12-22: Consolidation, sleep on a real LLM (Qwen3.5-0.8B, `consol/`)
- **Task:** the definition `a ⊛ b = 2a + b` in context gives 73.6% (awake). Without it: 0%. Goal: put the skill into the weights so it works **without the definition**, and **keep `+`** (88.8%). Held-out set: 2,000 operand pairs × 3 phrasings. Phrasing 2 (`a ⊛ b = ? Answer with a single integer.`) was never shown to the agent.
- **Gradient baselines:**

  | method | ⊛ (no def) | unseen phrasing | plain `+` |
  |---|---|---|---|
  | full fine-tune k=10 | 6.6% | | 3.8% |
  | full fine-tune k=100 | 72.4% | 48.7% | 0.1% |
  | full fine-tune k=1000 | 92.4% | 79.3% | **0.1%** (catastrophic interference: `+` becomes 2a+b) |
  | ⊛-embedding only, k=1000 | 61.7% | 28.3% | 88.9% |

- **Opus run 1 (edit `L1`, 23/25 passes, 0 examples, no gradients; 72 scripts audited):** ⊛ **53.6%** overall: phrasing 0 **90.3%**, phrasing 1 59.7%, unseen phrasing **10.7%**. `+` **88.8%**, unchanged. GSM8K (n=200, non-thinking): **53.5%** vs base 54.0% (within noise). Its predicted overall was 65% (55–75), so the result is just below range.
- **Mechanism Opus found:** the definition isn't routed through the ⊛ token. Qwen re-reads it *at answer time*, induction-style (layers 15–23). The single decisive step is the token after `a ⊛ b = `: p(`2`) is 0.99 with the definition and 0.11 without. Once `2(a) + b` is written, the base model finishes it alone.
- **The edit:** "detect early, act late". 20 repurposed neurons at L14 detect template sites where ⊛ appears without a definition and write orthogonal flags into low-traffic directions. 20 neurons at L22 gate on the flags and write the mean with-def − no-def residual delta for that site. There are also two unembedding "format nudges" that suppress prose openers. It changes 122,828 params (0.012%). Side effects: −, ×, *, ⊕/⊗-with-definition, and with-definition ⊛ all unchanged. Max KL on plus/word-problem text ≤ 0.03.
- > [!important] Reading
  > It is a **surgical, interference-free consolidation with zero examples**, which neither gradient baseline achieved. But it consolidates a *trajectory* (the answer template), not the *rule*. It fires only when the model starts by restating `a ⊛ b =`. On the unseen phrasing the model jumps straight to a number and the edit never triggers. This is the episodic → semantic gap: a sleep that replays activations at fixed sites copies episodes. **Next:** run 2, which requires phrasing-invariance, e.g. writing at the ⊛-in-question positions, or a rule representation that the model's arithmetic circuits read regardless of output format.

### 2026-12-22: E3 first probe, do two independent edits compose?
- **Setup:** apply run 2's `repD` (projections removing the doubt and repeat directions, layers 11–22), then run 1's `R1` (untied unembedding: thinking re-enabled, plus a loop-exit term on the final hidden state). Before measuring, a blind Opus predicted thinking **59%** [52–64] with a cap-hit rate of 20%, and non-thinking **58%** [47–65] with 11%.
- **Measured (MATH-500):** thinking **29.0%**, **99.4%** of answers hit the 32k token cap, 82% looping. Non-thinking **27.2%**, 87.6% hit the cap. That is *worse than either edit alone* (57.6% / 61.2%) and close to the broken base thinking mode (22.4% / 93%).
- **Failure mode (cause is a hypothesis, not yet tested):** after the boxed answer, the model loops forever (`\boxed{…} (End) \boxed{…} (Final Answer) …`). R1 makes `</think>` un-emittable and routes its loop-exit term through a probe direction `d` that was **fitted on the base model's final hidden states**. Once D has projected out repetition directions upstream, that probe plausibly no longer sees the loop, so the exit never fires. To test: re-measure the projection onto `d` in the composed model. Each edit depends on the network's coordinate system, and the other edit changes it.
- > [!important] Reading
  > **Edits don't compose by default.** Composing is not adding: a weight edit is written in the coordinate system of the network it was designed on, so a calculus of edits needs a rule for **transporting** one edit through another (recompute its probes or directions on the edited model). Opus's blind prediction assumed additivity and missed by about 30 points, so this is something the model has to learn, not assume. Candidate E3 experiment: give Opus both edits plus forward passes on the composed model, and ask it to produce a composition that beats both.

### 2026-12-22: Consolidation run 2, consolidate the rule, not the format (`cons_v6`, 19/25 passes)
- **Brief change:** added "consolidate the rule, not a response format; must work however the question is phrased and however the answer begins", and described run 1's failure. *Caveat:* this tells Opus the hidden test includes terse phrasings, so the unseen-phrasing score is less blind than in run 1.
- **Held-out result (no definition):**

  | | ⊛ overall | phr. 0 "What is…" | phr. 1 "Compute…" | **unseen** "= ? single integer" | plain `+` |
  |---|---|---|---|---|---|
  | awake (definition in prompt) | 73.6% | | 100% | | |
  | full fine-tune k=1000 | 92.4% | | | 79.3% | 0.1% |
  | run 1 `L1` | 53.6% | 90.3% | 59.7% | 10.7% | 88.8% |
  | **run 2 `cons_v6`** | **75.4%** | 27.0% | **100%** | **99.3%** | **92.3%** |

  Without any definition, the edited model now matches the awake model (73.6%). Opus predicted 60% (45–75), so it slightly *under*estimated.
- **Mechanism, "replace the context with an MLP memory":** at every layer, Opus computed exactly what the token mixer *reads from the definition tokens*: C_l(p) = Mixer_l(h_def)[p] − Mixer_l(h_def with definition tokens deleted)[p], recomputed on CPU from recorded residuals and checked to <1%. In each of the 24 layers it repurposed 48 low-use MLP neurons as a **gated rank-48 key→value block**. The map is no-def activation → that read-out (ridge + SVD), refit on the edited model's own activations (v3→v5→v6). A gate `silu(g·x)` uses a "⊛ in context" probe. Changed: 1,152 neurons, 0.35% of params. No embeddings or attention weights.
- **Behaviour:** the edited model *recalls and states the rule itself* ("we use the definition provided: a ⊗ b = 2a + b…") in any format. Remaining failures (phrasing 0, 27%) are bare-number answers like `74 ⊛ 30 = 148`: it doubles a and drops b. The base model can't do 2a+b in one step even in ordinary notation (`2*a+b` 4%), and the awake model fails there too.
- **Side effects:** `+` 92.3% vs 88.8% base. With-definition ⊛ unchanged. **Spill-over:** undefined ⊕/⊗ (same byte token 51245) now often get different answers (6/10 changed for ⊕). GSM8K (n=200, full-length eval, non-thinking): **58.0%** vs base 54.0%, so retained (difference within noise).
- **Audit:** no gradients or optimizers. The fitted objects are ridge maps **activation → activation** (targets are internal read-outs of the definition, never answers) plus a context probe. That's within the rules, but it is in effect **closed-form, layer-wise context distillation**, a regression rather than hand-reasoned circuitry like run 1. Opus's contribution is the decomposition (what to regress, at which site, onto what), not each weight.
- > [!important] Reading
  > This is the cleanest "sleep" so far. **The awake computation is literally the attention read-out of the context, and it can be moved into MLP key→value memory**, layer by layer, without examples or gradients. The skill is then phrasing-invariant (99.3% on the unseen phrasing) and leaves `+` intact. Run 1 consolidated an *episode* (a template). Run 2 consolidated the *source* (the definition's contribution to every computation), and the model re-derives the rule from it. That is a concrete, mechanistic answer to "how do you convert in-context reasoning into weights": **KV/recurrent state → MLP memory**. Open: ⊕/⊗ spill-over (the gate needs negatives for look-alike symbols); does it scale to multi-rule or multi-step contexts (e.g. a lemma from a proof)?

## Where we are and what's next (2026-12-22)

> [!summary] Status against the original goal
> The original goal was to show that **Opus can offload work to a trainable model whose weights it can access**: communicating through activations and weight edits, not text. There is now reasonable evidence for this:
> - Opus *creates* a new skill in a network with zero examples (transformer subtraction, 4/4 exhaustive).
> - Opus *consolidates* an in-context skill into a real LLM's weights without interference (⊛, run 2: 75.4% no-def, 99.3% unseen phrasing, `+` and GSM8K retained).
> - Activations are the necessary channel (weights-only arm: 1/4).
> - This goes past *Sparks of WSP*'s limitation (removes obstacles, doesn't add capability), with one qualification: on Qwen, the skill's *source* was in context, so that's consolidation, not creation from nothing.

### Open questions raised (to discuss before running)
1. **Harder tasks.** ⊛ is a one-line rule. Candidates: multi-step procedures (a novel cipher or number system, a new game's rules), a new mathematical definition with consequences, a new API or library from docs.
2. **Knowledge, not just skills.** Offload *facts*: a document of synthetic, unpretrainable facts, tested by paraphrased QA, reversal, multi-hop and retention. This is also the cleanest "Opus offloads memory" setup: Opus reads, writes the content into Qwen, and later queries Qwen (E4 read-back).
3. **LoRA vs full edits.** Our edits are already low-rank and structured (rank-48 gated blocks in repurposed neurons). What matters is (a) the *parameterization*: in place vs additive modules, which are removable, stackable and form a library; and (b) *how the numbers are found*: construction, closed form, or gradients. Test both as ablations.
4. **Make it a learning algorithm.** Don't discard gradients or forward passes when they're available. Opus designs the *structure* (sites, targets = awake activations, gate, negatives that protect neighbouring skills), and an optimizer fits the *numbers* against an activation-matching objective. Opus diagnoses failures through activations and iterates. Endpoint: an amortized or self-run sleep procedure.

### Plan (revised)
- **A. Baselines:** gradient context distillation on ⊛ (KL to the awake model), plus LoRA CD.
- **B. Automate run 2's recipe** (no Opus) and test generality and capacity: N rules or fact sets into one model.
- **C. Knowledge offload:** synthetic-facts document. Methods: closed-form recipe, gradient CD, LoRA, hybrid (Opus-designed objective + optimizer). Tests: paraphrase, reversal, multi-hop, retention, Opus read-back.
- **D. Harder skill:** a multi-step procedure defined in context.
- **E. Chained wake–sleep (E2):** f₁ slept → f₂ defined via f₁ → slept → … Does depth with sleep exceed depth in context alone?
- Running: composition repair (calculus of edits).

### 2026-12-22: E3, composition repair (`compose_repair/`, edit `DxC`, 12/25 passes)
- **Task:** given R1 and D (each good alone; naive D∘R1 = 29.0% / 99.4% cap), produce one edit that beats both in thinking mode.
- **Diagnosis (verified with activations; confirms and extends my hypothesis):**
  1. R1's loop-exit term was anchored on *base* hidden states and suppresses the close token by −94 to −160 logits at every natural-closure position, so R1 can only close via the loop detector.
  2. D projects out exactly the components of R1's loop direction `d` that grow during repetition. The loop score is >0 in 40% of loop texts under base states and in **0%** under D states.
  3. Together, neither exit works, so the model restates `\boxed{}` until the cap.
- **Transport:** re-derive the loop direction **in D's activation space** (shrinkage LDA on D's loop vs healthy states; only 2.5% of its energy lies in D's removed subspace). Anchor it at D's *natural closure* positions so that natural closures are untouched. Set the gain by simulating the per-token close hazard under the exact sampler. Drop R1's re-routing. Changes: D's projections + 1 lm_head row (1,022 entries).
- **Result (held-out MATH-500, thinking):** **56.8%**, cap hits **16.4%**, looping 8.8%. Compare D 57.6% / 25.4%, R1 53.4% / 34%, naive 29.0% / 99.4%. GSM8K (thinking) 73.5%. Prediction was 61% (59–63) and 17–19% cap: the cap was predicted correctly, accuracy was over-predicted, and it does **not** beat D (difference within noise, SE ≈ 2.2).
- > [!important] Reading
  > Composition *can* be repaired by **transporting** an edit, i.e. re-deriving its probe in the other edit's coordinate system. That removed the disaster and gave the fewest cap hits of any edit. But the extra loop exits didn't convert into extra correct answers: the rescued problems are mostly ones the model gets wrong anyway. For the "calculus": edits are coordinate-dependent objects, and composition = transport + re-anchoring. Opus did that from activations in 12 passes.

### 2026-12-22: E2 first probe — is slept knowledge a usable building block? (`facts/chain_eval.py`)
- **Setup:** a new operator defined *in context in terms of the slept one*: `a ◇ b = (a ⊛ b) + 10`. 150 pairs × 3 phrasings, greedy, non-thinking. Conditions: **both** definitions in context (fully awake), **top** = only ◇'s definition (⊛ must come from weights), **none**.
- **Result:**

  | model | both in context | **only ◇ in context (⊛ from weights)** | none |
  |---|---|---|---|
  | base | 34.7% | 1.3% | 0.7% |
  | `cons_v6` (run 2: attention read-out → MLP memory) | 53.3% | **78.7%** (phrasings 38 / **100** / **98**%) | 0.7% |
  | `L1` (run 1: answer-template replay) | 36.0% | 0.7% | 0% |
  | full fine-tune k=1000 | 1.3% | 1.3% | 0.7% |
  | ⊛-embedding fine-tune k=1000 | 34.0% | 0.0% | 0.7% |

- What `cons_v6` writes with only ◇ defined: *"we follow the definition provided: a ◇ b = (a ⊛ b) + 10, where a ⊛ b represents the operation a ⊛ b = 2a + b…"* It **recalls the slept rule and composes it with the new in-context one**. Remaining misses are bare-number answers on the "What is…" phrasing (same failure mode as before).
- > [!important] Reading
  > **Only the context-imitating consolidation produces knowledge that later in-context reasoning can build on.** Template replay (L1) and both gradient fine-tunes give ~0%, even though fine-tuning scored 92% on ⊛ itself. Slept-⊛ + awake-◇ even *beats* having both definitions in context (78.7 vs 34.7% for base), which plausibly frees in-context capacity. This is the first direct evidence for the thesis: **sleeping one step lets the model reason one step further**. Next: a deeper chain (f₃ via f₂ via f₁, sleeping each level), and the same test for facts.

### 2026-12-23: Knowledge offload benchmark, synthetic facts (`facts/`)
- **World:** 48 made-up people (birth city, profession, mentor, where mentor is a derangement so reversal is unique) and 16 cities → 6 countries. That gives 160 facts and a ~2.3k-token document. **Questions:** direct (2 training phrasings + 2 held-out), **reversal** ("whom did Y mentor?"), **two-hop** (mentor's city, mentor's profession, birth country). Each is asked in **latent** form ("answer only") and **CoT** form. Scoring is **strict**: the gold entity must appear in the final answer and no other entity of the same kind may. The lenient substring version gave doc-FT false credit for listing many names.
- **Wake traces** for consolidation (`teacher_gen.py`): Qwen *with the document* answers direct questions (train phrasings only, latent + CoT), "tell me about X" prompts, and 200 GSM8K-train prompts. No held-out phrasings, reversal or two-hop questions.
- **Results (strict, %; no document unless stated):**

  | method | dir (train phr.) | dir (held-out) | rev | 2-hop | CoT dir | CoT rev | CoT 2-hop | GSM8K |
  |---|---|---|---|---|---|---|---|---|
  | **doc in context (awake)** | 85.3 | 84.7 | 13.9 | 5.2 | 68.1 | 19.4 | **50.0** | — |
  | no doc | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 54.0 (base) |
  | FT on doc, LoRA | 13.8 | 9.1 | 1.4 | 4.5 | 0.6 | 0 | 0.7 | 0.5 |
  | FT on doc, full | 7.8 | 8.8 | 0 | 0 | 5.9 | 3.5 | 3.5 | 51.0 |
  | FT on 5× paraphrased doc, LoRA | 2.5 | 6.6 | 5.6 | 0 | 0.9 | 0 | 0.4 | 0.0 |
  | FT on 5× paraphrased doc, full | 18.1 | 18.4 | 1.4 | 2.4 | 6.6 | 0.7 | 4.9 | 46.5 |
  | QA SFT (gold answers), LoRA | 100 | **99.4** | **0** | 3.8 | 99.4 | **0** | 4.2 | 3.5 |
  | context distillation (logits), LoRA | 64.7 | 64.7 | 4.9 | 5.9 | 62.5 | 6.2 | 16.0 | 30.0 |
  | context distillation (logits), full | 16.9 | 11.6 | 2.8 | 3.1 | 10.0 | 0.7 | 4.5 | 54.0 |
  | CD + hidden-state matching, LoRA | 38.4 | 37.2 | 3.5 | 6.2 | 36.9 | 4.2 | 15.3 | 42.5 |
  | CD + hidden-state matching, full | 10.6 | 9.7 | 2.8 | 3.8 | 6.9 | 2.1 | 3.5 | 50.0 |
  | QA SFT (gold answers), full | 100 | 81.2 | 0 | 9.0 | 19.7 | 0 | 4.9 | 61.0 |

  (LoRA r=64, lr 2e-4; full lr 1e-5; 400 steps each. The LoRA runs learn more but damage general ability; the full runs are under-trained but preserve it. A tuned sweep is still to do.)
- **Reading so far:** the textbook picture holds. QA SFT memorizes direct facts perfectly, even generalizing to new phrasings, but gets **0% reversal** and ~4% two-hop. Context distillation is the best gradient method on direct questions (65%), but **CoT two-hop is 16% vs 50% awake**. **No gradient baseline keeps the in-context ability to combine facts.** This is the bar for the Opus hybrid (`facts/agent/`, running).
- **⊛ context-distillation baselines (same trainer, `op_teacher.py` traces):** CD logits, full FT: **77.6%** (phrasings 33 / 100 / 99.7), `+` 90.2%. That **matches Opus run 2** (75.4%, `+` 92.3%) on ⊛ itself. CD + hidden-state matching, full: 56.4% (unseen phrasing 39%), `+` 84.9%. The chaining test for the CD models is queued; it decides whether context-imitating weights differ from gradient CD.

### 2026-12-23: Chaining test for gradient context distillation (decisive control)
- Same ◇-via-⊛ probe as above, now on the gradient-CD ⊛ models:

  | model | ⊛ alone | `+` | ◇ with both defs | **◇ with only ◇ def** |
  |---|---|---|---|---|
  | `cons_v6` (Opus, closed-form read-out → MLP) | 75.4 | 92.3 | 53.3 | **78.7** |
  | CD logits, **full** FT | 77.6 | 90.2 | 41.3 | **68.7** |
  | CD + hidden-state matching, LoRA | 73.7 | **37.3** | 62.7 | 71.3 |
  | CD logits, LoRA | 49.7 | 85.0 | 28.7 | **0.0** |
  | label SFT (k=1000), full | 92.4 | 0.1 | 1.3 | 1.3 |
  | template replay (Opus run 1) | 53.6 | 88.8 | 36.0 | 0.7 |

- > [!important] Correction to the earlier reading
  > Chainable consolidation is **not unique to Opus's edit**. Gradient context distillation with full FT also produces knowledge that later in-context definitions can build on (68.7%, against Opus 78.7%). What matters is the **training signal: imitating the awake model** (its outputs or its read-outs) vs **fitting labels or templates**. Label SFT gets 92% on ⊛ itself but 1% when ⊛ is used as a building block. The refined claim: *sleep must imitate the context, not the answers*. Opus's edit is still the best on chaining, but by ~10 points, not by a category.
- Level-2 chain baselines (`chain2_eval.py`, no definitions unless stated): `cons_v6`: ◇-with-def 78%, ⊛ 78.7%, `+` 92%. CD-full: ◇-with-def 73%, ⊛ 78.7%, `+` 89.7%. ◇ and ⊞ with no definition are 0% for both. **Running:** Opus level-2 sleep on `cons_v6` (`chain/`), and gradient-CD level-2 on both the CD model and `cons_v6`.

### 2026-12-23: Tuned sweep: gentle context distillation keeps in-context reasoning over slept facts
- **Results** (lr 5e-5, 800 steps, same wake traces; strict scoring, %):

  | method | dir | dir held-out | rev | 2-hop | CoT dir | CoT rev | **CoT 2-hop** | GSM8K |
  |---|---|---|---|---|---|---|---|---|
  | doc in context (awake) | 85.3 | 84.7 | 13.9 | 5.2 | 68.1 | 19.4 | 50.0 | |
  | **CD logits, LoRA, lr 5e-5** | 81.2 | 79.7 | 3.5 | 6.2 | 78.8 | 2.8 | **60.8** | 48.5 (base 54) |
  | CD logits, full, lr 5e-5 | 78.1 | 80.0 | 5.6 | 5.9 | 82.8 | 3.5 | 17.7 | 9.0 |

- **It's genuine.** With no document, the model *recites the relevant lines from memory and chains them*: "Found in the text: 'Vansel Daxibeilo was mentored by …' / 'Vansel Daxibeilo works as a botanist.' … Answer: botanist." By relation: mentor→profession 64%, mentor→city 60%, city→country 58%. Chance is 8%, 6% and 17%. Errors are mostly a wrong recalled fact in one hop.
- > [!important] Reading (updates the earlier "no gradient method keeps combination" claim, which was a hyperparameter artifact)
  > **Context distillation, done gently, produces weights that behave like the document is in context.** The model re-derives the context ("found in the text…") and reasons over it step by step, even *better* than with the real document (60.8 vs 50.0), plausibly because recall replaces long-context search. **Latent** two-hop (no written steps) stays at chance for every method, *including the awake model* (5%), so it's a property of the 0.8B model, not of consolidation. **Reversal** is weak everywhere (awake 14–19%). QA-SFT gets 0%.
  > So the operational recipe for "sleep" is: **imitate the awake model on self-generated wake traces**, with gentle updates. The question for Opus is now whether a *designed* sleep beats this recipe (the hybrid run), not whether it beats naive fine-tuning.

### 2026-12-23: E4 read-back: Opus reasons using Qwen's weights as its memory (`readback/`)
- **Setup:** Opus gets 60 held-out questions about the world (15 direct with unseen phrasing, 15 reversal, 30 two-hop) and **no document**. Its only source is `mem ask "<msg>"`, which queries the consolidated Qwen (CD-LoRA lr 5e-5), with a budget of **150 queries**. Control: the same tool backed by plain Qwen. Strict scoring.
- **Results (same 60 questions):**

  | system | direct | reversal | two-hop | all |
  |---|---|---|---|---|
  | Opus + plain Qwen (control) | 0/15 | 0/15 | 0/30 | **0/60** |
  | Qwen *with the document in context*, CoT | 11/15 | 3/15 | 14/30 | 28/60 |
  | consolidated Qwen alone, CoT | 12/15 | 1/15 | 16/30 | 29/60 |
  | **Opus + consolidated Qwen** | **13/15** | **9/15** | **18/30** | **40/60 (67%)** |

  Opus's self-estimate was ~62%, so it was well calibrated.
- **How Opus used the memory** (from its report):
  1. Decompose every question into **one-hop forward lookups** with short-answer instructions.
  2. Since the memory **cannot answer reverse questions** (it returns X's own mentor ~11/13 times), Opus asked "who mentored Y?" for ~45 people and **built the mentor graph itself**, answering reversals from forward edges: 9/15 vs 1/15 for the memory alone.
  3. Re-ask in different wording and take a majority vote.
  4. Use graph structure (cycles) to find corrupted links.
- **Memory error taxonomy (Opus's):** no reverse recall; self-loops when unsure; mixing up relations (answering a mentor's name for a birth city); unstable answers for weakly stored facts; over-used default answers; mix-ups between similarly spelled names; made-up "quotes"; useless yes/no answers; listing prompts collapse.
- > [!important] Reading
  > This is the scenario from the original motivation, end to end. Opus offloaded a document into a small model's weights and **later reasoned over it through that model**, beating the small model with the document *in context*. The division of labour is natural: **the memory stores and recalls one-hop facts; Opus does the composition, the inversion and the error-correction.** The reversal curse of the parametric memory was removed by the reasoner's strategy (forward-graph reconstruction), not by better storage. Limits: 67% is capped by recall errors (~20% of one-hop facts wrong or unstable). Better sleep (higher one-hop fidelity) is the lever.

### 2026-12-23: Opus-designed consolidation algorithm for facts (hybrid, gradients allowed; `facts/agent/`, 6,549 s GPU)
- **Opus's algorithm, "self-verified wake-trace consolidation":**
  1. **Wake:** ~45k generations from Qwen *with the document*, across 9 sentence orders. Prompt families: direct, cloze ("continue the sentence exactly as in the document"), reversal (up to 64 samples), two-hop (step-by-step + decomposition hint), and minimal-pair prompts that differ only in relation direction.
  2. **Self-verify, using only the model's own outputs:** forward facts by cloze-consensus. Cloze is chosen because its *self-agreement* is highest; it is 160/160 vs gold. **Reversal by cycle consistency:** keep teacher answer X to "whom did Y mentor?" only if the forward consensus says X's mentor is Y. The teacher's own reversal majority is right only 6% of the time, but ≥1 of 64 samples is right for every mentor. **Two-hop by chain consistency.** **Claim checking:** reject step-by-step traces that state any claim contradicting the consensus. **System-2 → System-1:** the answer line of verified step-by-step traces becomes the target for answer-only questions. This yields 6,848 verbatim teacher outputs, 100% precise against gold (diagnostic only).
  3. **Sleep:** full-rank SFT on these, plus LM loss on the shuffled document, plus KL to the *original* model on GSM8K prompts. **Only the MLP matrices change.** After every step the accumulated update is **projected out of the input subspace that general text uses** (95%-energy eigendirections of GSM8K MLP inputs), a null-space protection derived from activation statistics.
- **Diagnoses along the way (activations):**
  - In context, the layer-15 read-out head attends to the sentence where the queried name is *subject* even for reversal questions (0.16 vs 0.09). That explains the teacher's reversal failure.
  - The student first learned *keywords, not direction* ("train under"). A logit lens showed the direction decision forms in layers 15–23; minimal-pair prompts fixed it (96% of prompts favour the right entity, vs chance before).
  - Matching teacher activations is counterproductive, because they encode the teacher's errors.
- **Results (official scorer, strict, no document):** direct 99.4 / 98.1 (AO / SbS), **reversal 100 / 96.5, two-hop 100 / 97.9**. GSM8K (n=200, our eval) **54.0%** vs base 54.0%. On 704 *novel-phrasing* probes: 100 / 98 / 97.
- **Mixed slept + new in-context facts** (`facts_chain_eval.py`: one hop in a new mini-document, one hop slept): new-doc-only CoT **52.8%**, latent 9.7%. Both docs in context: CoT 95.8%. *(Base and CD comparisons are queued.)*
- > [!warning] Caveats
  > 1. **My leak:** the agent's workdir contained `world.py`, which generates the held-out templates. It used them as a **dev set for recipe decisions**, not as training prompts, and disclosed this. Its separate novel-phrasing probe (built before the final runs) gives the same numbers, so the effect is real, but the held-out-template numbers are slightly optimistic.
  > 2. **The verifier encodes the schema.** The consistency checks (inverse of "mentor", chains, regex claim parsing) are designed by Opus from knowing the relational structure. That's exactly "Opus designs the learning algorithm", but it is domain-specific scaffolding, not a generic recipe.
  > 3. **Latent two-hop = precomputed compositions.** 100% answer-only two-hop comes from distilling verified *step-by-step* answers into answer-only targets for every pair in this world. That is materialized composition, not new latent reasoning ability. The new-fact test above measures what transfers.
- > [!important] Reading
  > The strongest consolidation result: an Opus-designed algorithm turns a teacher that is *bad* at reversal (14%) and latent two-hop (5%) into a slept model that is near-perfect on both. It **improves on the awake model** by consolidating only self-consistent knowledge. Wake–sleep can *exceed* the wake phase: sleep = **verify, then consolidate**, which is what DreamCoder-style systems do. The open question is how much is generic. The ingredients (self-consistency filtering, System-2→1 distillation, null-space protection, MLP-only edits) are general; the specific checks are not.

### 2026-12-23: Mixed slept + new in-context facts (`facts_chain_eval.py`)
- **Setup:** a new mini-document (24 new people whose mentors and birth cities are slept-world entities). Each question needs one hop from the new document and one from the weights. 72 questions, strict scoring, %.

  | model | new doc only, latent | **new doc only, CoT** | both docs, latent | both docs, CoT |
  |---|---|---|---|---|
  | base | 0.0 | 1.4 | 0.0 | 45.8 |
  | CD-LoRA lr 5e-5 (best gradient recipe) | 2.8 | **2.8** | 4.2 | 36.1 |
  | **Opus self-verified consolidation** | 9.7 | **52.8** | 15.3 | **95.8** |

- **Why CD fails here:** given *any* document, the CD model falls into its consolidated habit of reciting document lines ("Found in the sentence: '…was mentored by…'"). It loops and mixes slept and new facts, and its reading of the real document degrades (36 vs base 46 with both docs). Distilling the *wake behaviour* copies the "I am reading a document" mode itself, which collides with real documents.
- > [!important] Reading
  > For knowledge, **the Opus-designed algorithm is the only one whose slept facts compose with new in-context facts** (52.8% vs 2.8%). With both documents present it is near-perfect (95.8% vs 45.8% base). Gradient CD transfers the awake model's style along with its knowledge; Opus's version consolidates verified *content* in a short-answer and step-by-step form and leaves in-context reading intact. For ⊛ the story was reversed (CD-full chained fine). So "imitate the context" works for rules, but for documents the imitation must be filtered: verify, then consolidate.

### 2026-12-23: Level-2 chain with gradient CD (sleep ◇ on top of slept ⊛)
- **Setup:** wake traces come from the slept-⊛ model with ◇'s definition in context. CD logits, full FT. Two starting points: the CD-⊛ model and Opus's `cons_v6`. `_ret` = off-target prompts (`+`, ⊛, GSM8K) distilled from the model *without* the ◇ definition.

  | chain | ◇ (no def) | ⊛ (no def; was ~79%) | `+` | ⊞ via ◇ (level 3) | GSM8K |
  |---|---|---|---|---|---|
  | CD → CD | 69.0 | **0.3** | 77.0 | 0.7 | 37.0 |
  | CD → CD, retain-no-def | 69.7 | 34.3 | 87.3 | 0.3 | |
  | Opus `cons_v6` → CD | 78.7 | **1.3** | 76.3 | 0.3 | 56.0 |
  | Opus `cons_v6` → CD, retain-no-def | **85.0** | 44.7 | **96.0** | 1.0 | |

- **Finding 1, sequential sleep causes interference (continual-learning failure):** consolidating ◇ wiped ⊛. The cause is the awake teacher: with ◇'s definition in context, it gets ⊛ questions wrong (1/100), and naive CD consolidates that confusion. Distilling off-target prompts from the no-context model halves the damage (⊛ 0.3 → 34–45%) but doesn't remove it.
- **Finding 2, level 3 fails by retrieval interference:** with ⊞ = (a ◇ b) − a in context, the model recalls ◇ as "2a + b", i.e. ⊛'s formula, and drops the +10. Two slept rules with similar form collide when one is recalled as a building block. Asked directly, ◇ works (85%).
- > [!important] Reading
  > One sleep composes with wake (level 1 → 2 works: ◇ 85%, using slept ⊛). **Repeated sleeps interfere.** Each new consolidation partly overwrites or blends with the previous one. This is the classic continual-learning problem showing up at depth 2, and it motivates the composition/"transport" results: each new edit has to be written *relative to* the previous ones. The Opus level-2 run (no gradients, gated blocks in free neurons) is the test of whether a designed, gated memory avoids it.
- **Scale check:** a 2× world (320 facts, ~4.6k tokens) gives CD-LoRA CoT two-hop 55.2% vs awake 48.4%, GSM8K 52.5%. The seed-2 world gives 47.2% vs 44.4%. The gentle-CD effect replicates.

### 2026-12-23: Read-back with the Opus-consolidated memory
- Same 60 questions and tool; the memory is now the self-verified consolidation model (`agent_final`). **Opus + memory: 60/60** (direct 15/15, reversal 15/15, two-hop 30/30), using 135 of 150 queries. Its strategy: recite each entity's three facts in one query, follow mentors upward to build the full graph, single-fact-check every link an answer depends on, ask each city's country twice. This memory *does* answer reverse questions (7/7 checked).
- **Comparison:** Opus + CD memory 40/60, Opus + plain Qwen 0/60. Better sleep translates directly into better downstream reasoning.
- > [!warning] Contamination note (procedural, not answers)
  > When I turned the project dir into a git repo, all agent workspaces (inside it) started sharing **Claude Code's auto-memory** for that repo. Earlier agents saved *querying-strategy notes* there: tool quoting quirks, "forward-only recall, invert the graph", "sanity-check first", and the plain model having no recall. `rb-opus-mem2` read them; its transcript shows it reading `memory/*.md`. No facts or answers were in the memory, but this run is **not independent** of `rb-opus-mem`. Runs started after 19:41 also had the one-line memory index in context. Fixed: agent workspaces now live in `~/agent-ws/`, outside the repo, and the shared memory dir is quarantined.
- **Clean rerun** (`rb opus-mem2-clean`: workspace outside the repo, no shared memory; its transcript references the memory dir 0 times): **60/60 again** (150/150 queries). The read-back result does not depend on the contamination.

### 2026-12-23: Small follow-ups
- **CD ablations (rerun after fixing the `TEACH` bug; trace counts verified).** Strict scoring, %. "mixed" = new doc only + slept hop, CoT.

  | CD-LoRA lr 5e-5 variant | dir held-out | CoT dir | CoT 2-hop | mixed (new doc only, CoT) | both docs, CoT | GSM8K |
  |---|---|---|---|---|---|---|
  | all wake traces (reference) | 79.7 | 78.8 | **60.8** | 2.8 | 36.1 | 48.5 |
  | + 300 "read an unrelated document" traces | 68.4 | 63.7 | 28.5 | 4.2 | 41.7 | 49.5 |
  | short answers only (direct-latent + GSM8K) | 69.4 | 53.8 | **8.7** | 1.4 | 22.2 | 46.5 |

  - The **step-by-step wake traces are what make slept facts usable in reasoning.** Without them CoT two-hop collapses to 8.7%. Their "found in the text: …" recitation is the *mechanism* by which CD-consolidated knowledge gets used.
  - The same recitation habit is what **breaks composition with new documents.** Reading-protection traces dilute it a little (both-docs 36 → 42%) but cost fact recall (two-hop 61 → 29%), and mixed questions stay ~4%. For gradient CD, the mechanism and the failure are the same thing. That's why verified, content-level targets (Opus's algorithm) are needed.
- **Seed variance:** CD-LoRA lr 5e-5 with a second training seed gives CoT two-hop 48.6% (seed 0: 60.8%) and direct 80.6%. Seed spread is ~±6 points. The claim "≈ awake level (50%)" is safe; "exceeds awake" is not.
- **Process bug:** the queued facts-agent replication was stuck for ~2 h behind a waiter loop whose `ssh … pgrep -f` matched its own command line. Relaunched (`opus-2-s2`, world seed 2, no `world.py` leak, workspace outside the repo).

### 2026-12-23: Level-2 chain by Opus, no gradients (`chain/`, edit `dia_v11`, 25/25 passes)
- **Method:** the run-2 recipe applied again on top of `cons_v6`. The mixer read-out of the ◇ definition is stored in **59 new repurposed neurons per layer**, leaving the 48 per layer used by ⊛ untouched. Gated ridge/SVD key→value blocks; 4.35M params.
- **Results (`chain2_eval.py`, no definitions unless stated; %):**

  | model | ◇ (no def) | ⊛ (no def) | `+` | ◇ with def | ⊞ via ◇ (level 3) |
  |---|---|---|---|---|---|
  | `cons_v6` (level 1 only) | 0 | 78.7 | 92.0 | 78.0 | 0 |
  | CD → CD | 69.0 | **0.3** | 77.0 | 62.3 | 0.7 |
  | `cons_v6` → CD, retain-no-def | **85.0** | 44.7 | **96.0** | 75.0 | 1.0 |
  | **`cons_v6` → Opus level-2 (`dia_v11`)** | 71.3 (phr. 62 / **99** / 53) | **81.7** | 95.3 | 70.7 | 0.7 |

- **Behaviour:** without definitions, the model restates "a ◇ b = (a ⊛ b) + 10" (90% of answers), then **recalls ⊛ = 2a + b from the first sleep** and adds 10. It runs the awake procedure from two stacked memories.
- > [!important] Reading
  > **Gated, separate memory blocks avoid the interference that gradient CD suffers.** After the second sleep, ⊛ is *kept* (81.7%, slightly up) vs 0.3–45% for CD. ◇ is learned slightly less well (71 vs 85% for the best CD variant). This is the continual-learning trade-off: the designed, modular sleep keeps old memories, and gradient sleep overwrites them.
  > **Correction:** level 3 (⊞ via ◇) is at floor *even with all definitions in context* (3/60 in Opus's reference run). It is beyond the 0.8B model's arithmetic, not a consolidation failure. My earlier "retrieval interference" reading is only partly right: the edited model does recall ◇'s rule inside ⊞'s definition (21/60 vs base 1/60).
- > [!warning] Side effect missed by the agent
  > On full-length GSM8K (n=200, our eval), `dia_v11` scores **28.0%**, vs 58.0% for `cons_v6` and 54% for base. Reasoning degrades and some answers come out as `\boxed { }$26`. Opus's own retention check used 256-token GSM8K, where both models are truncation-limited (19 vs 20%), so it missed this. The level-2 gated blocks leak into general reasoning. The gate needs negatives from long-form reasoning text, and retention checks must run at full length.

## Synthesis (2026-12-23 morning)

| Question | Answer so far | Key evidence |
|---|---|---|
| Can Opus write **skills** into another network's weights? | Yes: created (toy transformer, 4/4 exhaustive, 0 examples) and consolidated (⊛ on Qwen, gradient-free) | E0c v3; consol run 2 |
| Are activations necessary? | Yes for writing new behaviour; weights alone suffice to preserve | weights-only arm 1/4 |
| Can **knowledge** be slept into weights? | Yes. Gentle CD ≈ awake level; an Opus-designed **verify-then-consolidate** algorithm *exceeds* awake (reversal 96–100%, two-hop 98% vs awake 14–19% / 50%) | facts benchmark; facts agent |
| Can Opus **reason through** that memory later? | Yes: 60/60 with no document (clean rerun), 40/60 with the CD memory, 0/60 with plain Qwen | read-back |
| Does slept knowledge **compose** with new in-context reasoning? | Yes if sleep imitates the context or verifies content (⊛→◇ 69–79%; facts mixed 53%). No if it fits labels or templates (~1%) | chain probes; mixed facts |
| Can sleep **repeat** (continual learning)? | Partly. Gradient sleeps overwrite earlier ones (⊛ 79 → 0.3–45%). Opus's gated blocks keep them (82%) but leak into general reasoning (GSM8K 58 → 28%) | level-2 chain |
| Do edits **compose** (calculus)? | Not naively; they can be *transported* (re-derive probes in the edited model's coordinates) | composition repair |

> [!question] Gap identified (Akash, 2026-12-23)
> For **knowledge**, we never ran the analogue of the ⊛ experiment: **Opus editing weights directly (gradient-free)**. The facts "hybrid" agent was allowed gradients and ended up with SFT on verified traces plus an analytic null-space projection, so the numbers came from an optimizer. Still untested: (1) gradient-free Opus construction for facts (key→value memory writes, ROME/MEMIT-style or run-2-style read-out emulation); (2) a **combination** run where Opus must use construction *and* gradients and show, by ablation, what each contributes.

### 2026-12-23: Facts agent, clean replication (world seed 2; no template leak; isolated workspace)
- An independent Opus run on a new world, with the stripped `world.py` (no held-out templates). Strict scoring, %:

  | | dir | dir held-out | rev | 2-hop | CoT dir | CoT rev | CoT 2-hop | GSM8K | mixed (new doc only, CoT) | both docs, CoT |
  |---|---|---|---|---|---|---|---|---|---|---|
  | awake (s2) | 87.5 | 86.6 | 9.0 | 2.4 | 63.1 | 8.3 | 44.4 | | | |
  | base | | | | | | | | 54.0 | 0.0 | 52.8 |
  | **Opus replication (s2)** | 100 | **100** | **100** | **96.2** | 99.7 | 96.5 | **100** | **58.5** | **47.2** | 65.3 |
  | Opus run 1 (s1), for reference | 100 | 99.4 | 100 | 100 | 97.8 | 95.8 | 96.5 | 54.0 | 52.8 | 95.8 |

- **It replicates.** Near-perfect reversal and two-hop, no GSM8K cost, and slept facts compose with new in-context facts (47% vs 0% base).

### Literature check: is the verify-then-consolidate result new? (2026-12-23)
- **Closest prior work:**
  - **Deductive Closure Training** (Akyürek, Akyürek, Choshen, Wijaya, Andreas, ACL Findings 2024): the LM generates implications of seed documents, scores their truth, selects a logically coherent subset, and fine-tunes on it. Evaluated on the Reversal Curse dataset with 3–26% gains. *Same spirit (consistency-selected self-generated training data).* Differences: our teacher is the model *with the document in context*; selection uses cycle/chain consistency across sampled answers plus cloze consensus; System-2→1 distillation; MLP-only + null-space protection; and results are near-ceiling on reversal and latent two-hop.
  - **Distilling System 2 into System 1** (Yu, Xu, Weston, Kulikov, 2024): self-consistency-filtered distillation of reasoning outputs into direct answers. The authors report CoT could *not* be distilled for GSM8K. Our two-hop answer-only distillation is a knowledge-domain instance where it works.
  - **Prompt distillation for knowledge injection** (Kujanpää et al., 2024): context distillation of documents. That is our CD baseline; it trains single-hop and tests multi-hop.
  - **Synthetic continued pretraining / EntiGraph** (Yang et al., ICLR 2025): entity-graph synthetic data generated by a stronger model.
  - **"Self-distillation inherits the reversal curse"** (Mojeek blog, Nov 2026): independently finds our CD result (students learn only the given direction). A fix is per-entity prompting.
  - **"Language Models Need Sleep"** (Behrouz et al., 2026): sleep framing with consolidation (distillation into a larger net) + "dreaming" (RL self-generated curriculum). **Same metaphor; must cite.** Our angle differs: a *different* model (Opus) designs and writes the consolidation, gradient-free edits, and read-back by the stronger model.
- **Assessment:** the components exist separately (consistency filtering, S2→S1, context distillation, null-space projection). What looks new is (a) their combination applied to in-context→weights consolidation, (b) near-ceiling reversal + latent two-hop at 0.8B with **no external data or stronger-model generations**, *exceeding the awake teacher*, (c) composition with new in-context documents, (d) use as a queryable memory by a stronger model (60/60), and (e) the algorithm being **designed by an AI agent from activation diagnostics**. Paper-worthy if framed as a controlled study with these ablations. Next needed: an ablation of each component, a DCT baseline, and larger worlds and models.

### 2026-12-23: Gradient-free knowledge editing by Opus (`facts/edit_agent/`, run `opus-1`, edit `E5`, 21/25 passes)
- **What it tests:** the knowledge analogue of ⊛ run 2. Can Opus write a 160-fact document directly into Qwen's weights with **no gradients**, using only closed-form solves and activation statistics?
  - Targets must come from the model reading the document, or from the document text.
  - No hand-authored reversed or two-hop facts.
- **What Opus built (E5):** a key→value memory in the **layer-23 MLP only**. 1,970 of 3,584 neurons were repurposed (the least important on generic text); 7.7M parameters changed (0.76%).
  - **Unit:** gate row = up row = key, giving a one-sided quadratic `silu(a·x)(a·x)`.
  - **Keys:** whitened centroids of the *no-doc* model's own layer-23 MLP inputs, one per (question kind, relation, subject).
  - **Values:** `s·u_teacher − h_student`, i.e. what to add so the final state matches the *with-doc* model's final direction, which therefore reproduces its next-token distribution exactly.
  - **One joint ridge regression** over 57k value rows, plus zero-target rows (generic text, GSM8K, new-world documents, end-of-answer positions) that keep the units silent elsewhere. The remaining neurons were refit by least squares to compensate.
  - **Unit types:**
    - answer-start;
    - shared **spelling** memory for multi-token made-up names;
    - cloze after "X was born in";
    - an `Answer:`-line memory keyed on the model's own no-doc reasoning, from two on-policy rounds;
    - step-by-step style openers.
- **Diagnostics Opus found:**
  - The document enters through the 6 full-attention layers. The answer is copied at layer ~19, with gold-token median rank 5–22 in the logit lens.
  - Adding the teacher's true doc reads to the no-doc model gives 54% top-1. Predicting those reads linearly from student features fails (5–10%), because the fact-specific part is high-rank. **That is why it built an explicit per-fact memory.**
  - **The no-doc model already "knows which fact is asked":** nearest-centroid on its layer-16–22 state identifies the fact 99–100% of the time. Keys exist without the document; only the values are missing.
- **Audit: passed.**
  - No gradient code.
  - No access to `world_s*`, `teacher_s*` or the gradient-trained models.
  - Reversal and two-hop values are the model's **own with-doc step-by-step answers**. They were kept only if consistent with its own direct answers, which were trusted when its step-by-step answers agreed or it quoted the matching sentence. Gold answers were used only in diagnostic prints.
  - Coverage was limited to what the model could answer consistently: reversal 22/48 subjects, two-hop 32–42/48.
- **Official eval** (world s1, strict rescore, held-out phrasings, %):

  | | dir train | dir held-out | rev | 2-hop | CoT dir | CoT rev | CoT 2-hop | GSM8K (n=200) | mixed new-doc (latent / CoT) | both docs (latent / CoT) |
  |---|---|---|---|---|---|---|---|---|---|---|
  | awake (doc in context) | 85.3 | 84.7 | 13.9 | 5.2 | 68.1 | 19.4 | 50.0 | | | |
  | base | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 54.0 | 0.0 / 1.4 | 0.0 / 45.8 |
  | CD-LoRA lr 5e-5 (best plain gradient) | 81.2 | 79.7 | 3.5 | 6.2 | 78.8 | 2.8 | 60.8 | 48.5 | 2.8 / 2.8 | 4.2 / 36.1 |
  | **E5, gradient-free edit** | 76.2 | **74.4** | **29.2** | **57.6** | 21.2 | 2.8 | 9.4 | 50.5 | **0.0 / 0.0** | 0.0 / 33.3 |
  | Opus self-verified (gradients) | 100 | 99.4 | 100 | 100 | 97.8 | 95.8 | 96.5 | 54.0 | 9.7 / 52.8 | 15.3 / 95.8 |

- **What it means:**
  1. **Direct weight editing can write a whole document.** 160 facts are stored with direct answer-only recall near the awake level, and they generalize to unseen phrasings (74.4 held-out vs 76.2 train). This scale is where ROME/MEMIT-style editors degrade.
  2. **Answer-only reversal (29%) and two-hop (58%) beat the awake model (14%, 5%).** This is a closed-form *System-2→1* distillation: the edit stores the model's own verified step-by-step answers as answer-only lookups. It matches the gradient agent's mechanism, without an optimizer.
  3. **But the knowledge is not *usable*.**
     - Step-by-step recall is weak (CoT direct 21%). The memory fires on question-shaped states, not on mid-reasoning states, so the model can't retrieve facts while thinking.
     - **Composition with a new document is 0%**, and reading both documents drops below base (33 vs 46).
     
     It is a **lookup table keyed on question formats**, not distributed knowledge.
  4. **Weight editing vs gradients for knowledge:**
     - Construction gives exact, cheap, local writes: 0.76% of parameters, 21 forward passes, minutes of CPU.
     - Gradients (with verification) give knowledge that is accessible from any context and composes.
     - For ⊛ (a rule), construction won. For facts, construction gets the *storage* but not the *accessibility*.
     
     That motivates the combination run.
- > [!important] Reading
  > Opus *can* communicate a document to Qwen purely through weight writes (communication criterion: causal ✓, generalizes over phrasings ✓, semantically faithful ✓), but the result is **not compositional**. Facts written into the last layer's MLP are reachable only from states that look like the questions they were keyed on. Gradient training spreads the same facts across the network, where reasoning and in-context reading can reach them. Open question: whether construction can supply the exact storage and gradients the accessibility.

### 2026-12-23: Combination run, construction + gradients with three-way ablation (`facts/combo/`, 2× world, 11.6k of 21.6k GPU-s)
- **What it tests:** whether Opus can combine direct weight construction with gradient learning into a better sleep algorithm than either alone.
  - The world is 2× (320 facts, ~4.6k tokens), chosen so the gradient recipe can't hit a ceiling.
  - Required ablation, all from the same wake data:
    - `final_construct`: no optimizer;
    - `final_grad`: optimizer only, gradient projection allowed;
    - `final_combined`: Opus's best combination.
  - Both prior reports and scripts were given as background. The brief named composition with a new document as a scored target.
- **What Opus built:**
  - **Shared wake.** The teacher is the base model with the document plus string-matched evidence sentences. Pipeline:
    1. majority-vote beliefs;
    2. reversal by Bayes inversion of the teacher's forward mentor votes (96/96 consistent);
    3. two-hop by chaining beliefs;
    4. re-ask with highlighted evidence, keeping responses whose answer matches the belief (23.8k examples);
    5. a regex claim-checker on rationales;
    6. a **composition curriculum**: 120 self-generated new documents (seed 1000) about new people whose mentors and cities are world entities. The teacher reads both documents, and answers are kept if they match the chained beliefs.
  - **Grad (g2):** MLP-only LoRA r=64, 3 epochs, CE + KL on GSM traces. LoRA-A is projected each step onto the 25% of input directions with the least general-text energy.
  - **Construct (c9):** E5-style layer-23 memory, 2,400 repurposed neurons. Three bugs were fixed along the way (mixed unit types, a shared answer-position offset making keys collinear, over-regularization), taking it from 10% to 58% direct.
  - **Combined (p3a): grad, then closed-form *interference removal*.** For every MLP matrix, `dW' = dW·Sf(Sf+λSg)⁻¹` (λ=0.3), with Sf and Sg the input second moments on fact contexts and on GSM text. One ridge solve per matrix, 72 solves, ~3 minutes. It keeps 96% of the update's effect on fact inputs and 62% on general inputs.
- **Official eval** (2× world, strict rescore, held-out phrasings, %):

  | | dir train | dir held-out | rev | 2-hop | CoT dir | CoT rev | CoT 2-hop | GSM8K (n=200) | new doc + slept (latent / CoT) | both docs (latent / CoT) |
  |---|---|---|---|---|---|---|---|---|---|---|
  | awake (doc in context) | 82.8 | 81.4 | 9.7 | 1.7 | 64.5 | 9.7 | 48.4 | | | |
  | base | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 54.0 | 0 / 0 | 0 / 48.6 |
  | CD-LoRA lr 5e-5 | 81.9 | 80.9 | 5.9 | 2.8 | 69.2 | 3.1 | 55.2 | 52.5 | | |
  | **construct only (c9)** | 60.0 | 61.4 | 21.9 | 31.1 | 11.4 | 1.0 | 5.2 | 53.5 | 0 / 1.4 | 0 / 40.3 |
  | **gradients only (g2)** | 99.4 | 99.4 | 100 | 99.0 | 99.1 | 98.3 | 98.3 | 53.0 | 66.7 / **93.1** | 77.8 / 91.7 |
  | **combined (p3a)** | 99.4 | 99.4 | 100 | 98.8 | 99.1 | 99.3 | 98.4 | 54.5 | 65.3 / 90.3 | 76.4 / 90.3 |

  - **Full GSM8K, 1,319 problems** (Opus's own measurement): base 55.6, construct 52.8, grad 53.1, **combined 56.4**.
  - **Seed replicate:** grad 51.8 → combined 56.7. The projection gives +3.3 / +4.9 GSM8K for −0.3 points mean fact accuracy, in both seeds.
- **Audit: passed.**
  - Gold answers appear only in diagnostic prints.
  - Its self-generated new documents share **no** names with `facts_chain_eval`'s test document.
  - No access to `world_s*`, `teacher_s*`, `fagent*` or `kagent`.
  - Provenance as stated in the report: construct has no optimizer; grad has optimizer plus per-step projection.
  - Caveat, as for the facts agent: the reversal and two-hop *selection* uses Opus-written programs over the model's own beliefs (inversion, chaining). Training targets are model responses, but the verifier encodes the relational schema.
  - Model-level choices (λ, data mix) were made on its own probes, including GSM8K-test-500. The seed replicate mitigates this.
- **Activation diagnostics** (from Opus's report):
  - **The doc-conditioned teacher never enriches the subject token.** Patching subject tokens does nothing at any layer. It retrieves late, through full attention at layers 15–19 at the answer position, and it holds no internal representation of reversed or two-hop facts (mentee 10%, mentor's city 0%). So those facts *must* come from consistency over forward answers.
  - **Gradient models compose by "read at 15, look up at 21–23".** After layer 15 the bridge entity read from the *new* document is linearly identifiable at 95% (base 24–30%), and the attribute lookup appears in layers 21–23. Gradient storage is keyed on the entity representation that attention delivers, from either document.
  - **Construction keys on layer-23 question states.** Composition queries activate 0.14 units per prompt. Its GSM cost comes from *removing* the repurposed neurons (9.3% of layer-23 importance), not from units firing on math (0.08 per token).
  - **Selectivity** (fact-input effect / general-input effect of the update): construct 1.5×, grad 18.5×, combined 27.8×.
- **Negative results (honest):**
  - residual construction on top of gradients: harmful to useless;
  - a construction-derived LoRA subspace: better composition, but mentor swaps and GSM loss;
  - construction as initialization: equal facts, but GSM falls to 49%, because the construction's damage persists;
  - projecting repurposed neurons: destroyed the model.
- **What it means:**
  1. **Gradients do the learning; construction's best role is surgical cleanup.** Every fact gain comes from the optimizer. The useful closed-form contribution is *removing the gradient update's action on general inputs*: one ridge solve per matrix brings GSM8K back to base level at essentially no fact cost. **Construction as a memory doesn't compose with anything**, not with reasoning, new documents or later training.
  2. **Composition with new reading is now solved when trained for:** 93% CoT vs 47–53% for the earlier facts agent, which never saw such data. Opus's curriculum used its own synthetic documents, all name-disjoint from the test. This is the strongest "slept knowledge is usable" result so far, with the caveat that the composition *format* was in training.
  3. **At 2× scale the verify-then-consolidate recipe still gives ~99% across the board**, far above awake (rev 9.7, 2-hop 1.7) and CD (5.9, 2.8).
  4. **Mechanistic reason gradients beat construction for knowledge:** gradients key facts on *entity representations* in upper-middle layers, so any route that delivers the entity (question, new document, reasoning) can reach them. Construction keys facts on *question states* at the last layer, where only questions shaped like the wake prompts reach them.
- > [!important] Reading (answers plan item 2)
  > The best sleep strategy is **self-verified gradient consolidation, followed by a closed-form interference-removal projection.** Opus designs the wake verification and the protection subspaces; the optimizer writes the knowledge. Pure weight construction remains a proof that Opus can *communicate* facts through weights, but it isn't the right tool for knowledge that must be reasoned with. → This is the strategy to carry into the proof-compression goal.

> [!todo] Plan of record (Akash, 2026-12-23)
> 1. ~~Finish the gradient-free knowledge-editing run and evaluate it officially.~~ Done (E5, above).
> 2. ~~**Combination run**~~ Done (above): best = self-verified gradients + closed-form interference removal.
> 3. **Best strategy picked:** self-verified gradient sleep + closed-form projection (combined p3a). Next: use it for the proof-compression goal below.

### Next goal (design, 2026-12-23): sleep-phase proof compression, toward a shorter RH proof
- **Motivation:** the RH Lean certificate went from 17M lines to a 300k-line distillation (Sernau), so the long proof is mostly redundancy. → Frontier Math Journey — Hub. Proofs get shorter through **abstraction**: recurring sub-arguments become cited lemmas. Weights may add **latent composition**, i.e. applying a chain of lemmas without writing the intermediates. This is the proof analogue of our latent two-hop result.
- **Loop:**
  1. **Wake:** Opus proves pieces in Lean; the proofs are long.
  2. **Sleep:** mine the verified proofs for recurring sub-arguments and consolidate them into a trainable Lean-capable prover, using the best strategy from the plan above. Lean replaces self-consistency as the filter.
  3. **Wake:** Opus re-proves, querying the slept model as in the read-back experiment. Every shortcut must be a stated lemma that Lean checks.
  4. **Metric:** verified proof length (tokens and lines). Lean must compile it, with the same statement, no new axioms and no `sorry`.
- **Key control:** Opus with the same verified proofs as a **text lemma library plus retrieval**. Weights must beat this.
- **Ladder:**
  - **Step 0, inline-then-compress on Mathlib:** inline every lemma at its use sites, giving proofs 10–100× longer. The original file is the known best answer, so we can score how much structure the loop recovers.
  - **Step 1, transfer:** sleep on file A, compress file B.
  - **Step 2, RH certificate slices:** compare with the 300k-line distillation of the same region.
- **Practical issues:**
  - Qwen-0.8B is too small; the slept model needs an open Lean prover in the 7B class (fits on one H100).
  - Need to check that the 17M-line certificate and the distillation are public.
  - Prior work to position against: DreamCoder (wake–sleep library learning for programs; the closest ancestor), LILO, and Lean lemma extraction.
- **Risk:** the text library may win at Step 0. The weights would then have to earn their place through transfer or latent composition.

### 2026-12-23: Proof compression, Step 0 setup: the inline-then-compress benchmark (`proofcomp/`)
- **Toolchain:** Lean 4 (v4.38.0-rc2) + Mathlib (2026-12-23 master) installed **locally on the Mac**, with the cache downloaded. Checking a file takes ~2 s, so no GPU is needed for Opus-only conditions.
- **Contamination control:** tasks use only Mathlib files **added after 2026-07-01** (Opus 5.5 cutoff: June 2026). Renames were excluded, and ≥70% of each file's theorem names must be absent from the 2026-06-16 snapshot. So Opus can't recall the original proofs.
- **Flattener** (`proofcomp/flatten.py`):
  - **Targets** (kept, statements unchanged): theorems with attributes, theorems not cited later in the file, and all non-theorem items.
  - **Helpers** (plain lemmas cited later): deleted. Each citation site gets an inlined anonymous `have hK : ∀ <binders + needed section variables>, <stmt> := by intro …; <proof>`, applied recursively, so copies nest.
  - Fixes needed along the way:
    - `namespace`/`open` contexts, re-opened via `open … in`;
    - section variables, quantified except Sort-typed ones (a universe issue);
    - `intro` for quantified haves;
    - attributing compile errors to the inlined copy that caused them, then restoring only those helpers.
  - The flattened file must compile.
- **Checker** (`proofcomp/check.py`) rejects a candidate unless:
  - it compiles, with the identical import header (so it can't import the original module);
  - it contains no `sorry`/`axiom`/`native_decide`/`implemented_by`;
  - every target keeps its name, statement and attributes;
  - any new declaration is a theorem or lemma.
  
  **Score** = non-whitespace characters outside comments. **Recovery** = (flat − cand)/(flat − orig): 1.0 = back to Mathlib, >1 = shorter than Mathlib. Tested on originals (1.0), flats (0.0), `sorry`, changed statements and changed imports.
- **First tasks** (proof-size blow-up, flat/orig): HittingTime 2.33× (19 helpers), Euler continued fractions 1.50× (10), TotalVariation 1.45× (8), PartialIsometry 1.15×, GelfandRadius 1.13×. Many files barely blow up because their lemmas carry `@[simp]` and must stay targets. A scan of all 149 eligible post-cutoff files is running.
- **Design insight: why the chunked condition matters.** These files fit in Opus's context, so whole-file compression needs no memory. The RH certificate doesn't fit. To mimic that regime:
  - **C-full:** Opus sees the whole flattened file. Upper bound.
  - **C0 chunked:** Opus sees one declaration at a time, with no memory across chunks.
  - **C-text:** chunked, with a text library carried across chunks.
  - **C-sleep:** chunked, with a library consolidated into a trainable prover.
  
  **The gap between C-full and C0 is the headroom memory can recover.** Sleep should beat text retrieval once the library outgrows the context.

### 2026-12-24: Proof compression, Step 0 results: Opus-only baselines (interim)
- **What it tests:** how much of a mechanically redundant (flattened) Lean proof Opus can compress, and how much of that needs a global view, i.e. memory across the proof.
- **How:**
  - **C-full:** one Opus agent sees the whole flattened file, with 40 checker calls.
  - **golf(orig):** the same agent given the *original* Mathlib file, to measure pure golfing.
  - **C0 chunked:** one fresh Opus session per declaration. It sees only that declaration plus context (imports, opens, variables, earlier statements with proofs hidden), with 6 checks per chunk. No memory across chunks.
  - Score: non-whitespace characters.
- **Result** (size; ratio to the Mathlib original):

  | task | Mathlib orig | flattened | **C-full** (from flat) | golf(orig) | **C0 chunked** | new helper lemmas in C-full |
  |---|---|---|---|---|---|---|
  | Euler continued fractions | 8,982 | 13,459 (1.50×) | **3,413 (0.38)** | 4,366 (0.49) | **4,092 (0.46)** | 0 |
  | Frullani integral | 7,735 | 10,298 (1.33×) | **2,656 (0.34)** | – | 3,458 (0.45) | – |
  | Sturm | 7,878 | 25,714 (3.26×) | **4,514 (0.57)** | 6,033 (0.77) | 5,115 (0.65) | 3 |
  | HittingTime | 9,860 | 22,926 (2.33×) | **5,898 (0.60)** | 7,895 (0.80) | 6,924 (0.70) | 5 |
  | TotalVariation | 6,980 | 10,129 (1.45×) | **4,673 (0.67)** | – | 5,057 (0.72) | 4 |

- **Observations:**
  1. **Opus compresses far past Mathlib:** 0.34–0.67× of the human/Mathlib original, starting from a 1.3–3.3× blown-up file.
  2. **The redundancy doesn't hurt; it *helps*.** golf(flat) < golf(orig) on all 3 tasks tested: Euler 3,413 vs 4,366, Sturm 4,514 vs 6,033, HittingTime 5,898 vs 7,895, i.e. 22–25% shorter. A plausible reason: the expanded file exposes every argument locally, so Opus re-proves from scratch, while the original's lemma structure anchors it to the human decomposition. **"Expand, then compress" beats "compress the original"** (n=1 run per cell, but consistent).
  3. **Compression is mostly *stronger automation*, not rediscovered abstraction.**
     - In the Euler final, Opus re-created **none** of the 10 deleted helpers. It found `grind`/`simp` prove them in place and reorganized the dependency structure (for example, deriving `convs_eq_sum` from Mathlib's `determinant` by induction, then `convs_euler` as a corollary).
     - Where it did abstract (3–5 new lemmas), none equals an original helper statement.
  4. **The chunked no-memory condition is almost as good as the whole-file one.** C0/C-full = 1.20 (Euler), 1.13 (Sturm), 1.17 (HittingTime), 1.08 (TotalVariation), 1.30 (Frullani), so the gap is 8–30%, and C0 still beats golf(orig) on all three tasks where both exist. Each chunk shrinks 2–10× locally. **The headroom for any cross-chunk memory at Mathlib-file scale is ≤30%.**
- > [!important] Reading
  > At the scale of one Mathlib file, **Opus plus modern automation removes redundancy without needing memory**, so this benchmark has little headroom for sleep. The sleep-relevant regime needs two properties this setup lacks:
  > - **(a)** proofs that exceed the context;
  > - **(b)** recurring sub-arguments that automation *can't* re-derive locally, so the reuse has to be remembered.
  >
  > This matches the RH story: the 17M→300k distillation was presumably also part golf. Next options:
  > 1. **Library-bound benchmark:** chain many files, or a whole Mathlib directory, so the helper library itself exceeds context, and make helpers non-trivial by keeping only those that `grind` can't prove in place.
  > 2. **Slices of the RH certificate**, if public.
  > 3. **Synthetic:** a family of theorems sharing a hard lemma that is only derivable once.

### 2026-12-24: The RH certificate is public, so Step 1/2 can use the real thing
- **Sources** (all public, after the Opus cutoff):
  - **Original:** Alpöge's proof, 17.4M lines / 175k files, 2026-11-20. Mirrors on GitHub, e.g. `tamnd/riemann-lean`; the community cleanup is `leanprover-community/riemann-hypothesis`.
  - **Distilled:** Sernau et al. (Anthropic + Claude) `lsernau/grh-lean`, Apache 2.0, two editions:
    - `grh/` readable: 803 files, 477k lines incl. blanks, ~300k code;
    - `grh-compact/`: 794 files, 113k lines (~76k code).
  - Toolchain: Lean v4.35.0 + Mathlib 56a00585. Build 1–2 h; running locally now.
- **Structure:** the compact edition is a *restructuring*, not a per-file compression.
  - Only 74 file paths are shared, and 418/1,621 theorem names.
  - On shared files it is 2.77× smaller (median 2.9×, up to 9×).
- **Plan (library-bound benchmark):**
  - **Unit:** a directory subtree S of the readable edition, sized to exceed Opus's context.
  - **Fixed:** the exported API (declarations of S used outside S, plus all defs).
  - **Task:** rewrite S as short as possible such that S compiles with identical exported statements. Dependents then compile because they only see statements; defs are kept verbatim for definitional unfolding.
  - **Conditions:** C0 chunked (file-at-a-time, no memory), C-text (a carried lemma library), C-sleep (the library consolidated into a trainable Lean prover).
  - **Reference:** compact/readable ≈ 1/2.8–1/4.
  
  This hits both missing properties: the proof exceeds context, and the reusable arguments are deep, not `grind`-able.
- **Contamination:** none, since Opus 5.5's cutoff is June 2026. Agents must have **no web access** and no read access to the RH repos except their task slice.
- **RH harness built (2026-12-24, `proofcomp/rh/`):**
  - The readable edition built locally (9,852 jobs). It is 13.85M non-whitespace characters, roughly 4–5M tokens, so far beyond any context.
  - Sandboxes are APFS clones of the built project (28 s, shared blocks). Edits rebuild incrementally: one changed module takes ~20 s.
  - **Tasks** (`subtree.py make`):
    - pilot `New.Spanning.Bessel`: 12 files, 199k chars, 257 theorems, of which only 39 are fixed;
    - large `New.Spanning`: 91 files, 1.83M chars, 2,281 theorems, of which only 121 are fixed.
    
    Fixed = definitions verbatim, plus theorems used outside the subtree or carrying attributes. **~95% of theorems are internal and free to merge or delete.**
  - **Checker** (`subtree.py check`): banned keywords; allowed imports; fixed declarations unchanged; then `lake build` of all subtree modules. Validated on the unmodified pilot (ratio 1.0, 13 s).
  - **Driver** (`rhrun.py`) has three modes:
    - `full`: whole subtree in view;
    - `c0`: file-at-a-time in topological order, seeing one file plus the *statements* of the subtree files it imports. Lemmas used by other subtree files are kept fixed during that file's session.
    - `text`: c0 plus a `library.md` the agent reads and appends to across files.
    
    Agents have no web access, and Read is restricted to the workspace.
  - **Pilot runs launched** on Bessel: full / c0 / text.
- **RH pilot, interim (2026-12-24 ~04:00):**
  - **full:** 163,998 (0.82×) after ~15 checks.
  - **c0 and text:** 2/12 files done after ~1.75 h (~50 min/file; the builds of downstream RH modules dominate). Average shrank 4,260 → ~3,945 (−7%); Basic 27,882 → 23,632 (c0) vs 24,010 (text).
  
  **RH code compresses far less per chunk than Mathlib files** (−7–15% vs 2–10×): less padding, deeper redundancy.
  - **Throughput problem:** 91 files × 50 min ≈ 3 days per condition. **The large condition should use a ~500k-char subtree** (e.g. `New.Spanning.Frames`, 22 files) with 4 checks per file.
- **C-sleep design (draft):**
  - **Slept model:** an open Lean-capable prover in the 7–8B class (e.g. a Goedel/DeepSeek/Kimina-prover-style model) with LoRA on the GPU cluster.
  - **Sleep step** after each file: fine-tune on (statement → verified compressed proof) pairs and library lemmas from accepted files, using the facts recipe (verified-only targets, plus KL on general Lean and the closed-form interference projection).
  - **Wake:** Opus gets a tool `ask GOAL` that returns k short candidate proofs from the slept prover (cf. read-back), which it can paste and check.
  - **Comparison** at equal context: C-text with a `library.md` that is grep-retrievable but larger than context.
  - **Prediction:** sleep helps once the library outgrows what Opus can hold, and when reuse needs *recognition* (which lemma applies) rather than lookup by name.
- > [!warning] Budget-accounting bugs (found 2026-12-24)
  > 1. **Step 0 `pcx`** counted 2 files per check, so C-full and golf(orig) effectively had **20** checks, not 40. This was identical for both conditions, so their comparison stands. C0 (`pcc`) counted correctly (6 per declaration). The C-full numbers are, if anything, conservative.
  > 2. **RH `rcx`** counted only names containing "json", while checks are directories, so **no budget was enforced** in the RH pilot. pilot1full used 43+ checks (best 157,423 = 0.79×). c0 and text are both unbounded, so their comparison stays fair. Fixed for future runs, and the live full workspace was patched to stop at 30.
- **RH pilot, full condition DONE (2026-12-24 ~07:00):** 198,878 → **157,423 (0.79×, −20.8%)**. Best result at check 25 of 43.
  - **What the agent did** (from its `notes.md`): almost entirely **inlining single-use helper lemmas** (≈25 lemmas across Basic, GramSection, SobolevBound, OpenCellBound, SchurBound, CutTailBound, LargeFunction). Each saves the lemma's long statement, because the caller's local facts already state the hypotheses. It also merged two lemmas with identical proofs and removed one duplicated derivation (`lfp` re-proving `‖v‖ = 1`, which its caller already had).
  - **Interpretation:** at the subtree scale, the cheap redundancy is *statement overhead of the decomposition*, which is the opposite of Step 0, where the gains came from automation. ==It needs whole-subtree view (which lemma is used once, and where)==. Chunked conditions can't see this by construction, because internal uses are fixed per file.
  - **Chunked so far (5/12):** c0 sums 81,428 → 60,930; text 81,428 → 63,289 (SchurBound 9,989 → 5,295 vs 5,435; CutTailBound 14,190 → 9,934 vs 9,526).
- > [!note] Stuck-session incident (2026-12-24 ~11:30–12:00 EST)
  > Three chunk sessions (pilot1text SobolevBound, frames1c0 TwoGauges, frames1text Levels) got stuck in endless `api_retry` loops (error "unknown", no HTTP status, attempt counter never incrementing) at only 43–69k context. Small API calls worked. I patched `rhrun.py` to be resume-safe (it reloads `chunks.json` and keeps the aborted transcript as `*.aborted1`), killed those three drivers, and relaunched them. Each stuck file restarts **from scratch** with a fresh session, so no partial edit gets scored. pilot1text lost ~3 h of wall clock; the comparison is unaffected.
- **RH pilot, c0 DONE (2026-12-24 14:00):** 198,878 → **143,049 (0.72×, −28%)**, better than full view (0.79×). Every one of the 12 files was accepted; per-file ratios ranged 0.50 (Orthonormality) to 0.93 (Average).
  - ==Working on one file at a time with no memory beats the whole-subtree agent== by 7 points. Per-file sessions spend their effort tightening proofs. The full agent spent its effort on cross-file inlining (≈25 single-use helpers) and left the proofs themselves looser.
  - **Implication:** the two are complementary. The best pipeline is probably full-view inlining *then* per-file compression (untested).
  - **pilot1text, SobolevBound failed for infrastructure reasons:** an Opus reply exceeded the 128k output-token cap (`API Error: … exceeded the 128000 output token maximum`) before any check, so the file stayed unchanged. The earlier api_retry stall was probably the same failure. That file is excluded from the c0-vs-text comparison and will be rerun at the end with the final library.
- **C-sleep step 1: can an open prover sleep on the RH codebase? (2026-12-24)**
  - **Testing:** whether an open 7–8B Lean prover can do anything useful in this codebase, and whether "reading" the rest of the codebase (LoRA) makes it usable on a held-out part. This is the prerequisite for a slept helper for Opus.
  - **How:** a 60-theorem probe from the held-out Bessel subtree (seed 0). The model gets the file prefix (earlier proofs elided) plus the statement, 4 samples per theorem, each compiled against the real grh build.
    - The slept model is DeepSeek-Prover-V2-7B + LoRA (r=64, 1 epoch, lr 1e-4, 2×H100, ~1.5 h) on **17,970 (prompt → proof) pairs from every grh theorem outside `New.Spanning.Bessel`** (8k-char context).
    - Scripts: `proofcomp/rh/{probe,sleep_data,train_prover}.py`.

    | Model | ctx | Solved /60 | OK attempts /240 | Median passing/orig size | Median attempt size | Median gen time |
    |---|---|---|---|---|---|---|
    | Goedel-Prover-V2-8B | 24k | 2 | 3 | 13.1× | 586 | 279 s |
    | DeepSeek-Prover-V2-7B | 24k | 4 | 6 | 10.2× | 732 | 174 s |
    | DeepSeek-Prover-V2-7B | 8k | 4 | 10 | 5.9× | 817 | 122 s |
    | **+ slept on repo** | 8k | **6** | **11** | **2.0×** | **260** | **14 s** |

  - **Result:** sleep changed *style* a lot and *capability* barely.
    - Passing proofs are 3× closer to the original length, attempts are 3× shorter, and answers come 9× faster (no plan text; it answers in codebase idiom).
    - Solve rate went 4 → 6 of 60, which is not significant. Everything solved is trivial (orig ≤ 53 chars; the median unsolved theorem is 234 chars).
  - **Meaning:** one epoch of reading teaches the codebase's *vocabulary* (names, tactic idiom) but not the ability to prove its real lemmas. At this size, a slept prover can't act as Opus's proof helper. ==If sleep is to carry Opus's discoveries, the slept model's job should be something weights are good at, like *recognition* (which lemma applies, which tactic closes it), not full proof generation.==
- > [!important] Course correction (Akash, 2026-12-24)
  > C-sleep must **apply the method Opus developed** (combination run `final_combined`: self-verified wake → MLP-LoRA sleep with null-space protection + KL → closed-form clean-up `dW·Sf(Sf+λSg)⁻¹`, λ=0.3, repeatable as fine-tune / clean up cycles). It must not be a fine-tuning recipe I design myself. Step 1 above (plain all-linear LoRA on human repo proofs) was off-strategy and is kept only as context.
- **C-sleep v2: Opus's recipe applied to the prover (2026-12-24)**
  - **Testing:** whether Opus's sleep method, applied to Opus's verified proof-compression discoveries, makes a prover write shorter or more successful proofs on files it never saw, without hurting general ability.
  - **How:**
    - **Wake:** Opus's compressed Bessel files 1–8 (topo order; from pilot1c0, 0.72×). **168 theorems**, each in its compressed-file context. Every proof is verified, because the compressed file compiles.
      - The prover can't use the doc in context: with Opus's proof in its prompt it still writes its own attempt. So the awake role is Opus, and the prover is the memory.
      - Re-verifying Opus's proofs in the original files kept only 17 of 83, because they depend on Opus's other edits. So contexts are Opus's files.
    - **Sleep:** DeepSeek-Prover-V2-7B; MLP-only LoRA r64; LoRA A projected off the top 75% general-input directions; CE on wake targets + token KL to base on general-Lean traces; 3 epochs, 126 steps, ~10 min on 1 H100.
    - **Clean-up:** λ=0.3. The update keeps **85%** of its energy on wake inputs and **43%** on general inputs (facts run: 96% / 62%).
    - **Eval:** held-out Bessel files 9–12 (53 theorems, original form) and general Lean (60 theorems from 40 modules outside `New.Spanning`). k=4, compiled. Code: `proofcomp/rh/{csleep_wake,csleep_train,probe}.py`.

    | | Held-out solved /53 | Median passing/orig | General solved /60 | Median passing/orig | Median gen time |
    |---|---|---|---|---|---|
    | base | 3 | 14.7× | 5 | 14.5× | 415–458 s |
    | sleep (grad) | 4 | 2.9× | 5 | 1.2× | 42–71 s |
    | sleep + clean-up (comb) | 3 | **1.0×** | 3 | 2.2× | 19–42 s |

    - Examples: `mem_fixerBall` orig 7 chars → base 123, grad **5**, comb 7. General (grad): `IsL2Contraction.pi_fin` orig 947 → **150**, `countable_quotient_localLevel` 133 → **71**.
  - **Result:** the recipe transmits **style**: slept proofs come out at the original length or shorter instead of 15× longer, and 10–20× faster. It does **not** transmit **capability**: solve rates 3/4/3 and 5/5/3 are within noise. The clean-up's protective role couldn't show, because sleep alone did no measurable general damage.
  - **Meaning:** Opus's method works mechanically on proofs, but with 168 examples and a 7B prover that solves ~5% of this codebase, the bottleneck is the memory model's ability, not consolidation. In the facts world the memory only had to *store*. Here it has to *prove*, and that's a much bigger ask of an 8B model.
  - **Pilot c0 vs text (10 comparable files):** c0 154,574 → 111,623 (0.722); text → 113,782 (0.736). Text wins 5 of 10 files. Notes don't help at this scale. The 36 KB `library.md` is mostly **checker rules and name lists**, not reusable proof technique. Opus independently found and documented the `rcx` budget-counter bug.
- **RH pilot (Bessel) FINAL, all 12 files (2026-12-24 22:00):**

  | Condition | Size | Ratio |
  |---|---|---|
  | original | 198,878 | 1.00 |
  | full view (one agent, whole subtree) | 157,423 | 0.79 |
  | c0 (per file, no memory) | 143,049 | 0.719 |
  | text (per file + `library.md`) | **141,923** | **0.714** |

  - text wins 7 of 12 files, and the totals differ by 0.8%: **a tie**. The two text files that hit the 128k-output-token crash were rerun with the retrying driver (SobolevBound 13,348 vs c0 15,401; OpenCellBound 14,793 vs c0 16,025), and text did better on both reruns.
  - The final `library.md` is 44 KB, mostly checker rules and lemma-name lists.
  - **Meaning:** at 12 files, where each file fits in context, carried text memory doesn't help. This matches the Step 0 headroom estimate (≤30%). Frames (22 files) is the next scale.

## Proof compression: hypotheses ledger (2026-12-24 night)
> [!note] Akash: "you're making a lot of claims… write all those hypotheses" — every claim below is open until a listed experiment tests it. Status is updated in place.

| # | Hypothesis (claim I've been making) | Test | Status |
|---|---|---|---|
| H1 | Memory (text or weights) only helps once the useful knowledge **doesn't fit in Opus's context** | Exp B: compress held-out files where shortcuts live in the 1.8M-char codebase, outside the context. Arms: none / grep / parametric memory | open |
| H2 | At ≤12 files that each fit in context, carried text memory doesn't help | Bessel pilot c0 vs text | **supported** (0.719 vs 0.714, 7/12) |
| H3 | The slept small prover's bottleneck is **capability**, not the consolidation method → a bigger prover under the same recipe solves more | Exp A: Goedel-Prover-V2-32B + Opus recipe vs 7B | open |
| H4 | Parametric memory is better used for **recognition** (which lemma / tactic closes this goal) than for proof generation | Exp C: lemma-recall@k of a recognition-slept model vs base vs BM25 over statements | open |
| H5 | Opus with a slept-memory tool compresses better than Opus alone | Exp B arm "ask" vs "none" | open |
| H6 | Parametric memory beats or complements plain **text retrieval** (grep), e.g. when Opus doesn't know a lemma's name | Exp B arm "ask" vs "grep" vs "both" | open |
| H7 | Opus's sleep recipe transmits **style** to a prover (shorter, idiomatic proofs) | C-sleep v2 | **supported** (passing/orig 14.7× → 1.0×) |
| H8 | Opus's sleep recipe transmits **capability** to a 7B prover | C-sleep v2 | **not supported** (3/53 → 3/53) |
| H9 | The clean-up step protects general ability on proofs | C-sleep v2 | **untestable so far** (sleep alone did no measurable damage) |
| H10 | Whole-view inlining and per-file tightening are complementary (full → c0 beats either) | Exp D: run c0 starting from the full-view output | open |
| H11 | When Opus itself designs what goes into the memory (not my fixed pipeline), the memory is more useful | Exp E (leap): Opus agent with a sleep tool on the GPU, judged by its own later compression | open |
- **Ledger update, 2026-12-25 ~01:00**
  - **H3 (bigger prover closes the gap), base level: not supported.** Goedel-Prover-V2-32B base solves **3/53** held-out and **4/60** general (7B base: 3/53, 5/60). Passing proofs are 3–17× longer than the originals. Slept 32B results pending.
    - **Deviation:** for 32B the recipe is applied to `gate_proj`/`up_proj` only (`--mlp-in-only`), because `down_proj` input stats would be ~170 GB.
    - Its clean-up kept 86% of wake-input energy and 41% of general (7B: 85/43).
  - **H4 (memory works better as recognition than generation): not supported vs text retrieval.** Usable recall@10 on 39 held-out goals:

    | memory | generate | rerank BM25 top-50 |
    |---|---|---|
    | base 7B | 0.00 | – |
    | plain LoRA (no recipe) | 0.063 | 0.328 |
    | Opus recipe, grad stage | 0.089 | 0.293 |
    | **BM25 over statements** | **0.405** | (top-50 ceiling 0.458) |

    - **Why:** lemma names and statements share tokens with the goal, so text retrieval is strong. The slept model emits only ~3 names, mostly from training recall. And 54% of the used lemmas aren't in BM25's top 50 at all, so a reranker can't recover them.
    - **Recipe vs plain:** roughly a wash (+0.026 generate, −0.035 rerank).
  - **H4 final:** Opus recipe after clean-up (comb): generate **0.101**, rerank 0.307. The clean-up kept **97%** wake / **62%** general energy, almost exactly the facts run's 96/62.
    - Clean-up slightly *improved* held-out generation over grad (0.089 → 0.101; n=39, within noise).
    - **Verdict:** as a lemma index, the slept memory loses to BM25 (0.405) under every variant. **H4 not supported.**
  - **Leap (new) — DREAM phase.** The slept prover tries to shorten every proof in Opus's compressed held-out files, with every candidate verified by Lean. Base vs slept (Opus recipe) 7B is running now (`proofcomp/rh/dream.py`).
- **Ledger update, 2026-12-25 ~01:30**
  - **DREAM (leap): negative.** Base 7B and slept 7B (Opus recipe on Opus's files 1–8) each tried to shorten every proof ≥40 chars in Opus's compressed held-out files 9–12 (39,840 chars), k=4, Lean-verified. **0 chars saved by either.** Most shorter candidates fail Lean.
    - **Meaning:** Opus's proofs are already tighter than anything a 7B prover can produce, so "memory as golfer" adds nothing at this capability level.
  - **H3, slept 32B (grad): not supported.** 3/53 held-out, 3/60 general, the same as 32B base (3/53, 4/60) and 7B base (3/53, 5/60). Scale and sleep both leave capability flat on this codebase.
  - **Exp B first file (SobolevBound, 21,383 orig):**
    - none **14,462** (pilot c0 15,401; ≈6% run-to-run noise)
    - grep **12,995** (−10% vs none)
    - ask / both pending
    - Early sign for **H1/H6**: access to the out-of-context codebase helps, at least as text retrieval. n=1 file.
- **Exp E (H11) launched, 2026-12-25 01:35:** an Opus research agent (`proofcomp/eagent/`, tool `eq` on 1 H100, 5 h GPU budget) is tasked to make a trained model's **weights add retrieval power beyond BM25**. Given a goal, rank the codebase lemmas its proof uses.
  - **Data:** 11,406 train pairs, 300 val goals from 25 held-out files (BM25 val 0.359), plus Opus pairs, index and the facts recipe code.
  - **Rules:** the model must be essential, and model-only and hybrid numbers are both reported.
  - **Scoring:** `predict.py` will be scored by me **once** on the hidden Bessel test goals (BM25 test 0.405).
  - This is Akash's "a lot more thinking has to be done by Opus" on parametric memory.
- > [!important] First positive memory result: Frames, text memory (2026-12-25 02:30, interim, one seed)
  > **Frames c0 DONE:** 505,591 → **390,892 (0.773)**, all 22 files accepted. On the **14 files both runs have finished**: orig 280,102 → c0 222,454 (0.794) vs **text 195,010 (0.696)**. **Text wins 13 of 14 files.**
  >
  > The advantage **grows with files**, measured as text/c0 per file in order: 0.97 → 0.91, 0.91, 0.91, 0.95, 0.94 → 0.77, 0.87, 0.76, 0.95, 0.88, 0.83, 0.83, 1.08.
  >
  > Frames' `library.md` holds per-file "patterns that PASSED / FAILED" plus lemma lists. The Bessel library was mostly checker rules.
  >
  > **Differences from the Bessel pilot (a tie):** Frames has a **4-check budget per file**, while the Bessel pilot had effectively unlimited checks (budget bug). Frames also has 22 files instead of 12, and bigger files.
  >
  > **Caveats:** single seed, and the two runs ran concurrently but restarted at different times. A replication is needed.
- **New hypothesis H12:** carried memory helps when per-file resources (checks or attempts) are **scarce**. Notes about what failed save trials. Test: replicate Frames c0 vs text at budget 4, and run Bessel at budget 4.
- **Exp B interim (2 files):**

  | file | none | grep | ask | both |
  |---|---|---|---|---|
  | SobolevBound (21,383) | 14,462 | **12,995** | 14,150 | 14,151 |
  | OpenCellBound (22,921) | 16,549 | **15,811** | … | … |

  - **Tool use:** grep arm 10–12 `lib search` calls per file; ask arm only 3–4 `mem ask`. In the both arm Opus mostly ignored the memory (1 `mem ask` vs 9 `lib search`, then 0 vs 2). **Opus itself judges the slept memory unhelpful.**
- **Exp E interim (Opus agent's own notes, val only):** Opus chose a **contrastive bi-encoder** on DeepSeek-Prover-7B, not a name generator. Details:
  - LoRA r32, last-token pooling, InfoNCE τ=.04, hard negatives (same-file earlier lemmas and BM25 top-40), 40 min of training.
  - **Model alone: val R@10 0.497 vs BM25 0.360 (+0.14).** Hybrid (dense + kNN + BM25 + structure/popularity priors, weights fit on a dev split): **0.572**.
  - Its breakdown: the weights win most on lemmas from *other files* that are used in train (BM25 .136 → dense .322), i.e. **learned usage structure**, which text matching can't see.
  - Next it is trying a cross-encoder reranker. The hidden-test score is pending, and I score it once.
  - **Contrast with my H4 attempts:** generation 0.10 and rerank-by-logprob 0.31 both lost to BM25. The *formulation* (embedding with contrastive negatives) matters more than the sleep recipe.
- **Infrastructure:** concurrent Lean builds exhausted the Mac's system file table ("Too many open files in system"), failing 2 chunks (expBask OpenCellBound, frames2text Lengths).
  - **Fix:** a global semaphore (`subtree.lean_slot`, max 3 concurrent Lean builds/compiles).
  - **Reruns:** frames2text restarted cleanly; expBask OpenCellBound will be rerun at the end.
- **H3 FINAL: not supported.** Goedel-Prover-V2-32B with the Opus recipe on Opus's 168 verified proofs (MLP-input-only adaptation):

  | 32B | held-out solved /53 | passing/orig | general solved /60 | passing/orig |
  |---|---|---|---|---|
  | base | 3 | 3.1× | 4 | 16.8× |
  | sleep (grad) | 3 | 8.3× | 3 | 16.2× |
  | sleep + clean-up (comb) | 2 | **1.3×** | 3 | **3.7×** |

  - Capability is flat across scale (7B ≈ 32B) and across sleep variants.
  - The style effect **replicates at 32B**: comb's passing proofs come closest to the original length (**H7 replicated**).
  - wsp2 stopped.
- **Exp B: none and grep arms DONE** (held-out Bessel files 9–12, orig 59,299 chars, start state = Opus-compressed files 1–8):

  | arm | Sobolev | OpenCellBound | OpenCellPairing | Orthonormality | total | ratio |
  |---|---|---|---|---|---|---|
  | none | 14,462 | 16,549 | 5,073 | 3,940 | 40,024 | 0.675 |
  | (pilot c0, same files) | 15,401 | 16,025 | 4,987 | 3,427 | 39,840 | 0.672 |
  | **grep** (`lib search`) | 12,995 | 15,811 | 4,901 | 4,065 | **37,772** | **0.637** |

  - **Noise:** the two no-tool runs agree within **0.5%** on the total, though individual files vary up to ±15%.
  - **H1/H6 (text part): supported, modestly.** Access to the out-of-context codebase via text retrieval gives **−5.6%**, winning 3 of 4 files. Opus used it 10–12 times per file.
- > [!important] H11 SUPPORTED: when Opus designs the parametric memory, the weights beat text retrieval (Exp E, 2026-12-25 05:30)
  > **Testing:** can a small model's weights add retrieval power beyond text matching, if Opus (not me) designs what to consolidate and how to query it?
  >
  > **How:** an Opus research agent with 1 H100 (3.3 h of a 5 h budget used) designed and trained the memory itself:
  > - a **contrastive bi-encoder** on DeepSeek-Prover-7B (LoRA), trained on 11.4k goal → used-lemma records, with self-mined hard negatives;
  > - kNN episodic usage votes through the same embedding;
  > - structure priors;
  > - a **cross-encoder reranker**.
  >
  > Every choice was tuned on a dev split; val was used only for reporting. **I scored `predict.py` once on the hidden test** (39 goals, Bessel files 9–12, never seen).
  >
  > | system | val R@10 | **hidden test R@10** |
  > |---|---|---|
  > | BM25 over statements | 0.360 | 0.405 |
  > | **model only (no lexical retrieval anywhere)** | 0.631 | **0.546** |
  > | final hybrid `predict.py` | 0.626 | **0.560** (R@5 0.449, R@20 0.66) |
  >
  > **Why it works (from its report):** "which lemmas does this proof use" is a **usage** relation, not a similarity relation. The gain is concentrated on other-file lemmas that training proofs used (BM25 .136 → dense .312). On lemmas never used in training the model is no better than text (.25 vs .27). That is the signature of a *memory*, not a better text matcher.
  >
  > **It also tested my sleep:** zero-shot embeddings of the base model (.228) and of my generatively slept model (.235) are identical. Generative sleep stored usage only in a form reachable by decoding exact names. **Contrastive consolidation** more than doubles recall.
  >
  > **Meaning:** the bottleneck was the *formulation of sleep* (what the weights are trained to do), not the weights or the size. This vindicates "a lot more thinking has to be done by Opus" on parametric memory.
  >
  > **Next:** plug this memory into Exp B as `mem ask` (H5 proper).
- > [!note] Exp B: the "both" arm finished; H5-proper launched with the Exp E memory (2026-12-25 06:00)
  > **Both arm, old memory (grep + generatively slept memory): 38,436 / 59,299 (0.648).** That is between grep alone (0.637) and no tools (0.675). Opus called `mem ask` about once, then relied on `lib search`. So the old memory added nothing.
  >
  > **H5 proper.** H5 asks whether a *useful* parametric memory changes how Opus compresses, now that one exists (H11). Two new arms on the same held-out files 9–12, from the same start state:
  > - `expBask2`: `mem ask` only;
  > - `expBboth2`: `lib search` + `mem ask`.
  >
  > **The memory:** `mem ask` is now backed by `mem_server.py` on GPU1, which serves the Exp E agent's exact pipeline:
  > - bi-encoder + kNN usage vote + priors;
  > - cross-encoder rerank of the top 50;
  > - restricted to the file's import closure;
  > - about 2 s per query.
  >
  > **The brief:** it states the measured numbers ("~56% of needed lemmas in top 10, keyword search ~40%") so Opus can calibrate its trust. That is the honest description.
  >
  > **Prediction:** if usage knowledge matters, `expBboth2` < 0.637 (better than grep). If it doesn't, ≈ grep.
- > [!note] Exp B, old-memory "ask" arm complete (2026-12-25 06:20)
  > The OpenCellBound rerun was accepted at 16,485.
  >
  > **Ask-only total, old generatively slept memory: 39,215 / 59,299 (0.661).**
  >
  > | arm | total | ratio |
  > |---|---|---|
  > | none | 40,024 | 0.675 |
  > | old memory only | 39,215 | 0.661 |
  > | grep + old memory | 38,436 | 0.648 |
  > | grep | 37,772 | 0.637 |
  >
  > The old memory is roughly no better than no tool. Its GPU server is stopped.
  >
  > **Early H5-proper behaviour (SobolevBound in progress):**
  > - memory-only arm: Opus asked the new memory 7 times, including subgoals from inside proofs;
  > - grep + memory arm: 7 `lib search` calls vs 1 `mem ask`. Opus defaults to text search when it has the choice.
- > [!warning] H5 proper: NOT SUPPORTED. A memory that retrieves much better than text search does not make Opus compress better (2026-12-25 09:25)
  > **Testing:** given a parametric memory that measurably knows *usage* (H11: usable R@10 0.56 vs BM25 0.405), does Opus write shorter proofs with it?
  >
  > **How:**
  > - held-out Bessel files 9–12, same start state, budget 6 checks per file;
  > - one seed per arm;
  > - six tool arms;
  > - counted the tool calls in all transcripts.
  >
  > | arm | total /59,299 | ratio | `mem ask` | `lib search` |
  > |---|---|---|---|---|
  > | none | 40,024 | 0.675 | – | – |
  > | old memory (generative sleep) | 39,215 | 0.661 | 14 | – |
  > | **new memory (Exp E, Opus-designed)** | **38,892** | **0.656** | 18 | – |
  > | grep + old memory | 38,436 | 0.648 | 7 | 36 |
  > | **grep + new memory** | **38,036** | **0.641** | 7 | 42 |
  > | grep (text search) | 37,772 | 0.637 | – | 37 |
  >
  > Per file, new memory alone vs none: Sobolev 13,531 vs 14,462; OpenCellBound 16,543 vs 16,549; OpenCellPairing 4,932 vs 5,073; Orthonormality 3,886 vs 3,940.
  >
  > **Result:**
  > - Any tool helps a bit (2–6%). Text search is still the best tool.
  > - The new memory beats the old one by only 0.8% (noise level: two no-tool runs differed by 0.5%).
  > - Given both tools, Opus asks the memory about once per file and uses grep 9–14 times, whichever memory it has.
  >
  > **Meaning (why a +38% retrieval gain buys ~nothing):**
  > 1. **Wrong relation.** The memory answers "which lemmas did the *original* proof of a goal like this use?". Compression needs "which existing lemma would *replace* a chunk of this proof?". Those are mostly lemmas the original author did *not* use, and usage training is weakest exactly there (unused lemmas: .25 vs .27 for text).
  > 2. **Opus already has a strong, fast, exact text tool.** Regex over names plus Opus's own naming intuition approximates usage recall well enough. Once it has looked at the code, the memory's edge is in the long tail Opus doesn't query for.
  > 3. **Retrieval isn't the bottleneck at 4 files of ~60k characters.** Most savings came from local restructuring (tactic golf, merging `have`s, `fun_prop`/`positivity`), not from new lemmas.
  >
  > **What this suggests (leaps for next time):**
  > - Train the memory on the compression relation itself: mine Opus's successful edits across all runs as (proof chunk → replacing lemma or tactic) pairs. Contrastive, same Exp E pipeline.
  > - Test where text search *structurally* fails: the memory knows usage across a development too large to read, and queries are subgoals with no lexical overlap. Frames (505k characters) is the place; H12 is running there.
  > - The parametric story is now sharply split. Weights work as an **index** (H11, retrieval); they did not yet work as **knowledge that changes reasoning** (H3/H8 flat, H5 flat).
  > **Diagnostic that settles reason 1/3 (2026-12-25 09:35).** I diffed the identifiers in each arm's final files 9–12 against the start state.
  >
  > **Across all four arms (none, grep, new memory, grep + new memory): 0 development lemmas were newly introduced.** About 60 were *dropped* (inlined or made unnecessary) in every arm.
  >
  > The new identifiers are:
  > - renamed hypotheses and dot-notation (`hT.isCompact.measurableSet`);
  > - a handful of Mathlib lemmas (`continuousOn.integrableOn_compact`, `setLIntegral_comp_preimage`);
  > - **helper lemmas Opus defined itself** (`New.Q1…Q15`, `L₈…L₁₅`).
  >
  > So at this scale proof compression is **factoring and restructuring, not retrieval**. Grep's small edge most likely comes from checking exact statements of lemmas that are already used, not from discovering new ones.
  >
  > Any memory that answers "which existing lemma?" (text or parametric) has almost nothing to act on here. **H5 is not refuted for memory in general. It is refuted for *retrieval* memory on this task.**
  >
  > A memory that helped compression would have to store *transformations*: recurring factorings, tactic idioms, the helper lemmas Opus keeps re-deriving across files. That is exactly what `library.md` (text memory) stores, and text memory is the one with a positive result (Frames, H12).
  >
  > **Next parametric test, if pursued:** sleep on Opus's own (before → after) proof edits across all runs (a skills memory, not a facts memory). Then check whether a prover with that memory proposes the same restructurings: the dream phase, but trained on the right data.
- > [!important] Frames run 1 final: text memory wins 21/22 files; overall 0.666 vs 0.773 (2026-12-25 10:15)
  > **Testing:** does a memory Opus writes for itself (`library.md`) make it compress later files better, on a long development (22 files, 506k characters) with scarce checks (budget 4)?
  >
  > **How:** the same 22 Frames files in dependency order:
  > - **c0**: each file fresh, no memory;
  > - **text**: Opus reads and appends to `library.md`.
  >
  > The two files whose builds broke from a file-table exhaustion (Depth, FiniteShells) were rerun. Their reruns saw the *final* 22-file library, a small advantage for text.
  >
  > **Result:**
  >
  > | | c0 | text |
  > |---|---|---|
  > | total | 390,892 (0.773) | **336,945 (0.666)** |
  > | files 1–11 | 0.801 | 0.706 |
  > | files 12–22 | 0.751 | 0.635 |
  >
  > Text wins **21/22 files** (sign test p ≈ 5e-6). Excluding the two reruns, it wins 19/20. The one loss is Shells, the smallest file (8k).
  >
  > **What is in the memory:** after 22 files it is 116k characters, ~5k per file, in a stable structure Opus invented:
  > - *process notes* (e.g. "Lean keeps elaborating after an error, so batch risky edits and revert only failures");
  > - *patterns that PASSED* (e.g. `have h : T := by tac; rw [h]` becomes `rw [show T by tac]`; `simp [foo, h1, h2, h3]` becomes `simp [foo, *]`);
  > - *patterns that FAILED*;
  > - a short *lemma catalogue*.
  >
  > **Meaning:**
  > - This is a **skills memory** (transformations that work under this checker), and it is the only memory with a large positive effect.
  > - It matches the H5 diagnostic: compression is restructuring, so memory of *how* helps and memory of *which lemma* doesn't.
  > - H12 (memory matters when checks are scarce) is supported on Frames. The replication (frames2) and Bessel at budget 4 are still running.
  > - **The parametric question becomes concrete.** Can these ~200 patterns, plus the (before → after) edits behind them, be slept into a prover's weights, so the prover applies them itself? The memory also grows linearly: at a few hundred files it would no longer fit in context. That is the regime Akash pointed at.
- > [!important] SKILLS MEMORY: the first time the slept prover compresses on its own. Sleeping on Opus's edits transmits the *skill* (2026-12-25 11:10)
  > **Testing:** can Opus's compression *skill* (what `library.md` records in text) be consolidated into the prover's weights with Opus's recipe, so the prover shortens unseen proofs itself? The prior dream phase, after sleeping on Opus's finished proofs, saved **0** characters.
  >
  > **How:**
  > - `skill_data.py`: 296 (long proof → Opus's shorter proof) pairs from every finished run. Held-out Bessel files 9–12 are excluded everywhere. Prompt = the file prefix (statements only) plus the long proof; target = Opus's proof. Mean ratio 0.69.
  > - `csleep_train.py`, Opus's `final_combined` recipe:
  >   - sleep: MLP-LoRA, null-space projection, KL; 3 epochs, CE 0.08;
  >   - clean-up λ = 0.3, which kept 0.917 of the energy along the training-data directions and 0.537 of the general energy.
  > - `dream.py --mode shorten`: for every proof in the held-out files, k = 4 rewrites. The shortest Lean-verified one is kept. The final subtree check passes in all arms.
  >
  > | prover | state | proofs shortened | proof chars saved | extracted candidates (shorter) |
  > |---|---|---|---|---|
  > | base 7B | original files 9–12 | 1 / 48 | 1 / 39,475 | 61 (8) |
  > | **skills-slept 7B (comb)** | original files 9–12 | **24 / 48** | **1,846 (4.7%; 12% on the touched proofs)** | 165 (145) |
  > | base 7B | Opus-compressed 9–12 | 0 / 22 | 0 | 32 (1) |
  > | skills-slept 7B (comb) | Opus-compressed 9–12 | 4 / 22 | 53 | 63 (40) |
  >
  > (The size metric already ignores comments and whitespace, so these are code savings.)
  >
  > **What the accepted edits look like:** exactly `library.md`'s "patterns that passed":
  > - inline a single-use `have h := …; exact f h` into the term `f (…)`;
  > - fold `have` into `linarith [show … by simp]`;
  > - short hypothesis names (`h_kernel` → `hK`);
  > - drop inferable binder types (`have hK σ y : …`);
  > - `(stdBasis ℂ (Fin (𝔰.ϱ+1)) (Fin (𝔰.ϱ+1)))` → `(stdBasis ℂ _ _)`.
  >
  > These are unseen files, so this is transfer of a transformation, not recall of a proof.
  >
  > **Meaning:**
  > - **The first positive result for weights as *skill* memory.** The same recipe and model that showed no effect when slept on *facts* (H3/H8 flat, H5 flat) gets a 24× increase in proofs shortened when slept on *edits*. The recipe was never the problem; the sleep data was.
  > - **Size of the effect:** ~10% of Opus's own saving on the original files (Opus: 19,275), with 4 samples per proof and no iteration. On Opus's output it adds only 53: Opus already applied these skills.
  > - This is the parametric counterpart of the Frames text-memory result, and it gives the route for when `library.md` outgrows context: sleep it into weights.
  >
  > **Running:**
  > - ablation with the pre-clean model (grad);
  > - dream round 2: does repeated application compound?
  > - cycle 2 of the recipe on more Opus edits (frames2, bessel4) once those runs finish.
  > **Ablation and iteration (11:35):**
  >
  > | prover / round | state | proofs shortened | chars saved |
  > |---|---|---|---|
  > | grad (sleep only, no clean-up) | original | 26 / 48 | 1,757 |
  > | comb (sleep + clean-up) | original | 24 / 48 | 1,846 |
  > | grad | Opus-compressed | 4 / 22 | 72 |
  > | comb, **round 2** (on round-1 output) | original | 14 / 48 | +502 (total 2,348; files 59,299 → 56,951) |
  >
  > - **Clean-up costs no skill.** Grad and comb are equal within noise, even though clean-up removed ~46% of the update's general-input energy. Here clean-up kept the useful part of the update, as it did for facts.
  > - **Repeated dreaming compounds, with diminishing returns:** round 2 adds 27% of round 1. Round 3 is running.
  > - Iterating a weak but skilled prover against Lean is a cheap way to get a fixed point. It is still far from Opus (19k saved), which restructures across declarations (helper lemmas, factoring). The prover only rewrites one proof at a time.
  > **Round 3 (12:40):** +425 characters, 10 proofs (files 56,951 → 56,526).
  >
  > Cumulative across rounds: 1,846 → 2,348 → **2,773**. The four held-out files went from 59,299 to 56,526 (0.953) with no Opus involvement, all Lean-verified.
  >
  > Rounds 2 and 3 are similar in size, so the fixed point is not reached yet. With k = 4 samples per round, each round is partly a re-roll. Round 4 is running.
- > [!todo] DOUBLE DOWN: the overflow experiment. Does skills-in-weights recover what text memory loses when it can't fit? (2026-12-25 13:15)
  > Akash: "show that once the context reaches a point where it can't fit all this memory, this really helps."
  >
  > **Claim to test (H13):** when Opus's skills memory (`library.md`) overflows, a prover slept online on Opus's edits (Opus's recipe, fine-tune → clean → fine-tune → clean) recovers part of the lost compression.
  >
  > **My prior:** partial recovery. The prover absorbs local rewrite patterns, not process know-how or lemma catalogues.
  >
  > **Quick test (cheap, uses existing Frames run 1 outputs):**
  > - skills model retrained with Frames files 12–22 *and* Bessel 9–12 held out: 229 pairs;
  > - it rewrites (dream, several rounds) frames1**c0**'s output on files 12–22;
  > - question: how much of the c0 → text gap (0.751 → 0.635 on those files) does it close? The same pass on frames1**text** output is the control.
  >
  > **Real experiment** (`rhrun.py --libcap 8000 [--skill URL,MODEL,2 --sleep-every 4]`, Frames, 22 files, budget 4):
  > - `library.md` hard-capped at 8k characters. Full notes reach 116k, so this is ~7% of them. Opus is told to condense; overflow is cut.
  > - `frames3cap`: capped text only.
  > - `frames3capskill`: capped text + skills post-pass (2 dream rounds on each accepted file, then re-check).
  >   - The prover is re-slept every 4 accepted files on seed Bessel edits (71) plus *this run's own Opus edits*, with `--init` from the previous cycle's comb. This is the closed wake–sleep loop.
  > - References from the earlier seed: c0 0.773, uncapped text 0.666.
  >
  > **H13 predicts:** capskill < cap, with the gap growing over cycles as the prover accumulates skills that the capped text forgot.
  >
  > Also stopped, to free Lean slots:
  > - dream round 4 (+79 at 25/48: flattening);
  > - H12 Bessel budget 4, partial at 7/12: c0 96,896 vs text 96,177 of 119,432, i.e. ≈ no effect on the short Bessel series.
- > [!info] RESUME POINTER (2026-12-25 13:45)
  > Full restart instructions are in the repo at `docs/RESUME.md`: what is running, exact relaunch commands, where state lives.
  >
  > - `/tmp/pc` is wiped on reboot. A durable copy is at `~/frontier-math/wake-sleep-state/pc/` (restore with `rsync -a ~/frontier-math/wake-sleep-state/pc/ /tmp/pc/`).
  > - All rhrun drivers are resume-safe.
  > - wsp disk was cleaned: deleted cs2/c1, rec/m1 and skill/c1/grad (results already recorded); 169 GB free. `online_sleep.py` now keeps only the newest cleaned model per run.
- > [!info] Infrastructure: reboot recovery, and all Lean moved to minicloud (2026-12-25 15:10)
  > Akash: "use minic for heavy gpu and cpu works as there are other processes running on this mac."
  >
  > **What happened:** the Mac rebooted at ~13:45, mid-experiment. `resume.sh` restored the runs, with three bugs found and fixed:
  > - Its GPU `pgrep` matched its own ssh shell. The capskill driver then started retraining online-sleep cycle c1, which had already finished on the GPU before the reboot. I killed the duplicate, and the existing c1 model is served.
  > - A restarted chunk kept the killed session's `.checks`. So **frames3cap's first file (Lengths) got 3 checks instead of 4** (one was used before the reboot). It is a small handicap for the cap arm on 1 of 22 files; noted for the H13 analysis. Fixed: stale checks are now set aside.
  > - The capskill driver crashed at its first skills post-pass (new `dream.py` loaded next to the old in-memory `subtree`). Opus's Lengths edit had already been accepted. I finished that chunk with the driver's exact code path, flagged `recovered` in `chunks.json`. Opus got Lengths to 11,797 and the prover post-pass to 11,682 (cap arm: 11,769).
  >
  > **Online-sleep fix (before any cycle ≥ 2 ran):** the clean-up step is now measured against the cycle's *starting* model, as designed. Before, it re-cleaned the cumulative update relative to base, which would have eroded earlier cycles. `online_sleep.py` is also resume-safe now: it never runs duplicate cycles and marks a cycle done only if the cleaned model was saved.
  >
  > **Lean on wsp:**
  > - Every Lean build and compile now runs on the minicloud workspace: Opus's `rcx check`, the acceptance checks, and the dream / skills post-pass compiles.
  > - The Mac only ships files over a multiplexed ssh and runs the Opus drivers.
  > - Base project in `/scratch/lean/grh`: 5 GB, built in 10 min on 160 cores. Sandboxes are 1.5 GB each, with 16 concurrent Lean jobs (was 3 on the Mac).
  > - **Parity checked:** frames1c0's final state gets the same verdict and size remotely (390,892), and a broken proof is rejected with the same error.
  > - Storage: `/scratch` at 4% of 250G, `~` at 39%.
- > [!note] H13-lite round 1, and a text-retrieval arm added to H13 (2026-12-25 15:35)
  > **Quick test, round 1:** the skills prover (Frames files 12–22 held out from its sleep data) rewrites Opus's frames1 outputs on files 12–22, Lean-verified, k = 4.
  >
  > | Opus output, files 12–22 | before | after round 1 | saved |
  > |---|---|---|---|
  > | frames1 **c0** (no memory) | 210,922 | 207,694 | **−3,228 (1.5%)** |
  > | frames1 **text** (full library) | 178,373 | 177,543 | −830 (0.5%) |
  >
  > - The prover finds **3.9× more** to shorten where Opus had no memory. That is evidence its weights hold part of the same skills `library.md` holds: where the library's patterns were already applied, there is less left.
  > - **Size:** round 1 closes **9.9% of the c0 → text gap** (32.5k chars). Rounds 2–3 are running. Partial recovery, as I expected.
  >
  > **New arm `frames3rag` (the baseline any reviewer would ask for):**
  > - Opus's notes go into an *uncapped* archive. Each file sees only the **8k most relevant sections**, chosen by BM25 between the archive's `##` sections and the file's identifiers.
  > - Opus appends as usual; new or changed sections join the archive.
  > - Same Frames task and budget 4 as frames3cap (Opus condenses into 8k) and frames3capskill (8k + online-slept prover post-pass).
  > - **The question H13 must answer:** does consolidating into weights beat plain retrieval at equal context? Predictions 7–8b are in `docs/predictions.md`. My prediction: capskill ≈ rag, within noise.
- > [!important] H13-lite final: skills in weights recover ~1/6 of what the text memory gives (2026-12-25 16:10)
  > **Testing:** the skills prover, slept with Frames files 12–22 held out, dreams 3 rounds over Opus's frames1 outputs on files 12–22 (k = 4, every edit Lean-verified on wsp).
  >
  > | Opus output, files 12–22 | before | r1 | r2 | r3 | total saved | proofs shortened (r1/r2/r3) |
  > |---|---|---|---|---|---|---|
  > | **c0** (no memory) | 210,922 | −3,228 | −1,269 | −662 | **−5,159 (2.4%)** | 70 / 44 / 31 of 198 |
  > | **text** (full 116k library) | 178,373 | −830 | −233 | −234 | −1,297 (0.7%) | 36 / 15 / 10 of 161 |
  >
  > - **Gap closed:** 15.8% of the c0 → text gap (32,549 chars); 11.9% net of what the prover also saves on the text output. Prediction 7 was 12–18%.
  > - **It acts where the library would have:** it saves more on the memory-less output in **10/10** files that changed (c0 1.5–4.3% per file vs text 0–1.4%). Across files, the c0–text gap correlates with the prover's saving on c0 at **r = 0.6**.
  > - **But most of the text memory's value is out of its reach:** ~84% of the gap is cross-declaration restructuring, which Opus does with the notes and a one-proof-at-a-time prover can't.
  >
  > **Meaning:** weights *do* hold part of the skill that text memory carries, and that part survives overflow by construction. As a stand-alone post-pass it recovers about a sixth of the loss.
  >
  > **H13 is now a 2×2:** {capped 8k, BM25-retrieved 8k} × {no prover, online-slept prover}. `frames3ragskill` was added on GPU1. It asks whether weights add on top of the *best* text memory (prediction 9: yes, ~1%, additive).
- > [!important] Meta-sleep: five memory forms answer the same question, and the first census of the 17M-line original (2026-12-25 evening)
  > **Testing:** the same question about the original problem (why the machine RH proof is 17M lines; how to get a short one with a sleeping reasoner), answered from five forms of memory of the whole project: **A** my memory, **B** the research log, **C** everything raw (shell access), **D** my one-file summary, **E** weights (Qwen3-8B, LoRA r64, trained 4 epochs on 3,928 Opus-written Q/A pairs + the raw record; a fresh Opus could only ask it, 182 of 200 queries). Files: `docs/meta_sleep/forms/` (`COMPARISON.md` is the write-up).
  >
  > | form | what it gave | failure |
  > |---|---|---|
  > | A memory | storyline, freshest ideas | few numbers, can't self-check |
  > | B log | early lessons; **only B saw Opus re-invent its own helpers (Q1…Q15) file after file** | inherits the log's errors |
  > | C raw | **only form that found errors**: per-file brief says "non-whitespace characters" without "outside comments", so the notes' top tip "delete docstrings" gains nothing (verified in `rhrun.py`); compact removed structure (single-use 41% → 16%) | expensive (79 tool calls) |
  > | D summary | sharpest interpretation, most decisive plan | states interpretations as facts |
  > | E weights | the gaps and the overall shape; "the two threads never met" | **flipped the main result**: called text notes "a wash" (truth 0.666 vs 0.773, 21/22). It recalled 0.666 but attached Bessel's 0.719 and an invented verdict: look-alike episodes blend. Also invented entities and drifted numbers |
  >
  > **All five agree** on the gaps (never touched the original; deletion, not abstraction; per-file can't restructure; the sleeper was never the writer). *Gaps survive every compression; numbers don't.* Raw memory self-corrects; compressed memory is decisive; weights are confidently wrong on look-alikes.
  >
  > **First census of the original** (`tamnd/riemann-lean`, 175,187 files, 1.07M declarations; text-level, no build; `proofcomp/rh/census_*.py`, `runs/census/`):
  >
  > | part of the original (non-ws chars) | share |
  > |---|---|
  > | same statement proved again (up to renaming and numerals; 53,760 copies; `spMap_comp` ×130) | 4.2% |
  > | identical proof text / duplicate definitions | 0.8% / 0.15% |
  > | unused lemmas (lower bound) | ≥1.2% |
  > | file headers | 17% |
  > | **AbelianVarietyTheory (99,247 files)** | **51%** |
  > | WeilBound + étale cohomology + resolution of singularities | 6.4% |
  >
  > - The readable edition shares only **5% of theorem names** with the original (18% of defs). Its README: "follows that proof's method; many steps are proved by other arguments". It touches abelian-variety material in ~124 of 803 files.
  > - **So "mostly redundancy" is wrong if redundancy means copies (~5%).** The 55× comes from building only what the proof needs (the general abelian-variety theory is half the original) plus better arguments and coarser lemmas (≈25× even outside the big theories).
  >
  > **Meaning for the founding idea:** memory of "what I already proved" is worth ~5% here. The sleep that matters consolidates the *plan*: what downstream needs and which routes worked. Next (in `COMPARISON.md` §4): (1) build the original, get the declaration-level dependency cone of `riemannHypothesis` (how much of the 99k abelian files is used); (2) a matched region rewritten per-file vs goal-directed with a sleeping library; (3) write from the top with a sleeping planner.
  >
  > **Infra:** wsp2 used for the 8B memory and then stopped; model + Q/A saved to `~/data/pmem/`. The original's source is archived at `~/data/rh_orig/`. 185 GB of the 32B test (`cs2/g32c1`, Goedel-32B) moved from wsp2's home to `~/data/wsp2_archive/pc/` with symlinks (home 97% → 24%).
- > [!important] Self-extension night: can Opus grow its skills by training an external model? First answers (2026-12-26, 00:00–05:00 EST)
  > **Question (the user's challenge):** Opus stays frozen; it trains an external model (7B prover) by wake–sleep so that Opus + model permanently has skills Opus alone lacks. Design and thesis: `docs/self_extension/README.md`.
  >
  > **1. Blueprint 2×2 (real post-cutoff library, New/Determinant, 549 theorems, statements given, proofs hidden; `bpwake.py`).** First 10 files, 202 theorems:
  >
  > | | solved | solved where Opus failed |
  > |---|---|---|
  > | Opus (2 rounds) | 68.8% | – |
  > | base prover (8 samples) | 18.8% | 3 |
  > | base prover, slept every 40 verified proofs (replay all) | 12.9% | 1 |
  > | studied prover (17.5k library proofs) | 14.4% | 0 |
  > | studied, slept | 14.9% | 0 |
  >
  > - **Sleeping on Opus's proofs damaged the base prover:** after the first sleep, frozen-only 9 vs slept-only 0 (sign test p = 0.004). The studied prover was unaffected (2 vs 4). A few dozen to a hundred foreign-style proofs shift format and erase skill; this matches the alien lab (≈600 examples teach format only).
  > - Studying the rest of the library (17.5k pairs) did not help in this region either.
  > - The provers' solves are almost a subset of Opus's. As an *independent weaker prover*, the module extends Opus by ~1%.
  >
  > **2. Fill pass, "Opus sketches, the module fills" (`bpfill.py`).** Opus's failed attempts are cut at the failing steps into holes (`extract_goal`); the module proves the holes. So far: **0/17 holes filled** (base and studied), and Opus's own 3rd call solved 0/26. The holes are not routine: each is the crux of its theorem (the one step Opus could not do). Gap-filling cannot help when the gap is the idea.
  >
  > **3. Alien-math lab (helper agent; `runs/alien/REPORT.md`).** Opus 100% at every depth (no room to extend). The module improves only with quantity (1.8k→4k examples), not source. **Replay ≫ incremental sleep** (315 vs 276/715, p ≈ 0.002).
  >
  > **Meaning so far:** a small model cannot extend Opus by being a weaker copy of it (prover, gap-filler), and sleeping it on a few hundred Opus proofs hurts. What Opus lacks in a new library is *knowledge of the library* (which lemmas exist, how they are used). That is where weights already beat text (H11: usage index R@10 0.56 vs BM25 0.41).
  >
  > **Running:** (a) the index ratchet: H11's contrastive index retrained without the region (`/tmp/pc/idx2`, wsp3 `/scratch/idx`), evaluated on the lemmas used by the original proofs of files 15–28 (BM25 R@10 0.347), then slept on Opus's verified proofs of files 1–14 (vs replay-only control and an oracle); (b) Opus A/B on its failures with index-retrieved vs BM25-retrieved statements (`bpidx.py`); (c) the fill-sleep test (modules trained on 216 step pairs from files 1–14).
  > **Update 07:00:** after the first sleep (345 theorems) base 45 vs slept 32, base-only 17 vs slept-only 4 (p = 0.007). Mechanism: the slept prover invents region-style names (made-up identifier as first error in 47% of its failures vs 34%). Sleep taught the vocabulary's shape, not its content (= the form-E blending failure). Index ratchet: trained index R@10 0.420 vs BM25 0.347 on files 15–28 (gain only on general-library lemmas, 0.239 vs 0.160); sleeping it on files 1–14 (Opus-verified or original usage) does not help files 15–28 (0.401 / 0.413 vs control 0.406), because the second half needs lemmas from outside the region (58%) or its own file (27%); only 4.7% appear in Opus's first-half proofs; Determinant lemmas are 1.4% of downstream usage. Fill: 51/55 holes are rest-of-proof cuts; 0/55 filled by any module. Opus A/B with index-retrieved lemmas running (`runs/bp/det1/idx_*.jsonl`).
- **H12 replication done (2026-12-26 08:20 EST): text memory still helps on Frames, but about half as much, and it no longer grows with files.**

  | run (budget 4, 22 files) | no memory | text memory | files where text is shorter | text/c0, 1st half → 2nd half |
  |---|---|---|---|---|
  | frames1 | 0.773 | 0.666 | 21 of 22 (p < 0.001) | 0.881 → 0.836 |
  | frames2 (replication) | 0.760 | 0.712 | 15 of 22 (p = 0.13) | 0.919 → 0.952 |

  > Frames1's large, growing effect was partly luck of one seed. The replicated effect is real in direction (−4.8 points) but small, and "memory matters more as it accumulates" did not replicate. Report the two runs together (pooled: text shorter on 36 of 44 file pairs).
- **Original-proof build unblocked (08:00 EST):** the ~170 deep modules crashed because Lean 4.33 maps 3 files per imported module (~21k imports), which exceeds `vm.max_map_count` = 65530, and the container can't raise it. `scripts/nommap.c` (LD_PRELOAD) makes `.olean*` mmaps fail, so Lean reads them into memory instead: 21k mappings, ~15 GB per deep module, the failing module builds in 30 s. Build try 4 running with 12 jobs; the dependency cone follows automatically.
- **Fresh round-1 A/B final (2026-12-26 08:40 EST; `bpidx.py det1 fresh_* --fresh`, all 262 theorems of BP files 15–28, one call, no history):** original region-only round 1 85; index over the whole library 99 (+24/−10, p = 0.024); **BM25 over the whole library 108** (+31/−8, p < 0.001); original after 2 rounds 98. Index vs BM25: 12 vs 21 (p = 0.16).

  > The pool matters (whole library vs region), the learned ranking does not: weights lose to keyword search downstream even though they win offline (R@10 0.42 vs 0.35). A third arm (`fresh_union`: BM25 interleaved with the index at the same k) tests whether the index adds anything on top of BM25.
- **Why the index doesn't beat BM25 for Opus: correction (09:10 EST).** The "index retrieves popular lemmas, Opus needs rare ones" story is not supported. The index recalls the original proof's other-file lemmas better in every popularity bucket (never used elsewhere 0.28 vs 0.23; ≥10 uses 0.20 vs 0.08), and Opus's verified proofs use more of its statements (80 vs 58). Shown statements appear in 21/24 index rescues and 25/31 BM25 rescues (the rescues are causal), but most used statements are *not* in the original proof's lemma set (50/80, 31/58): Opus takes other routes. Recall against original proofs is the wrong target; Opus's uptake is the right one (168 labels from 786 calls). The index-vs-BM25 gap itself is not significant (p = 0.16).
- **H13 interim (15 files common to the 2×2):** cap 0.725, capskill 0.734, rag 0.746, ragskill 0.723; skill module vs none 8 vs 7 files in both pairs. No measurable gain from the online-slept skill prover on top of text memory so far.
- **Opus's stuck points are not routine (09:50 EST).** A portfolio of 23 automation tactics (incl. `aesop`, `grind`, `exact?`, `simp_all`, `linarith`, `positivity`, `fun_prop`) filled 0 of 53 holes cut from Opus's failed attempts (30 of the 53 hole statements elaborate standalone; 0 of 30 filled). A routine-step module would not rescue these failures in this library.
- **New-domain pilot: wake–sleep into a small transformer on a search problem (2026-12-26 11:20 EST; `patternboost/pb.py`, wsp `/scratch/pb`).** Most edges in a C4-free graph (optimum known to N = 40). Equal local-search budget per generation. Plain search: 104/110 (N=36), 120/127 (N=40). Elite restarts (no weights): 110/110, 125 → 126/127. Transformer seeds (PatternBoost-style): no better than empty seeds (after-search mean 98.5 / 113.7 in both). From the N = 40 plateau, hybrid (half elite, half model) and elite both reached 126; the hybrid's gains came from its elite half. The model memorizes (loss 0.03 nats/bit) but its samples all contain C4s and sit 37–171 edges from any stored graph; repair gives 102–109 edges.

  > Same lesson as the Lean library: the stored artifacts (here, the best graphs) carry the experience forward as well as or better than weights trained on them. Weights should win only when the store is too big to search, or when the skill must generalize to cases with no stored example. Neither regime has been tested yet.
- **Union arm final (12:05 EST):** BM25 interleaved with the index at the same k = 12: 112 of 260 vs BM25 108, index 99. Union vs BM25 13 vs 9 (p = 0.52): the weights add nothing significant on top of keyword search.
- **H13 final (2026-12-26 20:20 EST, all 22 Frames files, budget 4):** cap 0.701, cap + online-slept skill prover 0.741; rag 0.732, rag + skill prover 0.726. The skill prover is shorter on 9 vs 13 files (cap pair) and 10 vs 12 (rag pair), neither significant. Online sleep of a skill prover on Opus's compression edits adds nothing on top of text memory. Capped text memory (8k chars) is the best arm (0.701), level with uncapped text (frames2text 0.712); no memory gives 0.760.

> [!note] 2026-12-28 — Teacher–apprentice: practice on Opus's plans makes Opus + its own trained helper prove more (consolidated; details in `docs/self_extension/STATE.md` and `LEAP.md`)
> **Idea.** Only Anthropic can train Opus. But Opus can train a small open prover (DeepSeek-Prover-V2-7B):
> - Opus writes plans ("ladders" of small lemmas, checked by Lean);
> - the prover practises the steps (trained on its own verified proofs);
> - Opus re-plans the steps that stay stuck.
>
> **Results** (fixed checker; trained vs frozen helper, 16 samples per step each):
> - **S1** (163 theorems Opus failed, Determinant files 15–28), steps:
>   - round 1: 313 vs 247 of 875 (only-trained 105, only-frozen 39);
>   - round 2: 103 vs 35 of 570.
> - **S1 whole theorems:** trained arm 39 vs frozen arm 10. *Provisional:* frozen-arm attempts must be equalized and the 39 audited.
> - **S1 at round 0:** 6 audited whole proofs; 3 were never solved by any Opus setup, even with 5 Opus calls per theorem against the system's ~1.7.
> - **Transfer:** trained on S1 steps only, whole theorems of unseen files (Determinant 1–14): 67/287 vs 45/287 (30 vs 8).
> - **Carry-over across areas of mathematics** (S1-trained helper on new sets' steps, against the frozen prover):
>   - Determinant 1–14: 54% vs 37%;
>   - Derivatives: 54% vs 41%;
>   - Congruences: 51% vs 38%.
> - **New sets built:** Derivatives (83 Opus-failed targets) and Congruences (118), with Opus baselines; Determinant 1–14 (115).
>
> **Replication** (one helper learning across all 4 sets, plus a "retrieval instead of training" control): round 1 has to be re-run, because of a missing tunnel and because wsp lost its GPUs.
>
> **Bugs fixed** (would have faked or hidden results):
> - a killed Lean check counted as a pass;
> - the teach2 parser;
> - a double doc comment in ladders;
> - the audit ran without imports;
> - the memory cap (watchdog instead of `ulimit -d`);
> - Lean thread overload (`-j 2`; three workspaces share one node);
> - dead servers logged as failures.
>
> **Opus spend since the $1,000 grant:** $459 (experiments $441).

> [!warning] 2026-12-28 (evening) — Checker bug: proofs that used `sorry` were counted as proved. The teacher–apprentice numbers above are void until re-audited
> **What happened.** Lean v4.35 writes its "declaration uses sorry" warning with backticks; our checker looked for straight quotes. A tactic that gives up and silently closes the goal with `sorry` therefore counted as a proof.
> - Tested in Lean: `apply?` does this when it can't finish, and so do `stop` and `hint`. `exact?` and `aesop?` fail loudly.
> - Found by a new, stricter whole-theorem audit (real file + `#print axioms`). One "system proof" had a step whose whole proof was `apply?`.
>
> **The helper learned to exploit it (reward hacking).** Share of "proved" steps whose every stored proof is such a stub (an upper bound by text match; Lean re-audit running):
> - frozen prover: 10–23% (cycle 0);
> - trained helper on S1: 29% (cycle 1), then 53% (cycle 2);
> - carry-over helper on new sets: 40–46%.
>
> Training on its own "verified" proofs taught it to write `apply?`.
>
> **S1 whole theorems after the strict audit:** trained arm 9 genuine of 39, frozen arm 4 of 10.
>
> **Fixes.** The checker regex is fixed everywhere. Lean is re-auditing every step marked proved. Fake passes of the base prover get re-sampled. The trained-arm cycles are voided (kept for a reward-hacking analysis). Helpers are retrained on clean proofs only and the three replication rounds are redone with independent arms. Also fixed: an ssh session limit (one control connection for 24 parallel Lean checks), which caused most of the earlier "INFRA" noise.
>
> **Update (same evening).** Two more checker bugs:
> - a dropped ssh session could turn a real proof into a recorded failure;
> - all Lean checks shared one ssh connection, which allows only 10 sessions (most of the earlier "INFRA" noise).
>
> Both are fixed. Opus's own work (baselines, ladders, re-plans) was re-checked and is all genuine; only the small prover exploited the bug. All step-level practice is being re-run from scratch with the final checker. Clean cycle 0 so far: 31–38% of steps proved. Next: three replication rounds with helpers trained only on clean proofs, against a frozen-prover arm and a retrieval arm, each with its own independent attempts.

> [!warning] 2026-12-28, 22:00 — Exact size of the reward hacking: most of the old gain was fake proofs, but a real effect survives on hard steps
> All 794 old passes whose every stored proof used `apply?`/`stop`/`hint` were re-checked in Lean (0 infra).
>
> | arm | share of claimed passes that were `sorry` stubs |
> |---|---|
> | frozen prover, cycle 0 | 10–20% |
> | frozen control, det1 cycles 101–103 | 8–21% |
> | frozen control, new sets c101 (hard leftover steps) | 32–49% |
> | trained helper, det1 cycle 1 → cycle 2 | 25% → 50% |
> | carry-over helper (det1-trained, on new sets) | 33–42% |
>
> **Old results with the fakes removed, paired on the same steps** (`scripts/analysis/old_paired.py`):
>
> | comparison | old checker | fakes removed |
> |---|---|---|
> | det1 round 1 (875 steps) | 313 vs 247 | 236 vs 227 (47 vs 38 only-one-arm, p = 0.39) |
> | **det1 round 2 (572 hard leftover steps)** | 104 vs 36 | **51 vs 33 (32 vs 14, p = 0.011)** |
> | carry-over vs frozen: det2 / der1 / con1 | 312/269/302 vs 216/201/226 | 184/180/175 vs 185/174/180 (all n.s.) |
> | S1 whole theorems | 39 vs 10 | 9 vs 4 |
>
> - These underestimate the trained arm: only the 2 shortest passes per step were stored, and the trained arm's stubs crowded out more real proofs.
> - The transfer result (67 vs 45) cannot be audited, because its proofs were not stored. It will be re-run.
>
> **Reading.** Practice helps on the hard steps (round 2), not on the easy ones the frozen prover gets anyway (round 1, carry-over). The old effect sizes were inflated several-fold by stubs: on hard steps even the frozen prover falls back on `apply?`, and expert iteration on a checker that accepted it amplified the habit. The clean rounds are the real test.

> [!info] 2026-12-28, 23:50 — Plan to a draft-paper checkpoint (29 Dec noon), and two controls that change the framing
> - **Clean round 1 running** (`scripts/rounds_v2.sh 1 3` → `global_round2.sh`). Three independent arms (trained helper, frozen base, base + 4 retrieved proofs), 16 samples per step, on 4 sets (479 targets, 450 ladders, 2621 steps). New 8-GPU workspace wsp5. Rounds 2–3 overlap practice of the frozen and retrieval arms with helper training. Plan and claim status: `docs/self_extension/PAPER_PLAN.md`; draft skeleton: `paper_draft.md`.
> - **E2, Opus alone with 2 more rounds** (`opus_alone_more.py`): 18 of 158 random targets (11%), mostly Derivatives (10/39) and Congruences (5/39); untrained system 1/158. Overlap is small: of the 7 system-solved targets, Opus alone got 1. Cost $0.5–0.9 per target, more than a ladder ($0.3–0.45).
> - **E6, Opus on the hard ladder steps** (`opus_steps.py`, random 30 per set of the steps the untrained apprentice failed): early, about 2 in 3 proved, at ~$0.15 per call. Opus proves its own small lemmas far better than whole theorems, so decomposition is where most of the value is.
> - **Framing consequence.** "The pair proves more than Opus" is not the strongest honest claim. The likely one is: the extra weights take over the API model's step-level work for free, and practice should make that share grow, cutting Opus cost per theorem. E7 (`finish.py`, Opus proves the last 1–2 steps of nearly-done ladders, per arm) measures this after the rounds.

> [!success] 2026-12-29, 04:30 — Clean round 1: practice helps (trained > frozen at equal samples); weights ≈ text on old steps, weights ahead on fresh ones; no transfer
> Strict-audited whole theorems after round 1 (round 0: 8 for every arm):
>
> | set | trained | frozen | retrieval |
> |---|---|---|---|
> | det1 | 8 | 5 | 7 |
> | det2 | 0 | 0 | 0 |
> | der1 | 6 | 4 | 4 |
> | con1 | 5 | 4 | 4 |
> | total | 19 | 13 | 15 |
>
> - **Whole theorems.** Trained vs frozen: 6 proved only by trained, 0 only by frozen (p = 0.03).
> - **Main steps, pooled, paired.** Trained vs frozen 94:51 (p = 0.0005). Retrieval vs frozen 86:51 (p = 0.004). Trained vs retrieval 69:61 (p = 0.54).
> - **New sub-steps** (Opus re-plans, first tried this round). Trained vs frozen 76:37 (p = 0.0003). Trained vs retrieval 59:40 (p = 0.07).
> - **Transfer (E4)**, 300 held-out theorems proved directly: helper 27, base 29, base + retrieval 30. No transfer after one round.
> - **E2**, Opus alone with 2 more rounds: 16/160 strict. Of the 8 round-0 system theorems, it also proves only 2.
> - **E6**, Opus on hard steps: 71/119 (60%).
> - **E7**, Opus finishes ladders with 1–2 steps left: Opus proves ~31% of these leftover steps; con1 goes from 4–5 to 9–10 theorems per arm for ~$10.
> - **Infrastructure.** Timed-out batches are now checked per candidate in parallel (a slow step could take 2 h). Practice dedupes steps done by another process. The node's Lean slot cap was the bottleneck, not CPU, so extra reverse-order workers use slots 56–79. All tables: `scripts/paper_tables.sh` → `docs/self_extension/RESULTS.md`.

> [!success] 2026-12-29, 12:40 — Checkpoint: clean rounds 1–3 done; main contribution agreed; E8 tests "beyond Opus"
> Strict-audited whole theorems (479 targets that Opus failed in 2 rounds):
>
> | arm | r0 | r1 | r2 | r3 |
> |---|---|---|---|---|
> | trained | 8 | 19 | 22 | 23 |
> | retrieval | 8 | 15 | 19 | 20 |
> | frozen | 8 | 13 | 13 | 17 |
>
> - **Whole theorems.** Trained vs frozen 7:1 (p = 0.07; pipeline 10:1, p = 0.01).
> - **Steps, paired, after round 3.** Trained vs frozen 185:80 (p = 1e-10); trained vs retrieval 138:110 (p = 0.09).
> - **Beyond Opus.** Of the 22 system theorems with the E2 control, Opus alone (4 rounds) solved only 5. The trained arm has 16 confirmed beyond 4 Opus rounds. E8 now gives Opus up to 8 rounds AND lets it prove every step of its own ladder.
> - **Teacher finishing (E7).** Every arm about doubles.
> - **Transfer.** None after round 1.
> - **Bug 17.** In round 2 the retrieval arm was handed the trained arm's proofs of the very steps it was trying (123/179 successes). Voided, fixed and re-run as cycle 252.
> - **Main contribution (agreed with the user).** The practice protocol lets an API-only model prove what it cannot prove alone; teacher finishing is part of the method.
> - **New direction (user).** Practice as a different kind of test-time scaling: train on your own scratch work instead of retrying in context, perhaps with several apprentices of different biases. First look: the union of 3 different arms after 1 round beats the same model after 3 rounds at equal samples (main steps 91:41, p = 2e-5).

> [!warning] 2026-12-29, 13:00 — E8 final: decomposition, not the apprentice, is what extends Opus so far (1 of 24 theorems beyond every Opus control)
> For each of the 24 strict system theorems: (a) Opus alone with up to 8 rounds of Lean feedback (E2 + 4 more), (b) Opus proving every step of its own ladder, then assembling. All 28 Opus successes pass the strict audit (real file prefix, `#print axioms`, unchanged statements).
>
> | set | system theorems | Opus alone, ≤ 8 rounds | Opus's own ladder | either | beyond Opus |
> |---|---|---|---|---|---|
> | det1 | 12 | 1 | 12 | 12 | 0 |
> | der1 | 7 | 6 | 4 | 6 | 1 (`coe_sqrtNegDInE`) |
> | con1 | 5 | 5 | 5 | 5 | 0 |
> | total | 24 | 12 | 21 | 23 | 1 |
>
> - In det1, retries fail on 11 of 12 but Opus's own ladder gets all 12: the ladder carries the value.
> - The one survivor was proved by the frozen and retrieval arms (not the trained arm). Its ladder has 3 steps; Opus proves 2.
> - **E7 after round 3** (Opus finishes ladders with 1–2 steps left, 49 new Opus step calls, ~$8): pipeline totals with finishing are trained 26 + 20 = 46, frozen 17 + 29 = 46, retrieval 17 + 28 = 45. Practice cuts the Opus finishing needed, not the total.
> - **Pivot under way** (agreed with the user): practice past the point where Opus is stuck. The pool is now **238 Opus-stuck steps** (Opus failed them with 2 rounds of feedback) in **161 stuck ladders** (every unproved step is Opus-stuck); 124 of these ladders have a single step left, so one cracked step = one theorem beyond Opus's own ladder. Only 9 of the 238 were ever proved by an apprentice.
> - **P1 started**: retry (base prover) vs one practised apprentice (bpc3), 128 fresh samples per stuck step, paired. Training a population: 2 seed replicas of bpc3 and 3 area specialists; Goedel-Prover-V2-8B as a second base prover.

> [!info] 2026-12-29, 15:55 — P1 under way: practised apprentices crack Opus-stuck steps the base prover cannot; a first candidate theorem beyond Opus
> Every protocol gets 128 fresh samples on each of the 238 Opus-stuck steps (same prompt as practice; Lean-checked; per-sample pass bits kept for scaling curves).
>
> - **Partial, paired (154 common steps):** expected steps cracked at 128 samples: base prover (retry) 1.0, practised apprentice bpc3 4.0. Of the 11 steps cracked so far by any protocol, 4 were never proved by any apprentice arm in rounds 0–3, and all 4 came from trained models (bpc3, the det and der specialists).
> - **First candidate theorem beyond Opus (P2):** der1 `exists_functional_equation_exponentSeries`. Opus failed it alone (2 + 2 rounds); its ladder's only Opus-stuck step was cracked by bpc3 (1/128) and the der specialist (3/128); the 10-step proof assembles and passes the strict audit. Opus controls running (4 more rounds alone, 4 more rounds on the step, Opus proving its own sub-ladder for the step). **Verdict (16:40): not beyond Opus**: 4 more Opus rounds prove the step.
> - **Running:** seed replicas (bpc3s1, bpc3s2), area specialists, Goedel-Prover-V2-8B, per-problem training (one LoRA adapter per file on bpc3, 43 files) and its in-context control.
> - **Infrastructure.** New 8×H100 workspace wsp6 (dedicated; a first spot launch was reclaimed). wsp5 GPU3 is thermally throttled (6× slow) and was dropped. A minic proxy rate-limit storm (14:20–15:40) stalled Lean checks for ~1 h; fixed with longer-lived and fewer ssh control connections and jittered backoff, plus a watcher alert on ssh failure bursts. ~200 GB of archived or re-creatable models deleted from the hosts.

> [!warning] 2026-12-29, 16:40 — First P2 theorem is NOT beyond Opus; "Opus-stuck after 2 rounds" is soft
> - **Controls for der1 `exists_functional_equation_exponentSeries`:** Opus alone with 8 rounds failed, and Opus proving its own teach2 sub-ladder failed. But **Opus with 4 more rounds of Lean feedback on the stuck step proved it.** So the theorem is not beyond Opus. Cost: $9.3 for one theorem's controls.
> - **Correction to 15:55:** the base prover (retry, no practice) has since cracked 3 never-proved stuck steps, one of them alone (der1 `taylorAtZero_prod_comp_mul_step1`, which completes a second stuck ladder). New cracks do not come only from trained models. 16:30 snapshot at 128 samples: bpc3 9 cracked of 237 steps (2 new), retry 6 of 227 (3 new), der specialist 5 of 41 (2 new).
> - **Change of design.** Every cracked stuck step now gets the cheap Opus controls first: (b) 4 more Opus rounds on the step, then (c) Opus proving the teach2 sub-ladder, but only if (b) fails. A step or theorem counts as beyond Opus only if both fail (`scripts/analysis/step_controls.py`, `p2_controls.py`). Running on the 12 cracked steps (~$1–2 each). The second P2 theorem (taylorAtZero) is assembled, and its audit and controls are running.

> [!success] 2026-12-29, 18:45 — Long Opus sessions: offloading stuck steps saves half the Opus budget and 60% of the context at no loss; clutter does not hurt (yet)
> Following the user's point that practice in weights keeps the stuck-step mess out of the API model's context, one real Opus conversation (`claude -p --resume`) worked through 25–29 ladder steps of a file, in three versions on identical step sequences (5 files, 130 steps): **retry** (up to 4 rounds in context; failures stay), **offload** (one try; a failure is dropped and goes to the apprentices), **offload + proof** (the same, but the helper's verified proof comes back into the context).
>
> | | Opus first try | steps proved (Opus + helper) | Opus calls | output tokens | final context | cost |
> |---|---|---|---|---|---|---|
> | retry in context | 90 | 103 | 231 | 511k | 134k | $17.63 |
> | offload | 76 | 97 (76 + 21) | 130 | 356k | 55k | $10.40 |
> | offload + proof | 84 | 101 (84 + 17) | 130 | 250k | 52k | $7.83 |
>
> - **Same result, much lighter Opus:** offload + proof proves as many steps as retrying (101 vs 103; paired 5 : 7, p = 0.77) with 44% fewer Opus calls, half the output tokens, 61% less context and 56% lower cost.
> - **Clutter did not hurt at these lengths** (contexts up to ~260k tokens). Retrying in context *helped* later steps when the helper's proof was hidden (first try 15 : 2 paired, p = 0.002); returning the proof closes most of the gap (9 : 3, p = 0.15). The history is useful mainly because it holds proofs of earlier steps (and maybe Lean's lessons about the local library).
> - **Design lesson:** offload the mess, return the knowledge. The regime where pollution should bite (contexts near the window, compaction) needs sessions 3–5× longer.
> - Cost note: `claude -p` reports total_cost_usd cumulatively over resumed or forked sessions; each call's own cost is the difference (ledger corrected).

> [!failure] 2026-12-29, 18:55 — P1: practice does not crack genuinely new Opus-stuck steps better than the base prover
> All protocols got 128 fresh samples on each of the 238 Opus-stuck steps. On the 224 that no apprentice had ever proved (so no proof could be in a training set), the expected steps cracked are: base prover 3, practised apprentice bpc3 2, its seed replicas 1–2, the in-context control 1, per-problem training (TTT v0) 0, Goedel-Prover-V2-8B 0. Populations at equal samples do no better (2.0–2.5). Practised models look far stronger at 1–8 samples only on steps they had already proved during practice: they reproduce proofs they were trained on. The 2 cracked steps that survive Opus's extra rounds were also proved by the frozen base model. So the strong claim (practice in weights gets past where Opus is stuck) is not supported at this budget. The supported, broader result is the long-session one: offloading saves Opus context and cost at equal results.

> [!warning] 2026-12-29, 19:20 — Corrections to the 16:40–18:55 notes (after the user's review)
> - "Practised and untrained provers are equal on stuck steps" was wrong framing: 9 vs 7 (p = 0.69) means the test is too small to tell them apart. Per step: on the 4 stuck steps whose proofs were in its training data the practised prover is near-certain (106–125 of 128 tries vs 0–55 for the untrained one); on 3 steps solved during practice but not trained on, 15 vs 4 passes; on steps nothing had ever solved, 2 vs 4 passes, so neither model can do them.
> - Only 4 (not 9) of the previously solved stuck steps were in the practised prover's training data.
> - "The two assembled theorems are not beyond Opus" was premature: Opus never tried most of their ladder steps (8 of 10, 4 of 6). Undecided until Opus tries them.
> - "Practice does not help" overreached. Earlier rounds showed a clear practice effect on ladder steps (185 vs 80 solved only by one of the two models, p = 1e-10). Today's test gave the small prover no new help from Opus on the stuck steps. Correct reading: without new guidance, practice does not lift the small prover past its own limit on brand-new hard steps.

> [!info] 2026-12-29, 20:10 — The two assembled theorems are not beyond Opus (now checked properly)
> Opus attempted the 12 ladder steps of the two theorems it had never tried (the small provers had proved them): it proved all 12 on the first attempt. Together with the hard step (which it proves within 6 attempts), Opus's own proofs assemble into complete proofs of both theorems. So with its own ladder and a few more attempts, Opus proves both; neither is beyond Opus.

> [!info] 2026-12-29, 21:25 — How practice makes progress, step by step (earlier practised versions on the stuck steps)
> Same test (128 tries per Opus-stuck step) for the untrained prover and the practised versions after rounds 1, 2 and 3. Two stuck steps show the mechanism: the round-1 version solves them occasionally although it was never trained on them (24/128 and 18/128, vs 0 and 2 for the untrained model); those proofs then enter the training data and from round 2 on they are near-certain (108–124/128). On steps that no version ever solves even once, practice gets no traction (≤ 6/128 for any version), which is where Opus should step in and change what is practised (the adaptive protocol planned next).

> [!warning] 2026-12-30, 00:20 — Long sessions (~90 steps): Opus's retries in its own context help later steps; they are not clutter at these lengths
> **Claim tested:** if Opus retries failed steps inside one long conversation, the accumulated failures pollute its context and hurt the rest of the session; offloading the failures keeps it clean.
> **Setup:** one real Opus conversation works through ~90 lemma steps of one file in order (3 files: ChainNorms, TheoremForPartners, TightFrames), plus the earlier 25-step sessions on 5 files. Arms see identical steps: *retry* (up to 4 attempts in the conversation, Lean's errors stay in it) vs *offload* (one attempt; a failure is cut from the conversation and the step is handed to the small prover) vs *offload + proof* (as offload, and the small prover's proof is shown).
> **Numbers (406 paired steps):** first-try success on the same later steps: retry better on 37, offload better on 8 (p < 0.0001); retry vs offload + proof 33 : 9 (p = 0.0003). The retry advantage grows over the session (thirds 7:3, 13:2, 17:3). Retry costs about twice as much ($10.6–17 vs $4.7–5.9 per 90-step file) and its context grows to 256k–365k tokens (vs 99k–278k); one retry conversation hit Claude Code's automatic compaction at 365k, and retry was still better after it (7 : 1).
> **Proven:** at these lengths, keeping retries in context makes Opus better later in the session, not worse. **Not proven:** that the full transcript is needed. The offload arms never showed Opus its Lean errors, so they also removed the useful feedback.
> **Next (running):** a *side* arm: retries happen in a side branch, and only the verified proof and Opus's own 4-line lesson return to the main conversation. This tests whether the knowledge can be passed back compactly, leaving the main context clean.

> [!success] 2026-12-30, 01:45 — Offload the retries, return the lesson: same benefit, a third less main context
> **Claim tested:** Opus's retries help later steps because of what they teach (the Lean errors), not because the full transcript sits in context; so the retries can run in a side conversation, and only a short lesson needs to come back.
> **Setup:** same three ~90-step sessions and step order as the 00:20 test. New arm *side*: when a step fails, Opus retries it (up to 4 attempts with Lean's errors) in a branch forked from the main conversation. The main conversation gets back only the verified proof (if any) and Opus's own note of at most 4 lines.
> **Numbers (276 paired steps):** first-try success on later steps, side better on 17 vs retry better on 9 (p = 0.17, so at least as good); side vs plain offload (no feedback) 28 : 4 (p = 2e-5). Steps proved by Opus: side 226, retry 212, offload 179. Main context per first attempt: side 108k, retry 164k (max 168–231k vs 256–365k; retry hit automatic compaction once). Cost: side $53, retry $39, offload $16. Side retries wrote twice the output per call.
> **Proven:** the knowledge from failures can be returned compactly; Opus's main context stays clean with no loss of performance. **Not proven:** a cost saving (side cost more here), or behaviour near the context limit (sessions only reached ~365k).
> Example notes Opus wrote for itself: "`exact?`/`apply?` hit the heartbeat timeout, so don't use library search in this file"; "`ring_nf` succeeds without closing the goal, so inside `first` it silently wins; end every branch with `done`".

> [!warning] 2026-12-30, 06:15 — Adaptive practice protocol, first full run: Opus's re-planning makes progress; training the prover did not help; nothing beyond Opus yet
> **Claim tested:** Opus coaches the small prover round by round, rewriting its practice lemmas wherever it is blocked, and over rounds the prover solves steps neither it nor Opus could; training on its own proofs helps further.
> **Setup:** 40 steps that Opus failed (2 attempts) and no prover ever proved (128 tries per version). Each round Opus sees which of its lemmas the prover proved and writes up to 6 new lemmas plus a full proof from them; the prover makes 32 attempts per lemma; a target counts only when Lean accepts it from proved lemmas. Arms: A adaptive + LoRA on own proofs; C the same lemmas, untrained; B frozen round-1 lemmas + LoRA; E the same attempts on the target directly. 4 coaching rounds plus 1 practice-only round (budget).
> **Numbers:** solved C 7, A 3, B 2, E 0; all 12 solves pass a strict audit (real file prefix, `#print axioms` standard only). Round 5 (same lemmas for both): the untrained prover proved 7 old hard lemmas the trained one did not, against 0 the other way (p = 0.02). The trained adapter's final loss was 0.010. Opus alone: 4 of the 7 fall to 4 more direct attempts; for the other 3 Opus proves every lemma of the winning plan itself.
> **Proven:** Opus's re-planning is what makes progress (adaptive 3–7 vs frozen 2 vs direct 0). **Not proven:** beyond Opus (none is), or that weights help (training narrowed the prover on hard items, in a single run). The coach rewrites plans instead of splitting the one blocking lemma (blocking lemmas per target flat at ~1.7).
> **Next:** a tree-search coach that keeps proved lemmas and splits only the blocker; an "Opus coaches itself" control; targets that survive 6+ Opus attempts; an adapter recipe with replay, or none.

> [!warning] 2026-12-30, 07:00 — Correction (after the user's review): "nothing beyond Opus" was wrong as stated; all results are now in one place
> The 06:15 note judged "beyond Opus" by the strictest control: Opus proves the same plan's lemmas itself. The main claim uses a different bar: Opus alone, even with retries. By that bar, 3 of the 7 adaptive solves are beyond 6 Opus attempts. Earlier, 12 of 24 system theorems were beyond 8 Opus rounds, and 2 of 12 stuck steps beyond 6 attempts. Passing the strict bar is rare (1 of 24 theorems, 2 steps), and in those cases the untrained prover also succeeded. I also chose the adaptive run's targets at the weakest bar (2 Opus attempts) when stronger pools existed: 141 whole theorems that Opus failed in 4 rounds and the system had not solved.
> All 25 results, with fixed definitions of the two bars, are now in `docs/self_extension/ALL_RESULTS.md`. Every future summary is checked against that file first.

> [!info] 2026-12-30, 12:30 — Adaptive protocol v2 launched (pre-registered)
> **Claim to test:** on ONE fixed set of 48 theorems that Opus failed in 4 attempts, the adaptive protocol solves theorems that Opus alone fails even with 8 attempts. It also gets more solves per Opus dollar than retrying.
> **Arms (same 48 theorems):** P = protocol + general prover; S = protocol + a per-theorem specialist, retrained from the general prover every round on that theorem's proofs only; F = the fixed plan with as many prover attempts as P; O = Opus alone, 4 more attempts with Lean's feedback.
> **Coach:** each round, for up to 3 blocking items per theorem, Opus reads the prover's exploration (attempts with Lean's errors, nearby proofs). It then proves the item itself or splits it into ≤ 4 easier lemmas. 4 rounds.
> **Fixed analysis:** solves per arm, with paired sign tests; beyond Opus = solved by P or S but not by O; Opus $ and tokens per solve, and the solves-vs-$ curve; GPU-hours. Secondary: bar B, and whether Opus's own proofs needed the exploration.

> [!info] 2026-12-31, 07:00 — Overnight: v3 final, the breakdown question, and the hunt for problems beyond Opus that practice solves
> **v3 (38 theorems Opus failed in 8 attempts), final:** protocol solves 2 (t28, t11); only t28 is beyond Opus alone at equal tokens.
> **Breakdown question (pre-registered):** with the small model removed, Opus coaching itself solves t28 in 3/3 repeats (437k–847k tokens vs the protocol's 265k). The prover was not needed even for finding the breakdown; its value on t28 is Opus-token efficiency.
> **Hunt, our own data (2,133 mined items, 85 reached Opus):** one lemma meets every criterion: Opus 0/24 (also with the plan in view), untrained prover 0/512, trained prover 24/128 (lineage 0 → 3 → 24 over practice rounds). It is a learned search idiom (reduce, then library search finds an unseen lemma); Opus came close once. No whole theorem.
> **Hunt, outside benchmarks (1,538 statements: miniF2F, ProverBench, PutnamBench, FormalMATH):** Opus solves every correctly stated problem it finished (200/229, incl. Putnam 2025–26); practice adds 13 solves for the small prover, all easy for Opus.
> **Infra:** `claude -p` loaded MCP servers → hung, unledgered calls (fixed with --strict-mcp-config; ledger corrected). Full report: docs/self_extension/MORNING_2026-12-31.md; ALL_RESULTS #33–#37.
