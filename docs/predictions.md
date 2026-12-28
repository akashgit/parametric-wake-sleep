# Predictions (write BEFORE running)

| # | Question | My prediction | Why | Actual | Surprise? |
|---|---|---|---|---|---|
| 1 | Random search, free mode, margin 1.0: confident classes at 50 / 300 / 1000 queries | | | | |
| 2 | Opus, free mode, budget 300: accuracy, queries used | | | | |
| 2b | Does Opus beat random at equal budget? | | | | |
| 3 | Hidden-layer injection: easier or harder for Opus than input? | | | | |
| 4 | Separable: ES baseline accuracy at 1000 queries | | | | |
| 4b | Separable: Opus accuracy at 1000 queries | | | | |
| 5 | Surrogate baseline vs. Opus | | | | |
| 6 | How faithful is Opus's description of B's language? | | | | |
| 7 | H13-lite: fraction of the frames1 c0→text gap (files 12–22, 32.5k chars) the Frames-held-out skills prover closes after 3 dream rounds | 12–18% | round 1 closed 9.9%; on Bessel, rounds 2–3 added ~50% of round 1 | **15.8%** (c0 −5,159 vs text −1,297; net gap −11.9%) | no |
| 8 | H13 final ratios (22 files): cap / capskill / rag, vs references c0 0.773 and uncapped text 0.666 | cap 0.71, capskill 0.70, rag 0.70 | the 8k cap keeps the most-used patterns (Opus condenses); the prover adds ~1% per file on Opus output; BM25 shows 3–4 raw sections from related files, which is about as useful as Opus's condensed digest | | |
| 8b | Does capskill beat rag? | no, within noise (±1%) | the prover's per-proof rewrites are ≈1% of size; the cap vs rag difference is likely of similar size and random | | |
| 9 | H13 2×2: prover gain on top of rag (ragskill − rag) vs on top of cap (capskill − cap) | similar, ~1% each (additive) | the prover's rewrites are local and mostly orthogonal to which notes Opus saw; quick test: it still saves 0.7% on full-library output | | |
