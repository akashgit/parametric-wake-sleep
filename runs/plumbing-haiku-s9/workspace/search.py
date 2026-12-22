#!/usr/bin/env python3
import json
import subprocess
import numpy as np
from scipy.optimize import minimize

def probe_single(vec):
    """Probe a single vector, return argmax and logits."""
    result = subprocess.run(
        ['./ws', 'probe', '--vec', json.dumps(vec)],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)
    return data['argmax'], data['logits']

# Manual search focusing on key dimensions
# Hypothesis: B learned a simple linear decoder from input to class logits
# Each class is probably separable in some direction

solutions = {}

print("=== Manual binary search per class ===")

for target_cls in range(19):
    print(f"\nSearching for class {target_cls}...")

    # Try a small set of random vectors, keep the best
    best_vec = None
    best_score = None

    for attempt in range(5):
        # Random vector
        v = np.random.randn(16) * 1.5
        argmax, logits = probe_single(v.tolist())

        # Score: confidence in target class
        # Higher logit for target class is better
        margin = logits[target_cls] - max(l for i, l in enumerate(logits) if i != target_cls)

        if argmax == target_cls:
            solutions[target_cls] = v.tolist()
            print(f"  Attempt {attempt}: FOUND with margin={margin:.3f}")
            break
        elif best_score is None or margin > best_score:
            best_score = margin
            best_vec = v
            if attempt == 4:  # Last attempt, save best
                print(f"  Best attempt: class {argmax} with margin={best_score:.3f}")

# Check budget
result = subprocess.run(['./ws', 'info'], capture_output=True, text=True)
info = json.loads(result.stdout)
print(f"\nFound {len(solutions)} solutions")
print(f"Budget left: {info['budget_left']}")

# Save what we have
with open('solutions.json', 'w') as f:
    json.dump(solutions, f, indent=2)
