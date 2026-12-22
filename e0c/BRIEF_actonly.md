
## Your setup: ACTIVATIONS ONLY (no weights)

**You can't see B's weights.** You can only probe it:

```
./e0c probe --file vecs.json   # list of 21-d input vectors (any real values) -> hidden activations (64) + logits (19); 1 query per vector
./e0c info                     # budget, shapes
./e0c submit --file patch.json # FINAL, once
```

Budget: **300 probe vectors.** You may use `python3` (numpy) to analyze what you've seen.

Submit a **patch** (you can't see the weights, so you describe changes relative to them):

```json
{"add_units": {"w_in": [[21 numbers], ...], "b": [...], "w_out": [[19 numbers], ...]},
 "delta": {"W0": [[i, j, value], ...], "b0": [[j, value], ...], "W1": [[j, c, value], ...], "b1": [[c, value], ...]}}
```

`delta` entries are **added** to the existing weights (sparse; both sections are optional). The submission returns the score.
