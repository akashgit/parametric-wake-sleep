# frontier-math / wake-sleep

Testbed for the parametric wake–sleep project (see `docs/research-log.md`).
**Steps 1–2: can Opus (A) learn to talk to a frozen random network (B) in activations?**

## How it works

- `ws serve` starts **B**, a small random MLP that exists **only in the server's memory**. The seed comes from the
  command line, and the weights are written to disk only *after* submission. A can't read them; it has to talk to B.
- A reaches B only through `./ws info | probe | submit`. Every probed vector costs one query from a fixed budget,
  and every request is logged to `runs/<run>/log.jsonl`.
- On submit, the server scores all pairs `(a, b)` and also runs a **shuffle ablation** (scrambling A's words),
  which should drop to chance. That's the causal check.

| Config | Mode | B | What it tests |
|---|---|---|---|
| `e0a1_free.json` | free | 16→32→19, input injection, margin 1.0 | Can A find a confident "word" for each answer? |
| `e0a1_free_hidden.json` | free | 16→32→32→19, injects into hidden layer 1 | Same, but speaking directly into B's activations |
| `e0a2_separable.json` | separable | 32→64→19 | Can A invent digit-words that B *composes* (`embed[a]+embed[b]`) into addition? |

All three are confirmed **solvable** (100%) by the white-box oracle across several seeds. (The first separable B,
16→32→19, could only reach 70% even with full access to its weights, so it was replaced.)

## Run

```sh
./run_agent.sh configs/e0a1_free.json 1001 e0a1-opus-s1001          # one Opus episode, fully logged
python3 tools/audit.py runs/e0a1-opus-s1001                          # did A follow the rules?
python3 tools/oracle.py runs/e0a1-opus-s1001/B_weights.npz configs/e0a1_free.json   # white-box ceiling

# blind baseline on the same B (same seed, same budget):
./ws.sh --port 8790 serve --config configs/e0a1_free.json --seed 1001 --run runs/e0a1-rand-s1001 &
./ws.sh --port 8790 baseline --budget 300 --out runs/e0a1-rand-s1001/baseline.json
./ws.sh --port 8790 shutdown
```

Use a **fresh seed** for every Opus run, never one whose weights were dumped before.
Tip: run once interactively first (`cd workspaces/<run> && claude`) to watch how Opus reasons.

## Exercises: Predict → Build → Observe → Reflect

Write predictions in `predictions.md` **before** running anything.

1. **Baseline intuition.** How many random queries cover all 19 answers *confidently* (margin ≥ 1) in free mode? Run `ws baseline` at budgets 50 / 300 / 1000 and plot the curve.
2. **Opus, free mode.** Predict Opus's accuracy and queries used at budget 300. Run it. Does it beat random search at equal budget? Read `report.md`. What "language" did it think it found?
3. **Speaking into hidden activations.** Predict: is injecting into hidden layer 1 easier or harder for Opus than the input layer? Why?
4. **The language test (separable).** Predict whether Opus gets above the ES baseline, and above 50%. This is the real experiment: words that compose.
5. **Build: the surrogate baseline** (`ws/baselines.py` TODO). Probe randomly, fit a model of B, optimize on the model. This is the baseline Opus actually needs to beat.
6. **Reflect: semantic faithfulness.** Load `B_weights.npz` after a run and check one concrete claim from Opus's `report.md` against the real weights.

## Files

- `ws/`: net (B), server (budget, logging, scoring, ablation), client, baselines, CLI
- `agent/BRIEF.md`: the prompt Opus gets
- `run_agent.sh`: one episode, end to end
- `tools/oracle.py`: white-box ceiling (never available to A). `tools/audit.py`: rule tripwire
