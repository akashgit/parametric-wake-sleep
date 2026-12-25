# Making a small model's weights add retrieval power: a contrastively consolidated usage memory

## Bottom line

I trained DeepSeek-Prover-V2-7B with LoRA to be a *usage memory*:
- a bi-encoder trained on "goal → lemma its proof used" pairs;
- a cross-encoder reranker trained the same way.

On held-out files it beats text retrieval by a wide margin. Val has 288 scored goals from 25 files never seen in training; the metric is usable recall@10:

| system | trained weights | lexical (BM25) | val R@10 | val R@20 |
|---|---|---|---|---|
| BM25 over statements (the given baseline) | – | ✓ | 0.360 | 0.465 |
| best system without the model: BM25 + file-structure + popularity priors (tuned on dev) | – | ✓ | 0.426 | 0.552 |
| **model only:** dense bi-encoder, no other signal | ✓ | – | **0.509** | 0.650 |
| model + structure, stage 1: dense + model-kNN usage vote + structure priors | ✓ | – | 0.566 | 0.699 |
| hybrid stage 1: the row above + BM25 | ✓ | ✓ | 0.579 | 0.709 |
| **model-only pipeline:** model + structure stage 1 → cross-encoder (K=50) | ✓ | – | **0.631** | 0.724 |
| **final `predict.py`:** hybrid stage 1 → cross-encoder (K=50, α=3), measured end-to-end | ✓ | ✓ | **0.626** | 0.727 |

- **The model is the essential component.**
  - Dense alone vs BM25: +0.150 R@10 (paired bootstrap 95% CI [+0.103, +0.195]).
  - Model + structure vs the best system without the model: +0.139 (CI [+0.099, +0.181]) at stage 1.
  - Adding the reranker gives a further +0.065 (CI [+0.040, +0.093]).
- **BM25 is optional.** With the reranker in place, adding it changes R@10 by −0.001 (CI [−0.022, +0.019]). A pipeline with **no lexical retrieval anywhere** is as good as the hybrid. For a strong reasoner querying this memory, 63% of the lemmas a proof needs are in the top 10 (36% with BM25), and 73% are in the top 20.

---

## 1. What can weights know that text matching cannot?

The question "which existing lemmas does the proof of this goal use?" asks about a *usage* relation, not a *similarity* relation.
- **Example.** The proof of `cube_add_one_le_tailScale : n^3+1 ≤ S.tailScale` uses `pow_le_tailScale` and `two_le_b`. The second shares almost nothing lexically with the goal.
- **What actually decides usage:**
  - (a) the mathematical *role* a lemma plays: which conclusions it supplies, for which goal shapes;
  - (b) the habits of this particular development: which API lemmas its authors reach for in which namespaces;
  - (c) locality: proofs use lemmas proved just before them.
- **Where that knowledge lives.** None of it is in the statement text. All of it is in the 11.4k (goal, used-lemmas) records, i.e. in what happened during "wake".

**Why the earlier attempts fell short.** One asked the weights to *produce names* (generation, 0.10). The other asked them to *judge relevance* after a name-generation sleep (reranking, 0.31). The consolidated knowledge either did not transfer to unseen goals, or could only be reached by decoding exact strings.

**What worked:** consolidating the usage relation into the **geometry of the model's representations**, with a contrastive objective, and letting the model *read* candidate statements rather than recall names.

* **Contrastive sleep.** Every training proof contributes "goal ↔ used lemma" positives against hard negatives:
  - unused lemmas from the same file;
  - BM25 near-misses;
  - later, the model's own top-ranked mistakes.

  The trained encoder places a new goal near the lemmas that proofs *like it* used, even with no shared tokens. That knowledge is about lemmas' roles and usage history, and it lives in the LoRA weights (75M parameters). The per-lemma vectors are only a cache of the network's function: `predict.py` re-embeds every statement at query time.
* **Episodic recall through the same weights.** The model also embeds the training goals. For a new goal, the training goals nearest *in the model's learned space* vote for the lemmas their proofs used. Alone this is weak (0.23; the lexical version is 0.21–0.23), but it adds +0.015 on top of dense.
* **Interaction (stage 2).** A cross-encoder reads the goal and the candidate together. It also gets the candidate's position relative to the goal ("same file, 3 declarations before the goal") and the number of known proofs that used it. It is trained listwise on hard candidates and is worth +0.05 to +0.08 R@10.

### Evidence 1: the gain sits exactly where usage was consolidated

Val hit@10 per target, 849 targets, stage 1 with be2:

| target category | n | BM25 | BM25+structure | **dense (model only)** | hybrid stage 1 |
|---|---|---|---|---|---|
| other file, **used by ≥1 training proof** | 426 | 0.136 | 0.134 | **0.312** | 0.329 |
| other file, never used in training | 104 | 0.269 | 0.144 | 0.250 | 0.231 |
| same (unseen) file, never used in training | 277 | 0.578 | 0.805 | 0.610 | 0.827 |
| same file, used in training (by downstream files) | 42 | 0.548 | 0.786 | 0.714 | 0.905 |

- **Lemmas with usage history.** For other-file lemmas that training proofs used (half of all targets), the model finds 2.3× as many as BM25, and structure priors do not help BM25 at all there.
- **Lemmas with none.** For other-file lemmas that no training proof used, the model is no better than text matching (0.25 vs 0.27). With nothing consolidated about a lemma, it is back to reading statements. That contrast is the signature of a memory, not of a better text matcher.
- **Same-file lemmas** (37% of targets, from never-seen files) are found mostly by locality. The bi-encoder learns locality from file paths but cannot see declaration order; the structure prior ("same file and declared before the goal", decaying with distance) supplies it.
- **Stage 2's largest gain is in the same category.** Among targets in the reranked pool, other-file lemmas with usage history go from 0.47 to 0.58–0.62.

### Evidence 2: the knowledge comes from *contrastive* consolidation, not from pretraining or generative sleep

Val R@10, dense only, identical inputs and pooling:

| weights | val R@10 |
|---|---|
| base DeepSeek-Prover-V2-7B, no training (last-token embedding; mean-centred in brackets) | 0.228 (0.247) |
| previously slept model `rec/m1/comb` (facts-world recipe, name generation on train) | 0.235 (0.244) |
| + ~10 contrastive steps (smoke test) | 0.227 |
| be1: contrastive usage consolidation, 439 steps | 0.497 |
| be2: + self-mined hard negatives, 437 more steps | 0.509 |

The generative sleep stored usage knowledge in a form reachable only by decoding exact names: its representations retrieve no better than the base model's. Training the same backbone to place goals next to the lemmas their proofs used more than doubles recall.

## 2. Setup and protocol

* **Data.**
  - Train: 11,406 goals from 758 files. Val: 300 goals from 25 unseen files (all `New/Spanning/*`).
  - 288 val goals have at least one usable target; on average 2.8 targets and ~2,900 usable candidates per goal.
  - Of the val targets, 37.6% are in the goal's own unseen file, and 45% were never used by any training proof.
  - `index.json` is in file order: 99.6% of same-file uses point backwards. This gives the "declared before the goal" feature.
* **No tuning on val.** 40 training files (12 from `New/Spanning`, 28 random; 702 goals, 351 with targets) were held out from all model training as *dev*. Every choice was made on dev only, and val was used only for reporting:
  - the stage-1 feature weights;
  - the reranker weight α and rerank depth K;
  - be1 vs be2, and rr2 vs rr3.

  Dev candidates are the whole index minus files downstream of the goal's file. This is a superset of the true import closure, so it is harder than `usable`.
* **Metric.** Usable recall@10 exactly as specified (goal excluded, goals without usable targets skipped). My BM25 reproduces 0.3587.
* **Val quirk.** Two goal names occur 3 times each (`New.Filling.over`, `New.Filling.that`), so `predict.py` writes its outputs positionally, in input order.

## 3. Methods

**Stage 1: bi-encoder memory.**
- Backbone DeepSeek-Prover-V2-7B; LoRA r=32 on all attention and MLP projections; last-token (EOS) pooling; cosine similarity; InfoNCE with τ=0.04.
- Query = `Goal (file F):` + full name + statement. Document = `Lemma (file F):` + full name + statement.
- Each batch holds B goals, one sampled used lemma per goal, and hard negatives; the goal's other positives are masked out.
- **be1:** B=48, one hard negative per goal (50% an unused lemma declared earlier in the same file, 50% from BM25's top 40). lr 1.5e-4 cosine, 439 steps (~1.9 epochs, 40 min).
- **be2:** continues be1 with B=40 and two hard negatives per goal. Half of them are mined by be1 itself (its top-ranked unused lemmas, ranks 2–30; ANCE-style). lr 8e-5, 437 steps.

**Stage-1 scorer.** A linear combination with weights chosen by coordinate ascent on dev R@10. Features:
- dense cosine / τ;
- model-kNN vote (32 nearest training goals in model space, softmax-weighted, voting for their used lemmas);
- BM25 / max;
- same file and declared before the goal;
- the same, decaying with distance;
- same directory;
- log(1 + training usage count).

Candidates are the union of dense top-150, BM25 top-150, same-file lemmas and kNN-voted lemmas; this covers 96% of targets. The final weights are d 1, kNN 3, BM25 3, same-file-before 0.3, same directory 0.1, popularity 0.3, near 3. The model-only variant drops BM25: d 1, kNN 3, same-file-before 1, same directory 0.03, near 1.

**Stage 2: cross-encoder reranker.**
- Same backbone, LoRA r=16, plus a linear head on the EOS state.
- Input: the goal (file, name, statement), then the candidate (file, relation to the goal, number of known proofs using it, name, statement).
- Trained listwise: one used lemma against 7 hard negatives drawn from the bi-encoder's top 30, earlier same-file lemmas, and BM25, over training goals.
- Three successive continuations, each on training goals the previous one had not seen:
  - rr1: 2000 s;
  - rr2: +1700 s, with be2 candidates;
  - rr3: +1600 s.
- Final score = stage-1 score + α × reranker score, over the stage-1 top K.

## 4. Results

All numbers are usable R@10 unless stated. Dev is the held-out training files; val is the given val set.

### Stage 1 variants

| variant | be1 dev | be1 val | be2 dev | be2 val |
|---|---|---|---|---|
| BM25 | 0.342 | 0.360 | 0.342 | 0.360 |
| BM25 + structure + popularity (no model) | 0.440 | 0.416 | 0.425 | 0.426 |
| dense (model only) | 0.479 | 0.497 | 0.521 | 0.509 |
| model-kNN usage vote (model only) | 0.228 | 0.221 | 0.238 | 0.227 |
| dense + model-kNN (model only) | 0.508 | 0.501 | 0.526 | 0.525 |
| dense + model-kNN + structure + popularity (no BM25) | 0.554 | 0.561 | 0.564 | 0.566 |
| dense + BM25 | 0.493 | 0.519 | 0.528 | 0.515 |
| hybrid: all features | 0.564 | 0.572 | 0.562 | 0.579 |

At other cut-offs on val, be2 dense vs BM25:

| cut-off | R@1 | R@5 | R@20 | R@50 | R@100 |
|---|---|---|---|---|---|
| be2 dense | 0.149 | 0.38 | 0.64 | 0.77 | 0.86 |
| BM25 | 0.096 | 0.25 | 0.46 | 0.61 | 0.71 |

### Stage 2 (be2 stage 1; reranker weight α chosen on dev)

| reranker, depth | variant | α | dev R@10 | val R@1 | val R@5 | val R@10 | val R@20 |
|---|---|---|---|---|---|---|---|
| – | hybrid stage 1 | – | 0.562 | 0.208 | 0.439 | 0.579 | 0.709 |
| – | model-only stage 1 (no BM25) | – | 0.564 | 0.200 | 0.462 | 0.566 | 0.699 |
| rr2, K=30 | hybrid top-K → reranker score only | – | 0.581 | 0.226 | 0.481 | 0.629 | 0.732 |
| rr2, K=30 | hybrid + α·reranker | 1 | 0.604 | 0.229 | 0.507 | 0.636 | 0.740 |
| rr2, K=30 | model-only + α·reranker | 0.75 | 0.597 | 0.232 | 0.518 | 0.636 | 0.716 |
| rr3, K=30 | hybrid + α·reranker | 3 | 0.608 | 0.229 | 0.518 | 0.646 | 0.736 |
| rr3, K=30 | model-only + α·reranker | 2 | 0.605 | 0.245 | 0.522 | 0.642 | 0.716 |
| **rr3, K=50** | **hybrid + α·reranker (selected on dev → shipped)** | 3 | **0.613** | 0.227 | 0.510 | 0.630 | 0.727 |
| rr3, K=50 | model-only + α·reranker | 1.5 | 0.604 | 0.235 | 0.521 | 0.631 | 0.724 |

- **Selection outcome.** Dev picked rr3 with K=50, which is not the best configuration on val: K=30 scores 0.646 there. Both the dev margin (0.0055) and the val margin (0.016) are within noise. I kept the dev-selected one so the val number stays an untouched estimate.
- **Reranker gain.** Over its stage 1, the reranker adds +0.050 (hybrid, CI [+0.020, +0.080]) and +0.065 (model-only, CI [+0.040, +0.093]).

### End-to-end deliverable

`predict.py`, with `predict_config.json` = be2 + stage-1 hybrid weights + rr3, α=3, K=50, run as a subprocess on `val.jsonl` and scored independently:
- **R@1 0.234, R@5 0.509, R@10 0.626, R@20 0.727**; 0 format anomalies; **240 s wall time** on one H100 (limit 30 min).
- The small difference from 0.630 comes from merging LoRA into bf16 weights.
- The earlier rr2 / K=30 configuration measured 0.634 end-to-end, in 184 s.

## 5. Negative and side findings

* **Structure priors give BM25 only a modest lift** (0.36 → 0.38–0.43). BM25 already surfaces same-namespace lemmas; what it lacks is usage knowledge.
* **Lexical "usage memory" is weak** (the vote of BM25-nearest training goals: 0.21–0.23). The model-space version is just as weak *alone* (0.23) but complements dense.
* **The reranker alone,** ignoring stage-1 scores, is only slightly better than stage 1 on dev (0.57–0.58 vs 0.56) and clearly worse than the combination. Its value is as an additive signal. Reranking deeper (K=50) hurts the reranker-only variant (0.615 → 0.585 val) but not the combination.
* **Structure priors hurt one category:** other-file lemmas never used in training (0.25 with dense → 0.14–0.23 in combinations). Same-file and popular lemmas displace them; the reranker partly recovers them.
* **Diminishing returns from more training.** be1 → be2 lifted dense on dev by +0.04 but the full hybrid by ≈0 on dev. rr2 → rr3 lifted dev by only +0.004 at K=30.
* **Generative sleep (the previous recipe) leaves retrieval geometry unchanged** (0.235 vs 0.228 for base). Being able to *generate* a name and being able to *recognise* the right lemma are different capabilities.

## 6. Caveats

* **Noise.** Val has 288 scored goals, so the standard error of R@10 is ≈0.025. Variant differences under ~0.03 are not meaningful; the bootstrap CIs above are paired. The same applies to dev (351 goals), which is why the K=30 vs K=50 choice was effectively a coin flip.
* **Dev candidates** only approximate `usable`; they were used only for relative tuning. Val R@10 tracks dev well for every variant.
* **Index dependence.** The structure features rely on `index.json` order and on the goal's position in it.
  - If a hidden-test goal is missing from `index.json`, `predict.py` drops the position features for it.
  - Unknown candidate names are embedded from the name alone.
* **Duplicate names.** For goals with duplicated names, the goal's own position is taken from the single `index.json` entry.
* **Training data.** The models were trained on train minus the 40 dev files (6% of goals) plus `opus_train.jsonl`, to keep a clean tuning set. I did not retrain on everything; doing so would likely help slightly.
* **Not tried, for budget reasons:**
  - Goedel-Prover-V2-8B as the backbone;
  - a bi-encoder trained without file paths;
  - a reranker without the structural hints;
  - co-usage graph expansion;
  - test-time consolidation of new files' statements.
* **Budget used:** 11,815 of 18,000 GPU-seconds (3.3 h of 5 h).

## 7. Files (in `~/wsp/eagent`)

* **Deliverable:**
  - `predict.py`, with `predict_config.json`, `common.py` (BM25), `be_lib.py` (bi-encoder), `hyb_lib.py` (stage-1 features), `rr_lib.py` (reranker).
  - Weights: `runs/be2/adapter`, `runs/rr3/{adapter,head.pt}`.
  - Cached training-goal embeddings: `runs/be2/mem_q.npy`. `predict.py` recomputes them if they are missing; it always re-embeds the lemmas and goals.
* **Experiment code:** every executed script is archived by `eq` in `scripts/NNN_*.py`:
  - `be_train.py`: bi-encoder;
  - `hybrid.py`: stage-1 tuning and breakdown;
  - `rr_train.py`: reranker plus stage-2 evaluation;
  - `zs.py`: zero-shot ablation;
  - `make_config.py`, `run_pred.py`, `score_pred.py`: end-to-end check;
  - `an1.py`, `base1.py`: data analysis and baselines.
* **Results:** `runs/*/hybrid_results.json`, `runs/rr*/stage2_results*.json`, `runs/*/train_log.json`, `pred_val.jsonl`.
