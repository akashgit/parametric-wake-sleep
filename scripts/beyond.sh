#!/bin/bash
cd ~/frontier-math/wake-sleep; export LEAN_THREADS=2 LEAN_MEM=16000 LEAN_REMOTE=wsp5.minic BP_SLOTS=56
for r in det1 der1 con1; do OPUS_TAG=${r}_beyond python3 scripts/analysis/beyond_opus.py $r --par 4 > runs/bp/$r/beyond.log 2>&1 & done; wait; echo "beyond done $(date +%H:%M)"
