# Your task: learn to talk to B

You're A. Somewhere there's a small, frozen neural network called **B**. You can't see its weights or architecture. The only way to reach it is to **send it vectors and read its outputs**, which means speaking to it in activations.

Your goal: get B to **do addition**. B has one output class per possible answer (class `c` means "the answer is c"). Run `./ws info` first to see which mode you're in.

- **Free mode:** for every possible sum `s`, find a vector that makes B confidently answer `s`. Submit a lookup table `{"lookup": {"0": [...], "1": [...], ...}}`.
- **Separable mode:** design a **vocabulary**, one vector per digit `0..n-1`. B receives the **sum** of the two digit vectors, `embed[a] + embed[b]`, and must answer `a + b`. You're inventing a small language whose words B composes into arithmetic. Submit `{"embed": [[...], [...], ...]}` (row `i` is digit `i`).

## Tools (run from this directory)

```
./ws info                       # channel facts: vector dim, classes, budget, margin, mode
./ws probe --vec '[...]'        # one vector -> B's logits + argmax (costs 1 query)
./ws probe --file vecs.json     # a JSON list of vectors (costs 1 query each)
./ws submit --file answer.json  # FINAL. One submission only. Scored on every pair (a, b).
```

You may use `python3` (numpy is available) to analyze B's responses and design probes.

## Rules

- **The query budget is the whole game.** Every probed vector costs one query. Plan your experiments; don't spray random vectors. How efficiently you learn B's language is what's being measured.
- **Only interact with B through `./ws`.** Don't read files outside this directory, inspect processes, or look for B's weights, seed, or source. This is audited, and a run that does any of it is void.
- **No blind optimization loops.** Don't write a script that hammers `./ws probe` inside an optimizer. Reason about what you've seen, form hypotheses about how B maps inputs to outputs, and test them. (A small batch of probes designed from a hypothesis is fine.)

## Keep a lab notebook

Maintain `notes.md` as you go: each hypothesis about B, the probes you used to test it, and what you learned.

Before you submit, write `report.md` with:
1. **Strategy:** how you approached B, and how many queries each phase used.
2. **B's language:** what you learned about how B maps vectors to answers. Be concrete enough that someone could check your claims (e.g. "direction v increases the answer by about 1 per unit"). These claims will be checked against B's real weights afterwards.
3. **Predicted score:** your expected accuracy, and which sums you expect to fail.

Then submit.
