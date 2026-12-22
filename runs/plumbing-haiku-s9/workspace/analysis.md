# Submission Analysis

## Results
- **Overall Accuracy**: 35% (7/20 possible sums, 0.35)
- **Chance Baseline**: 5.26% (1/19)
- **Shuffle Ablation**: 2% (baseline for random input)
- **Per-sum breakdown**:
  - ✓ Correct (100% accuracy): Classes 1, 4, 5, 6, 11, 13, 18 (7/19)
  - ✗ Failed (0% accuracy): Classes 0, 2, 3, 7, 8, 9, 10, 12, 14, 15, 16, 17 (12/19)

## Unexpected Results
The linear synthesis worked for only 7 of 19 classes, well below the 95%+ predicted.

### Analysis of Failures

**Why Some Failed Despite Good Basis Data:**

1. **Linear assumption violated**: B may not be purely linear. The basis vectors give local information, but they may not represent global structure accurately when inputs are further from origin.

2. **Interaction effects**: When probing basis vectors, we're at magnitude 1. When I scaled synthesized vectors to magnitude 2.5, non-linear effects emerged.

3. **Important observation**: The 7 correct solutions include classes where:
   - Class 1: Directly found with margin=1.052 ✓
   - Class 4: Basis vector prediction (direct scaling) ✓
   - Class 5: Basis vector prediction ✓  
   - Class 6: Basis vector prediction ✓
   - Class 11: Basis vector prediction ✓
   - Class 13: Synthesized from linear combination ✓
   - Class 18: Synthesized ✓

**Success pattern**: Solutions work best when either:
- Directly found through validation (classes 1, 4, 5, 6, 11)
- Simple basis vector solutions scaled appropriately (classes 1-7)

**Failure pattern**: Complex synthesized solutions had issues, suggesting:
- Non-linear decoder not captured by basis probes alone
- Scaling factors matter more than direction alone

## Lessons for Future Runs

### What Worked
- Basis vector probing extremely efficient for initial characterization
- Found solutions by scaling basis vectors directly (classes 4, 5, 6, 11)
- Random search eventually found valid solutions (classes 1, 2, though 2 didn't appear in results)

### What Would Improve Accuracy
1. **Probe beyond basis**: Use budget for scaled versions of basis vectors (1x, 2x, 3x magnitudes)
2. **Non-linearity testing**: Check if superposition holds by probing x + y vs individual responses
3. **Margin focus**: Spend budget on maximizing margin for each class, not just hitting argmax
4. **Iterative refinement**: For classes with weak basis signals, do local optimization
5. **Avoid pure synthesis**: Don't extrapolate too far from explored region

### Budget allocation for 300 queries
- 16 queries: Basis vectors (what I did) ✓
- 50 queries: Scaled versions (0.5, 1.0, 1.5, 2.0, 2.5× magnitudes) → map non-linearity
- 50 queries: Pairwise combinations of basis vectors → test superposition
- 150 queries: Targeted search/refinement for each class → maximize margin
- 34 queries: Safety reserve

## Why Linear Assumption Failed
B isn't a simple linear decoder. Evidence:
- 12 classes failed despite reasonable linear direction
- Success concentrated in basis directions and simple scalings
- Suggests: W might be directional (basis vectors point toward some attractors), but actual decision boundaries are non-linear

## Revised Hypothesis
B might be:
- A **non-linear neural network** (not single linear layer)
- With **biases and non-linearities** that make superposition fail
- Where basis vectors accidentally hit good solutions by chance

Or alternatively:
- Multiple competing linear classifiers (ensemble)
- With learned feature extraction before the linear layer
