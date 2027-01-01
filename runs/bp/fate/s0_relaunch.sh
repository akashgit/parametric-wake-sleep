#!/bin/bash
# wait for the first S0 process (cap $90) to stop, then resume with the user-approved cap of $170 (31 Dec ~20:10 EST)
cd ~/frontier-math/wake-sleep
while kill -0 34827 2>/dev/null; do sleep 30; done
echo "$(date) first S0 process ended; resuming with cap 170" >> runs/bp/fate/S0.log
OPUS_TAG=fate_S0 LEAN_REMOTE=wsp.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 python3 scripts/analysis/fate_s0.py run --par 12 --cap-usd 170 >> runs/bp/fate/S0.log 2>&1
echo "S0 RESUMED RUN ENDED $(date)"
