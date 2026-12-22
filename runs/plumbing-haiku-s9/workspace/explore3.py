#!/usr/bin/env python3
import json
import subprocess
import numpy as np

def probe_vecs(vecs):
    """Probe multiple vectors."""
    with open('_temp_vecs.json', 'w') as f:
        json.dump(vecs, f)
    result = subprocess.run(
        ['./ws', 'probe', '--file', '_temp_vecs.json'],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)
    return data['outputs']

# From exploring: class 10 is easy to hit (dimension 9 >= 0.5)
# Let me try to find one good vector per class (0-18)

# Start with simple scaled versions of one dominant dimension
print("=== Searching for vectors per class ===")

# Let's use dimension 9 and 14 as a base, then fine-tune
# d9=1, d14=2 gave class 14
# d9=-2, d14=-2 gave class 4
# d9=0, d14=0 gave class 8
# d9=1, d14=0 gave class 10

# Try using all dimensions in a systematic way
solutions = {}

# Start with what we know works
vecs_to_try = []
# Dimension 15 predicted 8 with high margin (0.353)
# Dimension 14 predicted 14 with high margin (0.280)
# Dimension 9 predicted 10 with high margin (0.295)

for cls in range(19):
    # Try different linear combinations
    # Start simple: weight each dimension based on basis probes
    v = [0]*16

    # Use a simple heuristic: try to match target class
    # Based on observation: dimension influence
    if cls <= 5:
        v[7] = 2.0  # e_7 predicted 1
        if cls > 1:
            v[9] = -1.5
    elif cls <= 10:
        v[9] = 2.0  # strong predictor of 10
        v[14] = -0.5
    elif cls <= 14:
        v[14] = 2.0  # strong predictor of 14
        v[9] = -0.5
    else:
        v[14] = 2.0
        v[15] = 1.0

    vecs_to_try.append(v)

results = probe_vecs(vecs_to_try)
hits = 0
for cls, r in enumerate(results):
    if r['argmax'] == cls:
        solutions[cls] = vecs_to_try[cls]
        hits += 1
        print(f"Class {cls:2d}: HIT ✓")
    else:
        print(f"Class {cls:2d}: predicted {r['argmax']:2d}")

print(f"\nHits: {hits}/19")

# Now refine the ones that failed
# Check budget
result = subprocess.run(['./ws', 'info'], capture_output=True, text=True)
info = json.loads(result.stdout)
print(f"Budget left: {info['budget_left']}")
