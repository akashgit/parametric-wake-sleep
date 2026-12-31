# Factorized particle search: development pilot (31 Dec 2026)

Purpose: test the stage-2 code (`scripts/analysis/fps.py`) end to end on **development items only**. This is not a test of anything.
The items are six medium theorems that Opus alone solved at attempts 5–8 in the v2 run (`runs/bp/fps/dev_items.json`). None of them is in the
very-hard set. Opus tag `fps_pilot`, hard cap $25. Lean on wsp5 (LEAN_THREADS=2, LEAN_MEM=16000, BP_SLOTS=24). rhbuild was not used.
Commands: `launch.sh`.

## Runs
- loop: t3, t34, t16, t45; budget B = 300k tokens; 2 rounds; N = 64; 3 plans (the ladder plus 2 new Opus plans).
- self: t38, t35; B = 300k; 2 rounds; 3 plans. Then t3 alone with only the ladder (B = 150k), to check the solve path for this arm.
- retry: t3, t16; B = 150k.

## Results (dev items; tokens = total Opus tokens charged to the item, including 34.6k for the existing ladder at its ledger-mean cost)
| arm | item | solved | tokens at stop or solve | $ charged (incl. $0.33 ladder estimate where used) | how it ended |
|---|---|---|---|---|---|
| loop | t3 | yes, round 2 | 197,872 | 1.92 | through new plan p2; the executor proved all 5 pieces; audit ok |
| loop | t34 | yes, round 2 (coach) | 169,711 | 1.53 | through the ladder; executor 4 pieces, Opus 2 (coach "prove" move); audit ok |
| loop | t16 | no | 145,964 | 1.45 | 2 rounds used; one piece on each plan never proved; coach used names that do not exist (`thetaKernel`, `thetaFunction`) |
| loop | t45 | no | 195,478 | 1.94 | 2 rounds used; best plan (the ladder) 4/6 pieces; con1 pieces slow to check |
| self | t35 | no | 318,832 | 2.78 | budget; many pieces proved, none of the 3 plans complete |
| self | t38 | no | 423,410 | 3.20 | budget, overshot B by 41% (bug 4, now fixed) |
| self | t3 (ladder only) | yes, round 0 | 99,978 | 0.67 | Opus's own attempts proved all 4 ladder pieces; audit ok |
| retry | t3 | yes | 37,611 (attempt 2) | 0.25 | |
| retry | t16 | yes | 116,664 (attempt 8) | 1.17 | |

On these easy items retry is cheaper than the loop (t3 38k vs 198k tokens, t16 117k vs unsolved). This was expected. Opus alone solves them,
and the loop spends about 100k tokens on plans before any search starts. It says nothing about very-hard items.

## Bugs found and fixed (all in fps.py)
1. **Retry audit name.** The audit looked up the theorem by its plain name, which failed for namespaced theorems. It now checks the name declared in the source.
2. **Chunk count.** A 16-sample allocation drew 32 samples because the code always asked for two chunks. It now asks for min(2, remaining/16) chunks.
3. **Pass count.** Passes that B.check marks "not confirmed (enough passes)" were not counted. The loop's pilot log therefore undercounts passes; the proofs themselves were unaffected.
4. **Self-arm overshoot.** Parallel Opus calls on one item overshot B (t38: 423k against 300k). Now a new call starts only if spent + (in flight + 1) × mean call ≤ B; otherwise it waits for the in-flight calls to finish. A call running alone starts whenever spent < B. In a mock test (8 threads, B = 150k, calls of 18–42k tokens), the worst overshoot fell from +59k to +28k, at most one call.
5. **Report.** It now counts solves with tokens at solve ≤ B, so the report must be given `--budget`.
6. **Early stop.** The loop kept sampling for about 6 minutes after the last piece of t3's plan p2 was proved, because the solve check only ran at the end of the round. Sampling now halts as soon as some plan resolves. The halt is skipped if a plan already resolved at the start of the round, so an assembly that fails to compile cannot stop every later round.
7. **Retry after a failed audit.** A proof that passed Lean but failed the strict audit used to end the item. It is now logged and retrying continues.
8. **Mixture schedule.** Every piece started at the same point of the base:bpc3:bpc3s1 = 2:2:1 schedule. Pieces of 32–64 samples therefore almost never reached bpc3s1 (304 of 4,880 samples). The start point now rotates from piece to piece.
9. **Lean batching (throughput).** Each check sent all candidates of a step (up to 32) to one Lean process. A paired test on the same 30 candidates (t45 piece p1_step2, con1) took 706 s as one batch and 267 s as 4 parallel batches of at most 8, with identical verdicts. New flag `--batch 8`.

## Paths exercised
- plan generation, with one repair on t45 p2;
- coach moves: split (t3, t45), prove (t34), skip, route (t16 round 2 added route r2), and failed (compile errors fed back, one repair call);
- allocation by value: 32 samples per piece at progress 0, rising to 64–112 for plans with progress;
- solve, assembly and audit, positive case: loop t3, loop t34, self t3, all audit ok;
- solve, assembly and audit, negative case (offline injection): a `sorry` was put in the one missing piece of t16 plan p1. The assembled file compiled with only that sorry. try_solve rejected it, and the audit flagged the banned token, the sorry warning and the `sorryAx` axiom;
- budget stop for self (t35, t38); retry solve and audit (t3, t16).

## Throughput (loop executor on wsp5, BP_SLOTS=24, old single-batch checking)
- With 4 items running (13:23–13:33): about 11,400 samples/h and 9,900 Lean-checked candidates/h, from 12 servers (7 base, 4 bpc3, 1 bpc3s1).
- Whole pilot: 5,808 samples and 5,019 checked candidates (2.57M generated tokens) over 77 min, about 4,500 samples/h on average. The rate dropped as items finished and the con1 item (t45) ran alone with slow checks. A practice phase took 740 s on average.
- Passes by family: bpc3 45/2544 (1.8%), base 31/2848 (1.1%), bpc3s1 0/416.
- The bottleneck is Lean checking of heavy files: con1 candidates take about 25–35 s each, run one after another inside a batch, and the executor servers were idle while waiting. Batching (fix 9) cuts this about 2.6×. A per-candidate time cap would help more, but the 1180 s cap lives in bpwake.lean, which I did not touch.

## Opus cost per call (pilot ledger)
plan 23–31k tokens ($0.24–0.30); coach 25k ($0.25); self practice attempt 22k ($0.15). Rates: coach and plan about $10/M tokens, self about
$7/M. Retry measured $6.7/M (t3) and $10/M (t16); stage 1 measured $6.3/M over 78 calls.

Loop totals over 4 items and 8 coach rounds: plans 206k tokens ($2.13, about 51k per item); coach 365k tokens ($3.41, about 46k per round including
repair calls).

Pilot spend: $12.62 on the Opus ledger (66 calls, tag fps_pilot; cap $25). The table's $ column also includes the notional $0.33 ladder estimate.
