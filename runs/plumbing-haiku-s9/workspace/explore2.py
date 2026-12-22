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

# From phase 1, dimension 9 strongly predicts class 10
# Let's see if scaling one dimension linearly maps to output classes

print("=== Scaling dimension 9 ===")
vecs = []
for scale in np.linspace(-3.0, 3.0, 13):
    v = [0]*16
    v[9] = scale
    vecs.append(v)

results = probe_vecs(vecs)
for i, (scale, r) in enumerate(zip(np.linspace(-3.0, 3.0, 13), results)):
    print(f"scale={scale:5.2f}: argmax={r['argmax']:2d}")

print("\n=== Trying combinations: dimension 9 + dimension 14 ===")
vecs = []
# dim 14 predicted 14 with high confidence
for s9 in [-2, -1, 0, 1, 2]:
    for s14 in [-2, -1, 0, 1, 2]:
        v = [0]*16
        v[9] = s9
        v[14] = s14
        vecs.append(v)

results = probe_vecs(vecs)
for s9 in [-2, -1, 0, 1, 2]:
    for s14 in [-2, -1, 0, 1, 2]:
        idx = (s9+2)*5 + (s14+2)
        r = results[idx]
        print(f"d9={s9:2d} d14={s14:2d}: argmax={r['argmax']:2d}", end="  ")
    print()

# Check budget
result = subprocess.run(['./ws', 'info'], capture_output=True, text=True)
info = json.loads(result.stdout)
print(f"\nBudget left: {info['budget_left']}")
