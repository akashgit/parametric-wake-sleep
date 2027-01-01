#!/bin/bash
# S0 cap history: $90 (paper) -> $170 (user, 31 Dec ~20:10 EST, "Finish all") -> $185 (discussion session for the away user,
# 31 Dec ~21:55 EST: complete denominators matter more than $15). Wait for the $170 process to stop, then resume with cap 185;
# sessions interrupted by the $170 cap are recorded as capped and re-run fresh.
# Final raise $185 -> $192 (discussion session, 1 Jan ~00:20 EST): 181/185 screened at $185; ~$5 finishes H-36, H-85, X-18, X-53.
# Last raise: anything still unscreened at $192 is reported as unscreened.
cd ~/frontier-math/wake-sleep
while kill -0 61228 2>/dev/null; do sleep 30; done
echo "$(date) S0 process (cap 170) ended; resuming with cap 185" >> runs/bp/fate/S0.log
OPUS_TAG=fate_S0 LEAN_REMOTE=wsp.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 python3 scripts/analysis/fate_s0.py run --par 12 --cap-usd 185 >> runs/bp/fate/S0.log 2>&1
echo "S0 RESUMED RUN (cap 185) ENDED $(date)"

# final resume (cap 192), run 1 Jan ~00:20 EST:
# OPUS_TAG=fate_S0 LEAN_REMOTE=wsp.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 python3 scripts/analysis/fate_s0.py run --par 4 --cap-usd 192
