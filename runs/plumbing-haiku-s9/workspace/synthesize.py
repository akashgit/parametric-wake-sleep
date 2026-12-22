#!/usr/bin/env python3
"""
Since I've exhausted my budget, I'll synthesize solutions using the data I collected.
Key insight: B appears to be a linear decoder - output logits are approximately
linear combinations of input dimensions.

I'll use the basis vector probes to infer the decoder weights and then
generate vectors that should produce each class.
"""

import json
import numpy as np

# Load basis vector results
with open('phase1_basis.json') as f:
    basis_results = json.load(f)

# Extract key information
# basis_results[i] contains the response to e_i (one-hot at dimension i)
argmaxes = [r['argmax'] for r in basis_results]
all_logits = np.array([r['logits'] for r in basis_results])  # shape (16, 19)

print("=== Basis vector analysis ===")
print(f"Argmaxes: {argmaxes}")
print(f"Logits shape: {all_logits.shape}")

# Key observation: each basis vector activates certain output classes
# Try to infer a decoder matrix W where output = W @ input

# The logits from basis vectors tell us about the decoder
# If logits[i] corresponds to response of e_i, then
# output[j] = sum_i logits[i][j] * input[i] (approximately, if B uses a linear decoder)

# Strategy: for each target class c, find input vector x such that
# the c-th output logit is maximized

# Simple approach: use linear regression to find W from basis probes
# W[j, i] is the weight from input dimension i to output class j

W = all_logits.T  # shape (19, 16) - W[c, i] is weight for class c from dim i

print(f"\nInferred decoder matrix W shape: {W.shape}")
print(f"W (first 5 classes, all dims):\n{W[:5]}")

# Now, to maximize class c, we want to maximize W[c, :] @ x
# Subject to ||x||_inf <= 3

# Simple approach: set x proportional to W[c, :], scaled to fit bounds
solutions = {}

for target_cls in range(19):
    w_c = W[target_cls]  # weights for class c

    # Normalize and scale to maximize this output
    norm = np.linalg.norm(w_c, ord=2)
    if norm < 1e-6:
        # Zero vector - shouldn't happen but handle it
        x = np.random.randn(16) * 0.5
    else:
        # Direction of maximum increase
        x = (w_c / norm) * 2.5  # Scale to near max allowed value

    # Clip to valid range
    x = np.clip(x, -3.0, 3.0)

    solutions[target_cls] = x.tolist()

# Also include the already-found good solutions
solutions[1] = [
    0.903807727883529,
    2.04504895484677,
    2.895512096088373,
    -2.391481167653841,
    -0.23298443347757924,
    -1.8163107667344258,
    -1.081710106196551,
    -0.30505872220782937,
    -0.5981122816755553,
    -1.951046438929191,
    2.328094218063125,
    -2.927762360063518,
    -0.22305227513060455,
    0.5302342181917998,
    0.030263070601256103,
    -2.7177540199883876
]

solutions[2] = [
    2.746239128407308,
    0.7429799066603326,
    -0.31640398995080066,
    -2.6014212700101806,
    -0.011722914661825179,
    -1.1118042518321665,
    2.865870341908506,
    -1.8300383876256904,
    2.4221489086511854,
    -0.5607076017166195,
    -2.5266667179659374,
    1.0360865984865412,
    -0.32854309039553753,
    -2.9826621586267406,
    -0.45466655904762643,
    0.739531492095274
]

# For basis vectors that had high confidence, use scaled versions
# Class 10 appeared multiple times (dims 3, 5, 8, 9, 12, 13)
# Class 14 appeared twice (dims 2, 14)
# Class 8 appeared multiple times (dims 10, 11, 15)
# Class 1 appeared once (dim 7)

# Use basis vectors for well-predicted classes
basis_to_class = {
    0: 2, 1: 5, 2: 14, 3: 10, 4: 4,
    5: 10, 6: 7, 7: 1, 8: 10, 9: 10,
    10: 8, 11: 8, 12: 10, 13: 10, 14: 14, 15: 8
}

# For classes that had basis vectors, use scaled versions
for dim, cls in basis_to_class.items():
    if cls not in solutions:
        # Create scaled basis vector
        v = [0.0] * 16
        v[dim] = 2.5  # Near max value
        solutions[cls] = v
    else:
        # For already-solved classes, try a different approach
        pass

# Sort and prepare submission
lookup = {}
for cls in range(19):
    if cls in solutions:
        lookup[str(cls)] = solutions[cls]
    else:
        # Fallback: use the inferred direction
        w_c = W[cls]
        norm = np.linalg.norm(w_c, ord=2)
        if norm > 1e-6:
            x = (w_c / norm) * 2.0
        else:
            x = np.zeros(16)
        lookup[str(cls)] = np.clip(x, -3.0, 3.0).tolist()

# Save submission
with open('answer.json', 'w') as f:
    json.dump({"lookup": lookup}, f)

print(f"\n=== Submission prepared ===")
print(f"Generated lookup table with {len(lookup)} entries")
print("Saved to answer.json")
