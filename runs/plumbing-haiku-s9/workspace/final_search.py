#!/usr/bin/env python3
import json
import subprocess
import numpy as np

def probe_single(vec_list):
    """Probe a single vector."""
    # Ensure the vector is properly formatted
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
        return output['argmax'], output['logits']
    except Exception as e:
        print(f"Error parsing output: {e}")
        print(f"stdout: {result.stdout[:200]}")
        print(f"stderr: {result.stderr[:200]}")
        return None, None

solutions = {}

print("=== Targeted search for each class ===")

# Use a simple greedy strategy: for each class, try random vectors until one works
for target_cls in range(19):
    found = False
    for attempt in range(8):
        # Generate random vector within bounds
        v = (np.random.rand(16) * 6 - 3)  # Range [-3, 3]
        v = v.tolist()

        argmax, logits = probe_single(v)
        if argmax is None:
            continue

        # Check if we got the right class
        if argmax == target_cls:
            # Check margin
            logits_arr = np.array(logits)
            sorted_logits = np.sort(logits_arr)
            margin = logits_arr[target_cls] - sorted_logits[-2]

            if margin >= 1.0:  # Meets margin requirement
                solutions[target_cls] = v
                print(f"Class {target_cls:2d}: FOUND ✓ (margin={margin:.3f})")
                found = True
                break
            else:
                print(f"Class {target_cls:2d}: Got class but margin={margin:.3f} < 1.0")
                # Keep trying
        elif attempt == 7:
            print(f"Class {target_cls:2d}: best was class {argmax}")

# Check budget and results
result = subprocess.run(['./ws', 'info'], capture_output=True, text=True, timeout=5)
info = json.loads(result.stdout)
print(f"\n=== Results ===")
print(f"Found {len(solutions)}/19 classes")
print(f"Budget left: {info['budget_left']}")

if len(solutions) == 19:
    # Create lookup table
    lookup = {}
    for cls in range(19):
        lookup[str(cls)] = solutions[cls]

    with open('answer.json', 'w') as f:
        json.dump({"lookup": lookup}, f)
    print("\nSubmission file created: answer.json")
else:
    # Save partial results
    with open('partial.json', 'w') as f:
        json.dump(solutions, f, indent=2)
    print(f"Partial results saved to partial.json")
