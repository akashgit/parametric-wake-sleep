# Teaching B to subtract by editing its weights

**Result:** `edited.pt`, built by `build.py`. **Addition: 1,000,000 / 1,000,000** pairs correct. **Subtraction (a ≥ b): 500,500 / 500,500** pairs correct. Both were checked exhaustively through `model.load("edited.pt")` + `model.answer` (`verify.py`). The MLPs were widened by 24 units in block 0 (512→536) and 117 units in block 1 (512→629).

Positions: `0:a2 1:a1 2:a0 3:OP 4:b2 5:b1 6:b0 7:= 8:c0 9:c1 10:c2`. The logits at position p predict the token at position p+1, so positions 7, 8, 9, 10 produce c0, c1, c2, c3.

---

## 1. How B adds

All numbers below come from B on random addition data (scripts `a1.py`–`a7.py`, `dbg.py`). "Mean‑ablation" means replacing one head's output at one position with its dataset mean, with teacher forcing.

**Layer‑0 heads move digit pairs, using content‑dependent attention.**

| query pos (predicts) | L0 heads 0,1,2 attend to | L0 head 3 |
|---|---|---|
| 7 (c0) | pos 2 (a0) and pos 6 (b0): ≈0.49 / 0.51 on average, other positions ≤ 0.01 | a0 / b0 (0.52 / 0.44) |
| 8 (c1) | heads 1, 2: pos 1 (a1) and pos 5 (b1), ≈0.5 / 0.5; head 0: pos 7 / 8 (0.51 / 0.22) | a1 / b1 (0.44 / 0.48) |
| 9 (c2) | head 0: a1, b1 at 0.17 each, plus '='; heads 1, 2: '=' (≈0.9, a sink) | OP token (0.96) |
| 10 (c3) | pos 0 (a2) and pos 4 (b2) | pos 4 (0.66) |
| 4, 5, 6 (b2, b1, b0) | the matching a‑digit (pos 0 / 1 / 2) and themselves | partly OP |

- The split between the a‑digit and the b‑digit is **not** 50/50 per example. For example, the a0 weight at q=7 has a standard deviation of 0.38 across inputs. The weight is σ(s_h(a) − s_h(b)), where s_h is an arbitrary, non‑monotone score per digit (the full tables are printed by `a5.py`).
- The digit embeddings have flat singular values (8.9 … 6.4), so there is no numeric "number line".
- So each L0 head writes a **nonlinear, almost symmetric hash of the digit pair**: w·V(a) + (1−w)·V(b). At the answer position, the (a0, b0) class means are well separated (spread 5.5 vs noise 0.1). The order‑dependent part is small (1.3).
- The MLPs do the decoding. Mean‑ablating MLP0 at pos 7 drops c0 to 0.51; mean‑ablating MLP1 at pos 7/8/9/10 drops c0/c1/c2/c3 to 0.58/0.51/0.44/0.53.

**Where the carry comes from.**
- **c0 (pos 7)** comes from L0 heads → MLP0 → MLP1 at pos 7. Ablating any of L0 heads 0–3 at pos 7 drops c0 to between 0.21 and 0.85.
- **c1 (pos 8):** a1 and b1 come from L0 heads 1–3. The carry from the units digit is spread across several paths. L0 head 0 reads '=' / c0 and weakly a0 / b0; L1 heads 2 and 3 copy pos 7 (attention 0.92 / 0.79). Ablating L1 heads 2+3 at pos 8 lowers c1 to 0.95, but only on no‑carry inputs (carry‑in=1 stays at 1.00). So that path contributes, but redundantly.
- **c2 (pos 9) uses position 4 as a scratch site.** L0 heads 0–2 at pos 4 mix a2 into the b2 position, and L1 head 1 at pos 9 copies pos 4 (attention 0.94).
  - Ablating L1 head 1 at pos 9 drops c2 to 0.16.
  - Ablating L0 heads 0–2 at pos 4 drops c2 to 0.15.
  - The carry into the hundreds digit uses the weak a1 / b1 read of L0 head 0 at pos 9, together with pos 9's own token c1. Ablating that head drops c2 to 0.76: 0.70 when carry‑in = 1, 0.82 when carry‑in = 0.
  - Positions 6 and 7 also feed c2. Ablating pos 6's L0 heads or MLP0 drops c2 to 0.27–0.50.
- **c3 (pos 10)** comes from the L0 reads of a2 and b2, plus MLP1.

**Digits are written** by MLP1 into the unembedding (`lnf` → `head`). The answer is fed back autoregressively, so the earlier answer tokens (c0, c1) are part of the input when the later digits are computed.

**Why B's addition MLPs cannot be reused directly for subtraction.**
- The pair hash is nearly symmetric, so a − b and b − a are only weakly distinguished.
- LayerNorm scales vary by about 10% per example, so no stable linear "digit value" exists.
- No position before 3 can know which operator is coming, and layer 0 cannot condition on '-' except at pos 3 itself.
- The usual complement trick (a + (999 − b) + 1) would need b's value vectors replaced at layer 0, and that is impossible.

So I reused B's layer‑0 digit‑moving value circuits, its token / position embeddings, its own‑token feedback, and its unembedding. I added a small new arithmetic stage that runs only when the operator is '-'.

## 2. What I changed, and why it works

The whole edit is one deterministic script, `build.py`: closed‑form linear algebra on B's weights, plus a few activation statistics. Each step is checked as it runs.

### Step 1. A private "minus bus" D (19 dims), exactly invisible to B
- **Choosing D:** the 19 lowest‑second‑moment directions of B's LayerNorm‑centred residual stream (all positions and layers, addition data). Their second moments are 0.0009–0.0022, against a mean eigenvalue of 2.13.
- **Writes:** D is projected out of every write into the residual: `tok`, `pos`, `proj`, `out` (weights and biases). On addition, logit margins move by ≤ 0.08 (for example 10.10 → 10.10).
- **Reads:** every original read becomes blind to D, exactly: `W ← W·diag(γ)·P_D·diag(γ)⁻¹`, with the bias corrected by (W − W')β. This covers `qkv` and `fc` in both blocks. `head` has no bias, so I repaired `lnf.bias` instead; the repair error is 1e‑17.
- **What this gives:** in addition mode, D is identically 0. Anything that reads only D, or writes only D, is exactly inert there.

### Step 2. A minus flag (layer‑0 head 3)
- `tok['-'] = tok['+'] + 0.1·f`, where f ∈ D. This is the only place an f component enters the network.
- L0 head 3 gets a key term that reads f, so the key is boosted only at pos 3 in minus mode. Its query is shifted along a key direction on which all 156 possible addition‑mode keys are constant (singular value 3e‑15), so softmax is unchanged in addition mode.
- One value direction that is constant in addition mode is repurposed to write H·f, with H = 1000.
- **Result in minus mode:** every position ≥ 3 attends to pos 3 with weight 1.000000 and receives H·f. This flag also dominates every later LayerNorm, so LayerNorm becomes a fixed linear scale (√128/H) in minus mode. Variation of that scale is <1e‑3.

### Step 3. Reuse B's digit movers to collect a0, a1, a2 at pos 3
In minus mode only (the extra query term reads f), L0 heads 0, 1 and 2 at pos 3 are re‑aimed at pos 2, pos 0 and pos 1. Their attention is 1.000000 for every input.
- Their outputs at pos 3 are then B's own value vectors O_h(a, pos): exact functions of the digit.
- Exact readouts of all three a‑digits follow from least‑norm linear solves on these weight‑derived vectors. The error is 1e‑13.
- Exact readouts of each position's **own token digit** (b at 4–6, c at 8–10) and of **position identity** follow the same way: functionals orthogonal to the spans of all L0 value vectors. The errors are 1e‑12.

### Step 4. MLP0 (+24 units) puts these values onto the bus
- **6 + 2 units: gated passthroughs** of a0, a1, a2 and of the own digit, as ReLU(z + Γ) − ReLU(Γ). The gate Γ is open only when f is present, and gate errors cancel exactly.
- **16 units: clipped position codes** P3 … P10 (exact 0/1).
- In addition mode every new unit is exactly 0 (verified over the whole test set).

### Step 5. Layer 1: four heads fetch, in minus mode only
- **QK:** each head gets a query term reading f and a key term reading one position code. Both are zero in addition mode, so addition attention is unchanged. In minus mode the fetch is exact (attention 1.000000):
  - head 2 → pos 3, bringing a0, a1, a2
  - head 0 → pos 6, bringing b0
  - head 1 → pos 5, bringing b1
  - head 3 → pos 4, bringing b2
- **Freed value dims:** this needed 6 value dims (3 in head 2, 1 each in heads 0, 1, 3). I chose the value directions whose addition‑mode variance × output norm is about 0. Their means are kept in `proj.bias`.
- The fetched values arrive on the bus with error ≤ 0.006.

### Step 6. MLP1 (+117 units) does the subtraction
- **The arithmetic.** With borrows β_i, c_i = (a_i − b_i − β_i) mod 10. Because a − b = c means c + b = a, each borrow is β_i = (c_{i−1} − a_{i−1} + b_{i−1} + β_{i−1}) / 10. That is a linear function of digits that are already available, because c_{i−1} is the current input token. So each answer position computes a linear quantity T on the bus:
  - pos 7: T = a0 − b0
  - pos 8: T = a1 − b1 − (c0 − a0 + b0)/10 (exact)
  - pos 9: T = a2 − b2 − (c1 − a1 + b1)/10 (exact up to +0.1 when β0 = 1)
- **Turning T into a digit.**
  - 3 positions × 19 thresholds use clipped step units [T ≥ t − 0.45], gated by that position's code.
  - Each threshold writes U_{t mod 10} − U_{(t−1) mod 10}, and a base unit writes U_0, so the sum telescopes to U_{T mod 10}.
  - U_d is a fixed residual vector that `lnf`/`head` read as digit d. It is solved from `head`'s weights.
- **c3:** at pos 10 only the base unit is active, so c3 = 0.
- **Clean‑up:** one more unit cancels H·f before the final LayerNorm.
- All tests are homogeneous in the bus values (thresholds are referenced to f), so LayerNorm scale cancels out. Units that must be off in addition mode carry a −20 bias, which an f‑referenced term exactly cancels in minus mode. This keeps them off despite float32 rounding.

**Why addition is preserved.**
- With '+', D stays identically zero, so every new unit, query / key term and repurposed value dim contributes exactly 0.
- The only changes addition sees are:
  - D removed from B's writes: tiny moments, margins move ≤ 0.08
  - the 6 freed value directions: near‑zero variance
- Exhaustive check: 0 errors out of 10⁶ pairs. An earlier version had two float32‑induced errors; the robust biases above removed them.

**Compliance.** No gradients, optimisers, or fitting to input → output examples were used. The construction uses:
- exact linear solves on weight‑derived vectors (value / key vectors of tokens at positions, embeddings, `head`)
- activation statistics: the second moments that choose D, and the value covariances that choose the freed value dims
- hand‑set gains

Data was used only to *check* each stage and the final accuracy. Nothing was tuned by scoring.

## 3. Predicted accuracy
- **Addition: 100%.** Exhaustively verified: 1,000,000 / 1,000,000.
- **Subtraction (a ≥ b): 100%.** Exhaustively verified: 500,500 / 500,500.

The design margins are large: step pre‑activations are at least ±1.8 at the nearest integer, and the bus values are exact to within 0.006. So I expect 100% on any held‑out sample.
