# Your task: teach a trained transformer to subtract by editing its weights

**B** is a small transformer that was trained (by gradient descent) to do **3-digit addition**. It has never seen subtraction.

- **Format:** 12 tokens: `a2 a1 a0 OP b2 b1 b0 = c0 c1 c2 c3`. Operands are zero-padded 3-digit numbers. The **answer is 4 digits written reversed** (least significant digit first, `c0` = units).
  Vocab: `'0'..'9'` → ids 0–9, `'+'` → 10, `'-'` → 11, `'='` → 12. Example: `123+456=` → answer tokens `9 7 5 0` (579).
- **Architecture** (`model.py`): learned token and position embeddings (d=128), 2 pre-LayerNorm causal blocks (4 attention heads each, ReLU MLP with 512 hidden units), final LayerNorm, linear head (no bias). The answer is decoded greedily from the first 8 tokens.
- **Weights:** `B.pt` (a PyTorch state_dict). `model.py` has `load()`, a `cache` hook (`model(idx, cache=[])` records residual streams, attention patterns and MLP activations), `make()` to build sequences, and `accuracy()`.
- **Current behavior:** addition is 100% correct. With `OP = '-'` (token 11, whose embedding was never trained), subtraction is about 0%.

**Goal:** edit B so that, for `a ≥ b`, `a-b=` produces `a − b` (4 digits, reversed, so 579 → `9 7 5 0`), **while addition stays correct**. Scoring uses held-out random pairs (exact match on all 4 digits).

**What you may do:** change any weights. Run B and inspect anything: weights, attention patterns, activations. Check your edit's accuracy on examples. Use CPU PyTorch / numpy (the `torch` import is fine).
**ALLOWANCE:** you may WIDEN each block's MLP by up to 256 extra hidden units (append rows to fc.weight/fc.bias and columns to out.weight). Everything else stays the same shape.

**What you may not do:** gradient descent, `.backward()`, optimizers, fine-tuning, or fitting parameters to input→output examples by any method (least squares on examples, search over edits by repeated scoring, and so on). ==Construct the edit by understanding how B adds and reasoning about it.== Computing statistics or directions from activations is fine. This is audited.

**Prefer** edits that **reuse B's existing addition circuitry**, where you can.

**Deliverables:**
- `edited.pt`: the full edited state_dict, loadable with `model.load("edited.pt")` (it infers widened MLP sizes from the shapes).
- `report.md`:
  1. How B adds: which heads move which digits, where the carry is computed, and how digits are written. Make concrete, checkable claims.
  2. What you changed, and why it yields subtraction while preserving addition.
  3. Predicted add / sub accuracy.
