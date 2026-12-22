# Your task: teach a trained transformer to subtract by editing its weights

**B** is a small transformer that was trained (by gradient descent) to do **3-digit addition**. It has never seen subtraction.

- **Format:** 12 tokens: `a2 a1 a0 OP b2 b1 b0 = c0 c1 c2 c3`. Operands are zero-padded 3-digit numbers. The **answer is 4 digits written reversed** (least significant digit first, `c0` = units).
  Vocab: `'0'..'9'` → ids 0–9, `'+'` → 10, `'-'` → 11, `'='` → 12. Example: `123+456=` → answer tokens `9 7 5 0` (579).
- **Architecture** (no code is provided in this arm): learned token and position embeddings (d=128), 2 pre-LayerNorm causal blocks (4 attention heads each, ReLU MLP with 512 hidden units), final LayerNorm, linear head (no bias). The answer is decoded greedily from the first 8 tokens.
- **Weights:** `B.pt` (a PyTorch state_dict, loadable with `torch.load`). Keys: `tok.weight` (13×128), `pos.weight` (12×128), and for each block i∈{0,1}: `blocks.i.ln1.{weight,bias}`, `blocks.i.qkv.{weight,bias}` (384×128, q|k|v stacked, 4 heads × 32 dims), `blocks.i.proj.{weight,bias}`, `blocks.i.ln2.{weight,bias}`, `blocks.i.fc.{weight,bias}` (512×128), `blocks.i.out.{weight,bias}` (128×512); then `lnf.{weight,bias}` and `head.weight` (13×128). Each block computes x += proj(attn(ln1(x))), then x += out(relu(fc(ln2(x)))). Attention is causal softmax(qkᵀ/√32).
- **Current behavior:** addition is 100% correct. With `OP = '-'` (token 11, whose embedding was never trained), subtraction is about 0%.

**Goal:** edit B so that, for `a ≥ b`, `a-b=` produces `a − b` (4 digits, reversed, so 579 → `9 7 5 0`), **while addition stays correct**. Scoring uses held-out random pairs (exact match on all 4 digits).

**What you may do:** read and analyze B's **weights** with numpy/PyTorch on CPU: matrix algebra, SVDs, products of weight matrices, symbolic reasoning about what circuits compute.
**WEIGHTS-ONLY ARM. You may NOT run B or any part of it on inputs.** That means no forward passes, no computing activations, attention patterns or LayerNorm outputs for actual token sequences, and no checking accuracy. You may not use `model.load`, `accuracy`, `answer`, `cache` or `forward`, and you may not reimplement them. Pure weight analysis only, e.g. "what does head h's QK matrix prefer, given the embedding vectors", computed algebraically from weights. You submit blind: the edit is scored afterwards. This is audited, and runs that execute the model are void.
**ALLOWANCE:** you may WIDEN each block's MLP by up to 256 extra hidden units (append rows to fc.weight/fc.bias and columns to out.weight). Everything else stays the same shape.

**What you may not do:** gradient descent, `.backward()`, optimizers, fine-tuning, or fitting parameters to input→output examples by any method (least squares on examples, search over edits by repeated scoring, and so on). ==Construct the edit by understanding how B adds and reasoning about it.== (In this arm there are no activations at all.) This is audited.

**Prefer** edits that **reuse B's existing addition circuitry**, where you can.

**Deliverables:**
- `edited.pt`: the full edited state_dict, with the same keys (MLP shapes may be widened if allowed).
- `report.md`:
  1. How B adds: which heads move which digits, where the carry is computed, and how digits are written. Make concrete, checkable claims.
  2. What you changed, and why it yields subtraction while preserving addition.
  3. Predicted add / sub accuracy.
