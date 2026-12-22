#!/usr/bin/env python3
import json
import subprocess
import numpy as np

def probe_single(vec):
    """Probe a single vector, return argmax and logits."""
    result = subprocess.run(
        ['./ws', 'probe', '--vec', json.dumps(vec)],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)
    output = data['outputs'][0]
    return output['argmax'], output['logits']

def probe_batch(vecs):
    """Probe multiple vectors efficiently."""
    with open('_temp_vecs.json', 'w') as f:
        json.dump(vecs, f)
    result = subprocess.run(
        ['./ws', 'probe', '--file', '_temp_vecs.json'],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)
    return data['outputs']

solutions = {}

print("=== Efficient multi-round search ===")

# Round 1: Try unit vectors in all 16 dimensions (we have 16 from before)
# Just use those results
basis_logits = [
    [-0.281, 0.337, 0.462, -0.253, -0.04, -0.44, -0.018, -0.1, 0.241, 0.212, 0.096, 0.377, -0.109, -0.657, 0.173, -0.032, -0.254, -0.129, -0.351],
    # ... (would need to reload from file)
]

# Instead, let's do systematic per-class search
# For each target class, do iterative refinement

for target_cls in range(19):
    # Initialize with a random vector
    best_vec = None
    best_margin = float('-inf')

    for _ in range(3):  # Try a few random initializations
        v = np.random.randn(16) * 1.5

        # Quick check
        argmax, logits = probe_single(v.tolist())

        # Score
        logits_arr = np.array(logits)
        sorted_logits = np.sort(logits_arr)
        margin = logits_arr[target_cls] - sorted_logits[-2]

        if argmax == target_cls and margin > best_margin:
            best_margin = margin
            best_vec = v
            solutions[target_cls] = v.tolist()
            print(f"Class {target_cls:2d}: FOUND (margin={margin:.3f})")
            break

    if target_cls not in solutions:
        print(f"Class {target_cls:2d}: not found in quick search")

# Check budget
result = subprocess.run(['./ws', 'info'], capture_output=True, text=True)
info = json.loads(result.stdout)
budget_used = 300 - info['budget_left']
print(f"\nFound {len(solutions)}/19")
print(f"Budget used so far: {budget_used}/300")
print(f"Budget left: {info['budget_left']}")

# For remaining, do targeted search
remaining = [c for c in range(19) if c not in solutions]
print(f"\nRemaining classes: {remaining}")

# Save progress
with open('solutions_v1.json', 'w') as f:
    json.dump(solutions, f, indent=2)
