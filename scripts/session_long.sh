#!/bin/bash
# Long-session test (about 90 steps per session): retry in context vs offload vs offload + helper's proof, 3 files in parallel.
# Hard stop at experiments $975 (OPUS_STOP_AT) so the adaptive-protocol run keeps its budget.
cd ~/frontier-math/wake-sleep; export LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=28 OPUS_TAG=session_long OPUS_STOP_AT=975 LEAN_REMOTE=wsp2.minic
O=runs/bp/session_long; mkdir -p $O
J() { python3 scripts/analysis/session_pilot.py $1 $2 --max-steps 90 --rounds 4 --out $O > $O/$(basename $2 .lean).log 2>&1; }
J det1 New/Determinant/Chain/ChainNorms.lean &
J det1 New/Determinant/Exchange/TheoremForPartners.lean &
J der1 New/Derivatives/Vacuum/TightFrames.lean &
wait
python3 scripts/analysis/session_pilot.py --report --out $O
