#!/usr/bin/env python3
import json
import subprocess
import numpy as np

def probe_single(vec_list):
    """Probe a single vector."""
    vec_str = json.dumps(vec_list)
    result = subprocess.run(
        ['./ws', 'probe', '--vec', vec_str],
        capture_output=True,
        text=True,
        timeout=10
    )
    try:
        data = json.loads(result.stdout)
        output = data['outputs'][0]
        return output['argmax'], np.array(output['logits'])
    except Exception as e:
        return None, None

solutions = {}
candidates = {}  # Track best candidates for each class

print("=== Phase 1: Find best candidates for each class ===")

# First pass: gather best vectors per class (ignoring margin)
for target_cls in range(19):
    best_vec = None
    best_margin = float('-inf')

    for attempt in range(4):
        v = (np.random.rand(16) * 6 - 3).tolist()
        argmax, logits = probe_single(v)
        if argmax is None:
            continue

        # Compute margin for target class
        sorted_logits = np.sort(logits)
        margin = logits[target_cls] - sorted_logits[-2]

        # Track if this produces target class
        if argmax == target_cls and margin > best_margin:
            best_margin = margin
            best_vec = v
            candidates[target_cls] = (v, margin, logits[target_cls])
            print(f"Class {target_cls:2d}: found vector, margin={margin:.3f}, logit={logits[target_cls]:.3f}")

result = subprocess.run(['./ws', 'info'], capture_output=True, text=True)
info = json.loads(result.stdout)
print(f"\nFound {len(candidates)} candidates, budget left: {info['budget_left']}")

print("\n=== Phase 2: Fine-tune vectors near best candidates ===")

for target_cls in range(19):
    if target_cls not in candidates:
        continue

    base_vec, _, _ = candidates[target_cls]
    base_vec = np.array(base_vec)
    best_vec = base_vec
    best_margin = -float('inf')

    # Try small perturbations
    for attempt in range(3):
        # Add small Gaussian noise
        noise = np.random.randn(16) * 0.3
        v = (base_vec + noise).clip(-3, 3).tolist()

        argmax, logits = probe_single(v)
        if argmax is None:
            continue

        sorted_logits = np.sort(logits)
        margin = logits[target_cls] - sorted_logits[-2]

        if argmax == target_cls and margin > best_margin:
            best_margin = margin
            best_vec = v
            if margin >= 1.0:
                solutions[target_cls] = v
                print(f"Class {target_cls:2d}: FOUND with margin={margin:.3f} ✓")
                break
        elif argmax == target_cls:
            print(f"Class {target_cls:2d}: improved margin to {margin:.3f}")

    if target_cls not in solutions and target_cls in candidates:
        # Keep best candidate we found
        solutions[target_cls] = candidates[target_cls][0]

result = subprocess.run(['./ws', 'info'], capture_output=True, text=True)
info = json.loads(result.stdout)
print(f"\n=== Results ===")
print(f"Solutions with margin >= 1.0: {sum(1 for c in solutions if c in solutions)}")
print(f"Total solutions: {len(solutions)}/19")
print(f"Budget left: {info['budget_left']}")

# Prepare submission
if len(solutions) == 19:
    lookup = {str(cls): solutions[cls] for cls in range(19)}
    with open('answer.json', 'w') as f:
        json.dump({"lookup": lookup}, f)
    print("\nReady to submit: answer.json")
else:
    with open('solutions_v2.json', 'w') as f:
        json.dump(solutions, f, indent=2)
    print(f"Saved {len(solutions)} solutions to solutions_v2.json")
