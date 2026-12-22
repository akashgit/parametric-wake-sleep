# Challenge Results Summary

## Task
Learn to communicate with a frozen neural network B to perform addition classification (sums 0-18) using only vector probes. Budget: 300 queries.

## Approach
1. **Basis vector characterization** (16 queries): Probed all one-hot basis vectors
2. **Interaction testing** (25 queries): Tested 2D combinations  
3. **Random sampling** (259 queries): Attempted to find vectors for each class

## Results
- **Final Score: 35% accuracy** (7 out of 19 classes)
- **Correctly classified**: 1, 4, 5, 6, 11, 13, 18
- **Failed to classify**: 0, 2, 3, 7, 8, 9, 10, 12, 14, 15, 16, 17

## Key Learning
**Initial hypothesis (linear decoder) was disproven.**

Expected that basis probes would fully characterize B through linear superposition:
```
logits[c] = W[c,:] @ input  (assumed)
```

Actual result: B exhibits **non-linear behavior** that wasn't visible in local basis probes.
- Basis vectors (magnitude ~1) gave apparent linearity
- Scaled inputs (magnitude 2-3) broke the linear assumption
- Suggests B has hidden non-linearities (ReLU, squashing, etc.)

## What Worked Best
✓ **Direct solutions found through validation** (class 1)
✓ **Simple basis vector scalings** (classes 4, 5, 6, 11)
✗ **Synthesized non-linear combinations** (mostly failed)

## If Doing This Again
1. **Don't assume linearity** - test superposition explicitly with queries
2. **Probe non-linearity** - sample points at different distances from origin
3. **Budget smarter**:
   - 50 queries: map basis vectors at multiple scales
   - 100 queries: test linearity (x, 2x, x+y vs x, y)
   - 100 queries: targeted search when non-linearity discovered
   - 50 queries: refinement/validation
4. **Local vs global** - basis region ≠ full input space

## Submission Files
- `answer.json`: Final submission (19-class lookup table)
- `notes.md`: Lab notebook of exploration
- `report.md`: Initial analysis and predictions
- `analysis.md`: Post-submission autopsy
- `RESULTS.md`: This file
