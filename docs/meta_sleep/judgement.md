# Judgement: leap hypotheses, lists X, Y, Z

Scores run 1 (low) to 5 (high). Odds: 1 <10%, 2 10–25%, 3 25–45%, 4 45–65%, 5 >65%. H-numbers and run names refer to `research-log.md`; "audit" means `01_consolidated.md`, sections A–F.

## 1. Per-idea scores

| Idea | Leap | Ground | Decis. | Odds | Strongest objection given the record |
|---|---|---|---|---|---|
| X1 rename grh | 3 | 3 | 3 | 2 | Consistent renaming keeps token overlap, so BM25 or grep over statements still matches the renamed IDs; only Opus's name-guessing breaks. Its real merit is restoration, which fixes H5's "wrong relation". But 39 goals in 4 files on one seed sit inside the ±15% per-file noise. |
| X2 CLS facts at scale | 4 | 4 | 2 | 3 | Opus computes closure and aggregate targets offline ("materialized composition", facts-agent caveat 3), so a win measures precomputation unless a text archive holding the same derived facts is an arm. Cost is off by ~100×: the 2M world is ~435× the combo world (3.2 GPU-h), roughly 1,400 GPU-h vs 15 h budgeted. |
| X3 soft overflow vs full context | 4 | 2 | 3 | 3 | Both precedents beat the in-context reasoning of a 0.8B Qwen, not of Opus (reversal 98 vs 14%; ⊛+◇ 78.7 vs 34.7%). It also has X2's precomputation confound. |
| X4 entity-keyed construction | 3 | 3 | 3 | 2 | The combo diagnostics show the teacher never enriches the subject token, so values must come from answer-position states. That is MEMIT's recipe, which fails on multi-hop. It tests write mechanics, not overflow. The control that reproduces g2's deltas is the best part. |
| X5 checker memory | 2 | 2 | 3 | 2 | The audit falsified H12's mechanism: the text arm fails *more* checks (0.40 vs 0.35; frames2 0.50 vs 0.23), and Bessel at budget 4 showed no effect, so checks are not the bottleneck. "2 checks + critic ≈ 4 checks" is an equivalence claim that 11 noisy files cannot establish. |
| X6 codebase-scale dreaming | 3 | 2 | 3 | 2 | 84% of the gap is cross-declaration helper deletion, and the per-proof prover never deletes a lemma. Dream rounds already decay (H13-lite: −3.2k, −1.3k, −0.7k). The target metric is slack-confounded (audit B). |
| X7 pushed recognizer | 3 | 3 | 2 | 2 | Its most valuable hint, "inline single-use helper X", is a use-count script, and there is no arm that gives static-analysis hints. The capped-vs-uncapped gap it aims to recover may be about 0, because an 8k cap likely keeps the one policy line (audit B). |
| Y1 crossover on private theory | 5 | 3 | 3 | 3 | Exp E gained only on lemmas *used in training* (.25 vs .27 on the rest); unless targets are usage-grounded and lexically opaque, RAG ties. At 20 targets per size the SE of a difference is ~16 points, so the pre-registered 15 is undetectable. Generated theories leak their generator. |
| Y2 outcome scorer read as scores | 3 | 2 | 4 | 2 | Ranking by pass probability selects timid edits, yet the final ratio tracks first-draft ambition (r = 0.92, audit A7). It rests on the same falsified H12 premise as X5. The offline gate and the non-text read-out are good. |
| Y3 recurrence at New.Spanning scale | 4 | 3 | 3 | 2 | Every run found no abstraction (0/10 helpers, 0 new development lemmas, audit A6); only the compact edition (2.77× restructuring) hints otherwise. `similar(chunk)` is a dense index, so without an off-the-shelf-embedding arm a win isn't sleep. The description-length metric risks manufacturing the flip. |
| Y4 appendable closed-form writes | 3 | 2 | 3 | 2 | E5 and the combo run found that construction "doesn't compose with anything", and audit C1 says optimizers win at fitting. Covariance-protected appends are AlphaEdit/MEMIT territory. Lemma-usage facts, the proposed payload, did not move compression (H5). |
| Y5 tokens-to-rank exchange rate | 4 | 2 | 3 | 2 | Rank tracks information content, not k: E5 found fact reads high-rank (linear prediction 5–10%), while the 30k library is mostly one policy line, so sublinear r(k) over hand-picked behaviours is confounded. Stacking 20 folds contradicts audit A9 (depth-2 leak, GSM8K 58→28). |
| Y6 invent missing lemma | 3 | 2 | 3 | 2 | It misreads Step 0: the 0/10 came from automation making helpers unnecessary, not from Opus failing to find them. Flattened copies are also verbatim, so scripted anti-unification recovers them. |
| Y7 install missing capability | 5 | 2 | 3 | 1 | Every real-LM win re-routed competence the model already had (audit A2). E0c's install worked on a 401k-param toy with ~150 debug runs (audit B). One day on Qwen-7B is too little, and the idea ignores the overflow ask. The fixed check budget is the right correction. |
| Z1 self-improving dream loop | 2 | 2 | 3 | 2 | It shares X6's limits and has no target. Compounding is already shown (rounds 1–3) and decaying. |
| Z2 Opus designs skills sleep | 3 | 4 | 3 | 3 | The best-grounded Z idea: every big jump came from reformulation (audit A3, Exp E). But it optimizes a post-pass capped by the slack Opus leaves (audit C5: 1,846 vs 53 chars). A win is not Opus+weights beating Opus. |
| Z3 whole-file sleep | 3 | 2 | 3 | 1 | There are about 100 file pairs, and a prover that solves 3/53 theorems (H3/H8) will not emit a compiling 20k-char file. |
| Z4 prover as in-session tool | 3 | 2 | 3 | 2 | Free verified calls bring back the budget asymmetry the audit flags (4 counter bugs, trial copies). Opus ignores pulled tools (H5: about 1 call per file), and its output leaves 53 chars for these skills. |
| Z5 skills read-back | 2 | 2 | 3 | 1 | H4 showed generative recall from weights loses to BM25 (0.10 vs 0.405). The library was read whole in 22/22 sessions. |
| Z6 32B skills prover | 2 | 2 | 4 | 1 | H3 found 7B ≈ 32B. The 16% ceiling comes from the per-proof operation, not from capacity. |
| Z7 CD of library into prover | 2 | 1 | 3 | 1 | No teacher exists. The prover ignores in-context documents (it ignored Opus's own proof in its prompt), and the 116k library exceeds its 8–24k context. Audit D names this exact failure. |

## 2. List-level verdict

| List | Leap | Grounding | Decisiveness | Odds |
|---|---|---|---|---|
| X | 3.14 | 2.71 | 2.71 | 2.29 |
| Y | 3.86 | 2.29 | 3.14 | 2.00 |
| Z | 2.43 | 2.14 | 3.14 | 1.57 |

**Fund Y.** Y1 and Y3 alone *change the testbed* to one where memory volume can exceed context (a dialable private theory; the 91-file natural regime), with stop rules (Y3's cluster pre-check, Y2's AUC gate, Y1's pre-registered threshold). Y2, Y5 and Y7 return to the method audit D says was dropped: activation reads, non-text read-out, a fixed check budget. Y4 and Y6 are cheap to cut.

X has the best single idea (X2/X3) and better grounding, but X5–X7 stay on a benchmark audit D says cannot show the thesis. Z is a parameter sweep over the skills prover.

**Understanding why the project is stuck: Y.** Its idea choices encode audit D:
- Compression here is removal plus one policy line, so nothing overflows (Y1, Y3).
- Memory has only ever been read through text (Y2, Y5).
- Sleep inherits the awake model's limits (Y7 attacks A2 directly; Y5 pre-checks it).

X half-understands (X2 concedes RAG wins item lookups, a reviewer's first objection). Z has not absorbed it: Z5 and Z7 rebuild failures the record names (H4; "a prover that can't use library.md was slept anyway").

## 3. Top 5 overall

1. **X2+X3: facts past the window, vs RAG and vs full context.** This is the one domain where weights demonstrably work (99% reversal and 2-hop; read-back 60/60), and the 60/60 never had an Opus-plus-text control. *Fix:* add a "text sleep" arm that writes the same Opus-derived closure and aggregate facts into the BM25 archive. Only a gap over *that* arm credits weights rather than offline computation.
2. **Y1: crossover law on a private Lean theory.** *Fix:* before any Opus session, gate offline on recall@10 of `suggest` vs BM25+dense on the target lemma sets, with ≥80 targets per size. Require each target's lemmas to appear in training proofs (the only place Exp E gained) and to be lexically unrelated to the goal.
3. **Y3: abstraction at New.Spanning scale.** *Fix:* add an arm with an off-the-shelf embedding and kNN (no sleep), and report the character metric alongside description length. Otherwise a win could be "dense index" or "new metric", not weights.
4. **X1: restoration from lemmas outside the context.** It is the first task whose relation matches the usage memory, and the codebase really is 13.85M chars. *Fix:* treat renaming as secondary. First measure offline whether BM25 over *renamed statements* degrades at all (likely not), then run memory vs grep on ≥10 held-out files with 2 seeds.
5. **Y5: tokens-to-rank exchange rate.** *Fix:* cross k with information content, comparing k-token fact lists (content grows with k) against a fixed rule padded to k tokens. Fit r against bits, not tokens. Stack 5 folds, not 20, and check retention with full-length GSM8K.

## 4. Convergence and gaps

**Same idea across lists:**
- X5 ≈ Y2: a critic memory over check outcomes, gated on AUROC/AUC.
- X6 ≈ Z1: expert-iteration dreaming. Z6 is its capacity variant.
- X4 ≈ Y4: Opus-authored closed-form writes keyed on entity or role representations. Both answer E5's failure with question-state keys (audit A4).
- X2/X3 ≈ Y1: grow the corpus past context and compare with RAG and full context, X in facts, Y in Lean.
- X1 ≈ Y1: remove names and pretraining so retrieval and recall can't take shortcuts.
- X7 ≈ Z4 (and partly Z2/Z3): put the skills model inside Opus's session. Only X7 asks push vs pull, which is the actual lesson of H5.
- Y3 ≈ Y6 ≈ part of X7: abstraction as what weights would add.
- Z5 duplicates the `frames3rag` arm, which is already running.

**Gaps no list covers:**
1. **A policy-line control.** Run c0 plus the one workflow sentence (full rewrite first, inline non-fixed single-use helpers; audit A7/B). If it matches Frames' 0.666, the compression benchmark holds no memory that could overflow, and X5–X7 and all of Z are moot. Cheapest decisive run available.
2. **Let text actually overflow.** Run the 91-file New.Spanning uncapped; the text gain saturates at ~30k chars. A parametric rescue needs a demonstrated loss first, which H13's 8k truncation doesn't provide.
3. **Rigor.** Use ≥2 seeds on Frames (frames2 kept only about 60% of the effect), match wall-clock and check budgets, and give every arm the same harness know-how (audit F).
4. **A currency for "helps".** No list reports accuracy at matched Opus tokens and wall-clock, and that cost is what overflow is about.
5. **The prover's activations were never read** (audit D), and read-back through a non-text channel (E4) is still untested. Only Y2 and Y5 come close.
