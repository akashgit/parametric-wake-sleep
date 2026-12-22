#!/usr/bin/env python3
import json
import subprocess
import numpy as np
from pathlib import Path

def probe_vec(vec):
    """Probe a single vector, return logits and argmax."""
    result = subprocess.run(
        ['./ws', 'probe', '--vec', json.dumps(vec)],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)
    return {
        'vec': vec,
        'logits': data['logits'],
        'argmax': data['argmax'],
        'top_logit': max(data['logits']),
        'margin': max(data['logits']) - sorted(data['logits'])[-2]
    }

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

# Start: probe basis vectors
print("=== Probing basis vectors (one-hot) ===")
basis_vecs = [[0]*16 for _ in range(16)]
for i in range(16):
    basis_vecs[i][i] = 1.0

results = probe_vecs(basis_vecs)
for i, r in enumerate(results):
    logits = r['logits']
    top = max(logits)
    runner_up = sorted(logits)[-2]
    margin = top - runner_up
    print(f"e_{i}: argmax={r['argmax']}, top_logit={top:.3f}, margin={margin:.3f}")

# Analyze patterns
print("\n=== Analysis ===")
argmaxes = [r['argmax'] for r in results]
print(f"Argmaxes: {argmaxes}")

# Save results for analysis
with open('phase1_basis.json', 'w') as f:
    json.dump(results, f, indent=2)

print(f"\nQueries used so far: 16")
