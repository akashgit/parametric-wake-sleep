# Alien-mathematics lab: report (night of 2026-12-25/26)

**Bottom line.**
- **The lab works and is fast.** A new theory takes about 10 s, 10k theorems with verified proofs take about 1 min, and a Lean check takes about 0.3 s (core only). One sleep, on 5k examples with a 7B LoRA, takes about 35 min.
- **Opus is at the ceiling here.** It solved 100% at every depth from 2 to 32 (240/240 held-out, 864/864 practice), almost always on the first try.
- **The module (DeepSeek-Prover-V2-7B) starts at 3%.** The only thing that moved it was the **amount** of verified training data, whatever the source:
  - about 600 examples teach format only;
  - 1.8k → 4k textbook examples teach real skill at depths 4–8.
- **Adding ~1k proofs on top of that changed nothing measurable**, whether they were the module's own proofs, Opus's proofs on the module's failures, or textbook proofs. This was the "cycle 2" ratchet.
- **Incremental sleep (new data only) was significantly worse than replaying everything.**

## 1. What was built (code: `~/frontier-math/wake-sleep/alien/`)
| file | role |
|---|---|
| `theory.py SEED DIR [--groups S3,D4,A4] [--tries 40]` | **Theory generator.** It builds a small group (Z5/Z7/S3/D4/A4) with 2 binary operations and 1 unary operation. Each operation is a *linear twisted group word*: each variable appears once, under an (anti-)automorphism, with an optional constant. It enumerates every term up to size 7 over x, y, z, finds the identities that hold in this finite algebra, and picks 10 as axioms. The axioms are variable-balanced, linear, and none is derivable from the others (BFS radius 3). If the unary operation has a period, that law is stated first. Of 40 random algebras, it keeps the one whose rewrite graph is richest. Class, operation and axiom names and symbols are fresh. The finite algebra is a model, so the theory is consistent and non-trivial. |
| `gen_theorems.py DIR --per-depth N --depths ... --seed S` | **Theorem generator.** It makes random forward rewrite walks from random terms of size 5–9. Walks take no padding steps (x → ⌁⌁x), never revisit a term, and allow no 1-step shortcuts. A walk of length d is kept only if bidirectional BFS (radius 4 each side, size cap) finds no shorter derivation: **depths 2–8 are exact shortest-derivation lengths, and for 12 and up only "more than 8" is guaranteed.** Each theorem is checked in the finite model and deduplicated up to renaming and orientation. It gets a `calc` reference proof and, when a simulation of Lean's rewrite-every-instance semantics says it works, a `rw [...]` chain. The script appends to `theorems.jsonl`. |
| `verify_refs.py DIR [--probe K]` | Compiles every reference proof (40 per file). `--probe` measures `simp`/`grind` with all axioms. |
| `lean_batch.py` (on wsp) + `common.py` | **Checker.** Candidates are compiled in batches (renamed `NAME_cI`); every clean one is recompiled ALONE with `#print axioms`, which must be empty or only propext/Quot.sound/Classical.choice. Rejected before compiling: `sorry admit decide native_decide grind omega aesop exact? apply? rw?`, `axiom`, any new top-level command, unterminated comments. At most 16 Lean processes in total (flock slots in `/scratch/alien/locks`). Tested: sorry, grind, an unterminated comment and a broken proof are all rejected; reference proofs pass. |
| `lab.py prover/opus/report` | Drivers for the module (vLLM, 8 samples, DeepSeek's native non-CoT prompt) and for Opus (`claude -p` from /tmp, 5–6 theorems per call, at most 2 rounds with Lean errors). Resume-safe. Every Opus call is logged in `runs/alien/opus_calls.log`, with a hard cap of 300. |
| `sleep_data.py`, `mix_data.py` | Build `{"prompt","response"}` jsonl for `train_bp.py` (an unmodified copy at `/scratch/alien/train_bp.py`): experience, textbook (reference proofs for the same theorems), or a mix on top of a textbook base. |
| `cycle.py`, `next_cycle.sh`, `train_eval.sh`, `serve_alien.sh`, `analyze.py` | Full cycle (sleep → test → wake); train or evaluate an arm; vLLM on wsp3 GPU 2/3 with pid files (never pkill); tables. |

**Theory A, "Dulsis"** (`thA/Theory.lean`, seed 11):
- Model: affine over Z5.
- Operations: an involution ⌁, and two binary operations with ⌁(x⊝y) = x⨳y.
- Axioms: the involution law, that definition, and 8 twisted-associativity laws over 3 variables.
- Theorems: **9,703, and 100% of their reference proofs compile.**
- Splits (`thA/splits.json`): `heldout` (30 per depth, 2–16), `heldout_deep` (30 each at 24/32), `heldout2` (715 never-trained theorems; a larger test), `practice`, `practice2` (wake), `practice3`/`practice4` (fresh, unused), and the textbook pool.
- Automation probe: `simp [all axioms]` solves 9/20 at d2, 2/20 at d4 and 0 deeper, so it is allowed; `grind` solves 17/20 at d2 down to 3/20 at d16, so it is **banned**.

**Theory B** (`thB`, seed 23, group A4, non-abelian) is a second theory with 1,000 verified theorems.

## 2. Baselines (held-out, 30 theorems per depth)
| | d2 | d4 | d6 | d8 | d12 | d16 | d24 | d32 |
|---|---|---|---|---|---|---|---|---|
| **Opus alone** (179/180 solved in round 1) | 30 | 30 | 30 | 30 | 30 | 30 | 30 | 30 |
| **module alone**, base, 8 samples | 5 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| module, lenient (`<;> aesop` stripped) | 17 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |

On theory B, Opus also scored 30/30 (d8/16/24). On theory A, Opus found an integer model on its own and proved helper lemmas. Its proofs are `rw`/`calc` chains with `have` lemmas.

## 3. Cycle 1: wake on `practice` (900 theorems), sleep from the base model, retest
Wake: the module solved 36 raw (126 lenient). Opus solved 504/504 attempted, using 92 calls.

| arm (examples) | d2 | d4 | d6 | d8 | d12 | d16 | all |
|---|---|---|---|---|---|---|---|
| base | 5 | 1 | 0 | 0 | 0 | 0 | 6/180 |
| self: the module's own verified proofs (225) | 17 | 6 | 0 | 0 | 0 | 0 | 23 |
| **experience**: Opus 498 + own 163 (661) | 18 | 3 | 0 | 0 | 0 | 0 | 21 |
| **textbook**: reference proofs for the same 550 theorems | 15 | 1 | 0 | 0 | 0 | 0 | 16 |
| textbook, 1.8k (free generator data) | 22 | 14 | 4 | 2 | 0 | 0 | 42 |
| textbook, 4k | 29 | 23 | 8 | 4 | 0 | 1 | 65 |

At about 600 examples, every source teaches only format: it stops the module writing `aesop`, and it solves the cases simp can handle. Opus's proofs added nothing beyond the module's own.

## 4. Cycle 2: start from textbook-4k ("T"), replay everything, retrain from base
Wake: T solved 290/900 on `practice` and 331/900 on `practice2`. Opus's 504 practice proofs supply 334 theorems that T failed, mostly at d6–16.

| arm (4k + extra) | heldout (180) | **heldout2 (715)**: d2/d4/d6/d8/d12/d16 | vs T, paired on heldout2 |
|---|---|---|---|
| T (4k textbook) | 65 | 306: 141/99/47/18/0/1 | – |
| + T's own 621 proofs | 61 | 316: 143/102/48/20/2/1 | +55 / −45 (n.s.) |
| + own 621 + Opus 334 on T's failures | 61 | 315: 145/101/47/21/0/1 | +49 / −40 (n.s.) |
| + 955 reference proofs (same theorems) | 65 | 315: 140/99/53/22/1/0 | +54 / −45 (n.s.) |
| **incremental**: T + LoRA on the 955 new examples only | 57 | **276**: 133/83/39/21/0/0 | **+28 / −58 (p≈0.002)** |

Every model scored 0 at d24 and d32. The ratchet did not turn in cycle 2: 334 Opus proofs at depth 8–16 did not transfer to unseen theorems of the same depth.

## 5. Problems and caveats
- **Opus at ceiling.** "The system exceeds Opus" cannot be shown in these theories. Two likely reasons:
  - The theories have simple normal forms: theory A is affine over Z5, and Opus found the model.
  - Walk depth is not difficulty for a strong reasoner, who proves general helper lemmas.
  Harder theories would need some of: non-linear or non-group models, much larger terms, or theorems that need invented lemmas. Measuring Opus's *cost* (calls, tokens) instead of its solve rate is another option.
- **Fairness and budget.**
  - Opus saw 5–6 theorems per call (budget), and its prompt also forbade `simp_all` (the checker allows it for everyone).
  - Opus calls used: **207/300**: practice 92 (about 6 lost in a restart), practice2 60, heldout 37, deep 12, theory-B probe 6.
  - The 360 Opus proofs from the cycle-1 wake (`c1/opus_practice.jsonl`, on the cycle-1 model's failures on practice2) are not used in any training yet. Add them with `--wake` in `mix_data.py`.
- **Module prompt.** An instruction-heavy prompt sent DeepSeek into long CoT, which got truncated. I switched to its native format. Its habitual `<;> aesop` (Mathlib-only) is reported both raw and lenient.
- **Noise.** 30 per depth is about ±9 pp per cell, so use `heldout2` for comparisons. Depth labels at 12 and up are lower bounds.
- **Infrastructure.**
  - GPUs 2/3 were busy for about 30 min at the start (the main experiment's 4-GPU training), so I waited.
  - Two theory-generator bugs were caught and fixed: a wrong period law (caught by the model check), and too-sparse rewrite graphs.
  - The main experiment was not touched.
  - All my servers are stopped. Models are in `wsp3:/scratch/alien/models` (116 GB; /scratch 96 GB free).

## 6. Next cycle (exact commands, from the Mac)
```bash
cd ~/frontier-math/wake-sleep/alien
ssh -N -L 8311:localhost:8311 -L 8312:localhost:8312 wsp3.minic &     # tunnel
# wake the best model on fresh theorems, Opus (<=50 calls) on its failures, then retrain both arms from base, with replay:
bash next_cycle.sh 3 c2_tselfopus ~/frontier-math/wake-sleep/runs/alien/thA/c2/tselfopus.jsonl practice3 50
# large test for any model:
python3 lab.py prover ~/frontier-math/wake-sleep/runs/alien/thA heldout2 OUT.jsonl --url http://localhost:8311/v1 --model NAME
# new theory / more theorems:
python3 theory.py SEED DIR [--groups S3,D4,A4];  python3 gen_theorems.py DIR --per-depth 400 --depths 2,4,6,8,12,16   # gen on wsp
python3 verify_refs.py DIR --probe 20
```
