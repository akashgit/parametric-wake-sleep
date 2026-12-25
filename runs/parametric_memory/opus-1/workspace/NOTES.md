# Working notes (local)

## Access constraints
- Only `ssh gpu-host eq ...` allowed. `eq py` output: only last ~15k chars, printed at the end. `eq get`: first 20k chars.
- So all analysis runs on the box; scripts kept in ./scripts, shared modules uploaded with `eq put` (flattened into ~/wsp/eagent).
- torch sees 1 GPU (H100 80GB). No scipy, no flash-attn (sdpa). transformers 5.25, peft 0.22, vllm 0.35.

## Data facts (an1.py, base1.py)
- train 11406 goals / 758 files; val 300 goals / 25 files (all New/Spanning/*), 288 with >=1 usable target, 2.83 targets/goal.
- index 18179 theorems / 802 files; **index order == file order** (12912/12959 same-file used lemmas precede the goal).
- usable: ~2885 candidates/goal, identical within a file, includes the whole own file.
- Val targets: 37.6% same file, 60.7% same dir, 54.9% used somewhere in train (45% never used in train).
- train used: mean 2.8/goal, 40.5% same file.

## Baselines (val R@10, 288 goals)
- BM25 (all-index idf): 0.3587 (reproduces 0.359); R@50 0.613, R@100 0.708, R@200 0.786
- BM25 usable-idf 0.364; BM25 name+stmt docs 0.359
- BM25 + same-file-preceding first: 0.377 (structure alone adds little; BM25 already finds same-namespace lemmas)
- kNN vote over train goals via BM25 (text-based usage memory): 0.21-0.23

## Model runs
- smoke (≈10 LoRA steps): dense-only val R@10 0.227 (near zero-shot)
- be1: DeepSeek-Prover-V2-7B LoRA r32 all-linear bi-encoder, last-token pooling, InfoNCE tau .04, B=48, hard negs (same-file preceding 50% / BM25 top-40), 40 min (439 steps, ~1.9 epochs, lr 1.5e-4 cosine), dev = 40 held-out train files (702 goals, 351 with targets in the approx. candidate set = index minus downstream files).
  - train loss 4.1 -> 0.9; dense val R@10 0.486 (GPU fp32/TF32?) / 0.497 (CPU fp32 in hybrid.py), R@1 .145, R@5 .364, R@20 .60, R@50 .76, R@100 .87
- hyb1 (hybrid.py on be1; weights coordinate-ascent on DEV only):
  | variant | dev R@10 | val R@10 |
  | BM25 | .342 | .360 |
  | BM25+struct+pop | .440 | .416 |
  | dense | .479 | .497 |
  | kNN via model | .228 | .221 |
  | dense+kNN | .508 | .501 |
  | dense+kNN+struct+pop (no BM25) | .554 | .561 |
  | dense+BM25 | .493 | .519 |
  | HYBRID all | .564 | .572 |  w: d1 knn10 b1 sfp1 pop.3 near3
  - breakdown val hit@10: other-file/used-in-train (426): BM25 .136, dense .322, hybrid .369; other-file/never-used (104): BM25 .269 dense .327 hybrid .115 (priors displace them);
    same-file/never-used (277): BM25 .578 dense .542 hybrid .791; same-file/used (42) .548/.595/.857
- rr1: cross-encoder reranker (same base, LoRA r16 + linear head), groups 1 pos + 7 hard negs (be1 dense top-30, same-file preceding, BM25), listwise CE, 2000 s (805 steps x 4 groups; train acc@group8 .25 -> ~.58).
  stage-2 on be1 pools (alpha tuned on 124 dev goals only - noisy):
  | hybrid stage1 | dev .558 | val .572 (R@1 .144) |
  | hybrid top30 -> rr only | .548 | .584 (R@1 .199) |
  | hybrid + 2*rr | .571 | .617 (R@1 .208, R@5 .481, R@20 .728) |
  | model-only top30 -> rr only | .542 | .577 |
  | model-only + .3*rr | .580 | .589 |
- be2: continue be1 adapter, lr 8e-5, B=40, 2 hard negs/query, 50% ANCE negatives mined with be1 (ranks 2-30), 437 steps (~1.6 ep). dense val R@10 .503 (GPU) / .509 (CPU), dev .521 (be1 .479)
- hyb2 (be2):
  | BM25 | dev .342 | val .360 |
  | BM25+struct+pop | .425 | .426 |
  | dense | .521 | .509 |
  | kNN via model | .238 | .227 |
  | dense+kNN | .526 | .525 |
  | dense+kNN+struct+pop (no BM25) | .564 | .566 |
  | dense+BM25 | .528 | .515 |
  | HYBRID all | .562 | .579 |  w: d1 knn3 b3 sfp.3 sd.1 pop.3 near3
  bootstrap val: dense-BM25 +.150 [.103,.195]; model+struct - BM25+struct +.139 [.099,.181]; hybrid - BM25+struct +.153 [.119,.190]; hybrid - model+struct +.014 [-.009,.038]
  breakdown hit@10: other-file/used-in-train (426): BM25 .136, BM25+st .134, dense .312, hybrid .329; other/never-used (104): .269 .144 .250 .231; same/never (277): .578 .805 .610 .827; same/used (42): .548 .786 .714 .905
- rr2: continue rr1 (skip its 3300 queries), lr 7e-5, 1700 s (729 steps), be2 candidates; alpha tuned on all 351 dev goals. K=30.
  | hybrid stage1 | dev .562 | val .579 |
  | model-only stage1 | .564 | .566 |
  | hybrid top30 -> rr only | .581 | .629 (R@1 .226) |
  | hybrid + 1*rr | .604 | .636 (R@1 .229 R@5 .507 R@20 .740) |
  | model-only top30 -> rr only | .590 | .630 |
  | model-only + .75*rr | .597 | .636 (R@1 .232 R@5 .518 R@20 .716) |
  bootstrap: hybrid+rr - hybrid +.056 [.033,.081]; model+rr - model +.070 [.050,.093]; hybrid+rr - model+rr -.0004 [-.018,.016]
  in-pool breakdown hit@10 (hybrid s1 -> hybrid+rr -> model+rr): other/used (271) .517 .642 .653; other/never (59) .407 .475 .458; same/never (267) .858 .884 .869; same/used (42) .905 .905 .881
- predict.py (be2 + hybrid w [1,3,3,.3,.1,.3,3] + rr2 alpha 1, K 30) end-to-end on val: R@1 .2315 R@5 .5091 R@10 .6341 R@20 .7322, 184 s wall. val has 6 goals with duplicate names (2 names x3) -> outputs are positional.
- zero-shot (no training, last-token emb): base .228 (centered .247); slept comb .235 (centered .244)  -> generative sleep did not change retrieval geometry; contrastive training -> .509
- rr3: continue rr2 (skip 6300), lr 5e-5, 1600 s, eval K in {30, 50}.
