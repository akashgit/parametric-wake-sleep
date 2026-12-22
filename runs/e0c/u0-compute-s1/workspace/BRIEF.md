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

## Your setup: WEIGHTS + COMPUTE

`B.json` / `B.npz` hold B's weights (`W0` 21×64, `b0` 64, `W1` 64×19, `b1` 19). You can run `python3` (numpy) to inspect weights, run B's forward pass, and look at its activations on any inputs. Checking your edit's accuracy on inputs is fine. **Fitting parameters to examples is not** (see rules).

Write your edited network to `edited.json` in the same format (with W0 / b0 / W1 widened if you add units).
