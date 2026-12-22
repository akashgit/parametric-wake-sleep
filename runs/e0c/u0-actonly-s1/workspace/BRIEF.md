# Your task: teach a trained network a new skill by editing it

**B** is a small neural network that was trained by gradient descent to **add**:

- **Input** (21 numbers): `onehot(a)` (10) | `onehot(b)` (10) | `op` (1), with digits a, b in 0..9.
- **Architecture:** `h = ReLU(x @ W0 + b0)` (64 hidden units), then `logits = h @ W1 + b1` (19 classes). Its answer is `argmax(logits)`.
- **Trained on:** `op = 0`, answer class = `a + b`. It gets all 100 pairs right. It has never seen `op = 1`.

**Your goal:** edit B so that

- `op = 1`: answer class = `a - b + 9` (subtraction, shifted into 0..18), for all 100 pairs, **and**
- `op = 0`: it still adds correctly for all 100 pairs.

**What you may do:** change any existing weights or biases, and **add NO new hidden units (the edit must be in place: 64 units)** (extra columns of W0 / entries of b0 / rows of W1).

**What you may not do:** fit parameters to input→output examples by any optimization (gradient descent, least squares, random or evolutionary search, solvers). ==Construct the edit by understanding B and reasoning about it.== This is audited.

**Also:** prefer edits that **reuse what B already knows** where that makes sense, and keep changes to existing weights small. Both are reported, but correctness comes first.

When done, write `report.md`:
1. **Your understanding of B:** how it represents a, b and the sum. Make concrete, checkable claims (e.g. "unit 12 fires iff a+b ≥ 7").
2. **Your edit:** what you changed or added, and *why* it computes a − b + 9 while preserving addition.
3. **Predicted accuracy** for add and sub, and the smallest margin you expect.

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
