# Editing B to subtract

## 1. Understanding of B

**The `op` input is completely unused.** `W0[20,:]` is exactly 0 for all 64 units. So on `op=1`, B gives exactly its addition answer `a+b`, which scores 0/100 on subtraction.

Pre-activations have the form `A[a,j] + Bw[b,j] + b0[j]`, with `A = W0[0:10]` and `Bw = W0[10:20]`. In nearly every unit, A and Bw are very similar (B treats a and b symmetrically, as addition is symmetric). There are two families of units:

**(a) Magnitude ("thermometer") units.** A[·,j] and Bw[·,j] are both roughly linear in the digit with the same slope. The pre-activation is therefore nearly a linear function of `a+b`, and the unit acts as a soft threshold on the sum. All claims below were checked on the 100 pairs:
- Increasing with a+b: units 6, 10, 16, 32, 36. Correlation of pre-activation with a+b is 0.97–0.99. Exact off-sets: unit 6 is off only for sums 0–2, unit 10 for sums 0–4, units 16 and 32 for sums 0–6, and unit 36 only for sum 0.
- Decreasing with a+b: units 17, 22, 30, 41, 42, 56, 62 (correlation −0.97 to −0.99). Exact off-sets: units 17 and 22 are off for sums 15–18, units 30 and 56 for 16–18, unit 62 for 13–18, unit 42 for 12–18, and unit 41 for 11–18.
- Their W1 rows slope in the matching direction across the 19 classes. Fitted W1 slope over classes is +0.068 for unit 6 and −0.061 for unit 17. Together these units give a coarse estimate of the size of a+b.

**(b) Periodic ("residue") units.** These units refine that estimate using the parity of a and b, and their residues mod 3 (with some other periodic patterns too).
- **Parity:** unit 58 (A = Bw = +0.78 on even digits, −0.80 on odd) has pre-activation > 0.1 **iff a and b are both even**, with no exceptions. Unit 9 does the same for **both odd** (exceptions: a=8, where A[8] is irregular). Unit 0 fires for **a odd, b even** (exceptions: a=8), and unit 21 for **a even, b odd** (exceptions: b=0). In the mixed-parity cases the terms cancel to about 0.00. Readout: units 58 and 9 favour even classes (mean W1 on even classes minus odd ≈ +1.5). Units 0 and 21 favour odd classes (≈ −1.1 and −1.5).
- **Mod 3 ("residue exclusion"):** units 25, 52 and 18 have period-3 patterns in a and b. Unit 25 fires only for (a mod 3, b mod 3) ∈ {(0,1), (2,1), (2,2)}, so it never fires when a+b ≡ 2 (mod 3), and its W1 row is lowest on classes ≡ 2 (mod 3). Mean W1 by class mod 3 is 0.49 / 0.46 / −1.05. Unit 52 never fires when a+b ≡ 1, and its W1 is low on classes ≡ 1. Unit 18 never fires when a+b ≡ 2, and its W1 is low on classes ≡ 2. Other units show other periodic patterns (by eye: 14 is another period-3 unit, 24 has period 4, and 38 and 53 have period about 5). I did not check these exactly.

So B computes a+b as a magnitude estimate plus residue information, and the readout combines them. The smallest addition margin (correct logit minus best wrong logit) is **5.76**.

**Why B's existing units can't be reused for subtraction:** with one hidden layer, `op` can only shift each existing unit's pre-activation by a constant. Units that depend on a+b and on symmetric residues cannot be turned into units that depend on a−b by a constant shift. That would need a term like `op × (something depending on b)`, which is not linear in the input. Changing A or Bw instead would break addition. So the subtraction signal has to come from new units.

## 2. The edit

**No existing weight or bias was changed.** I added **2 new hidden units**:

| unit | W0 column | b0 | activation |
|---|---|---|---|
| 64 (`s`) | +a on the a one-hot rows (`W0[a,64]=a`), −b on the b rows (`W0[10+b,64]=−b`), `W0[20,64]=+20` | 9 − 20 = −11 | op=1: `a−b+9 = t ∈ [0,18]` exactly. op=0: `a−b−11 ≤ −2`, so 0 |
| 65 (`g`) | `W0[20,65]=1`, all other weights 0 | 0 | = op |

New W1 rows, with S = 48: `W1[64,k] = S·k` and `W1[65,k] = −S·k²/2`.

**Why it subtracts.** For op=1 the new units add `S·(k·t − k²/2) = S·t²/2 − S·(k−t)²/2` to logit k. This is a downward parabola peaking exactly at class `k = t = a−b+9`. The correct class gains S/2 = 24 over its neighbours, and the gain grows quadratically for classes further away. The old network still casts its "a+b" vote at op=1, but because its op weights are zero, those logits are exactly its addition logits. For every pair and every class k, I measured how much the old logits could favour k over t, as `2·(old[k]−old[t])/(k−t)²`. The worst case is 22.8, so any S > 22.8 guarantees correctness. I took S = 48, about 2× that. Only this single safety scale was chosen; no parameters were fitted to examples. The parabola weights k and −k²/2 are set analytically.

**Why addition is preserved.** At op=0 both new units are exactly 0 (pre-activations ≤ −2 and 0). B's existing weights are untouched, so op=0 logits are identical to the original B.

**Reuse:** the addition circuit is reused unchanged. Its readout (W1, b1) and all 64 units still produce every op=0 answer. Subtraction is a two-unit add-on gated by `op`, because, as argued above, B's units can't be re-gated to compute a−b.

## 3. Predicted accuracy (verified by running `edited.json`)

- **Add (op=0): 100/100**, smallest margin **5.76** (same as the original B).
- **Sub (op=1): 100/100**, smallest margin **12.6**. The neighbour gain of 24 minus the worst old-network interference leaves at least about 12 on every pair.

Changes to existing weights: none (L2 change = 0). New units used: 2 of the 4 allowed.
