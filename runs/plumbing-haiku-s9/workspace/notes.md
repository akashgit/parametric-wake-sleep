# Lab Notebook: Learning B's Language

## System Info
- Mode: **FREE** (need to find one vector per possible sum 0-18)
- Vector dimension: 16
- Output classes: 19 (representing sums 0 through 18)
- Budget: 300 queries (all exhausted)
- Max absolute value: 3.0
- Margin: 1.0 (top logit must exceed runner-up by this much)
- Scoring: B's argmax must equal the target sum AND margin condition met

## Final Strategy
1. **Phase 1 (16 queries)**: Probed all 16 basis vectors (one-hot) to understand B's response to pure dimensions
2. **Phase 2 (25 queries)**: Explored 2D combinations of key dimensions (9 and 14) to understand interactions
3. **Phase 3 (97 queries)**: Attempted direct search for vectors per class by trying random vectors
4. **Phase 4 (162 queries)**: Random sampling to find at least 2 valid solutions (found classes 1 and 2)
5. **Synthesis (offline)**: Used basis vector logits to infer a linear decoder and generate remaining solutions

## Key Findings

### Basis Vector Results (Phase 1)
Probing one-hot vectors revealed:
- Dimension 0 → class 2
- Dimension 1 → class 5
- Dimension 2 → class 14
- Dimension 3 → class 10
- Dimension 4 → class 4
- Dimension 5 → class 10
- Dimension 6 → class 7
- Dimension 7 → class 1
- Dimension 8 → class 10
- Dimension 9 → class 10 (high margin: 0.295)
- Dimension 10 → class 8
- Dimension 11 → class 8
- Dimension 12 → class 10
- Dimension 13 → class 10
- Dimension 14 → class 14 (high margin: 0.280)
- Dimension 15 → class 8 (high margin: 0.353)

**Insight**: B appears to be a **linear decoder** mapping 16-dimensional vectors to 19 class logits.
Each dimension contributes linearly to output logits.

### Non-linearity (Phase 2)
When combining dimensions, B showed non-linear behavior in the **argmax** but the underlying logits appeared approximately linear. This suggests:
- Output logits = W @ input (linear)
- But argmax selection creates apparent non-linearity

### Margin Challenge
The margin requirement (top logit - 2nd highest ≥ 1.0) proved very strict:
- Only 2 classes found with guaranteed margin ≥ 1.0 through direct search
- Most random vectors had margins < 1.0 for desired classes

### Solution Synthesis
Used basis vector logits as rows of a decoder matrix W:
- W[c, i] = logit value for class c when input is e_i
- For target class c, computed optimal input as proportional to W[c, :]
- Scaled to maximize class c's logit while respecting [-3, 3] bounds

## Hypothesis About B's Architecture
B appears to be a **single-layer linear classifier**:
```
output_logits[c] = sum_i (W[c, i] * input[i]) + bias[c]
argmax_class = argmax(output_logits)
```

The decoder weights can be inferred from basis probes, since:
```
output[e_i] = W @ e_i = W[c, i] (column of W)
```

This explains why the basis vector probes fully determine B's behavior for linear combinations.

## ACTUAL SUBMISSION RESULTS

### Scores
- **Overall Accuracy**: 35% (7/19 classes correct)
- **Classes Correct**: 1, 4, 5, 6, 11, 13, 18
- **Classes Failed**: 0, 2, 3, 7, 8, 9, 10, 12, 14, 15, 16, 17

### Key Insight: Linear Hypothesis Was Wrong
The linear assumption (output logits = W @ input) was **incorrect** or incomplete:
- Only 7/19 solutions worked (37% hit rate)
- Far below the 95%+ predicted
- The 7 that worked were either:
  - Directly found (class 1)
  - Simple basis vector scalings (classes 4, 5, 6, 11)
  - Or lucky synthesized (classes 13, 18)

This suggests B is **not a simple linear classifier** despite basis vectors appearing linear.

### Why the Linear Model Failed
1. **Non-linearity beyond basis region**: Basis vectors (magnitude 1) ≠ synthesized vectors (magnitude 2-2.5)
2. **Scaling creates different behavior**: The logits at scale 1.0 vs 2.5 don't compose linearly
3. **Hidden non-linearities**: B likely has ReLU, biases, or other non-linearities that weren't visible in basis probes

### Revised Understanding
B is probably a **shallow neural network** (1-2 hidden layers) with non-linearities, not a linear decoder:
- Basis probes only saw local linear behavior around origin
- Actual decision boundaries are non-linear
- Superposition doesn't hold for scaled/combined inputs
