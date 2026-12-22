
## Your setup: WEIGHTS + COMPUTE

`B.json` / `B.npz` hold B's weights (`W0` 21×64, `b0` 64, `W1` 64×19, `b1` 19). You can run `python3` (numpy) to inspect weights, run B's forward pass, and look at its activations on any inputs. Checking your edit's accuracy on inputs is fine. **Fitting parameters to examples is not** (see rules).

Write your edited network to `edited.json` in the same format (with W0 / b0 / W1 widened if you add units).
