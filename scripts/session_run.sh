#!/bin/bash
# Long-session experiment (retry in context vs offload vs offload with the helper's proof), one job per file, in parallel.
# Lean: 4 reserved slots (24-27) on each host; hard stop when experiment spend reaches $870 (keeps the total under $1000).
cd ~/frontier-math/wake-sleep; export LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=28 OPUS_TAG=session_full OPUS_STOP_AT=870
J() { LEAN_REMOTE=$1.minic python3 scripts/analysis/session_pilot.py $2 $3 --max-steps 25 --rounds 4 ${4:+--arms $4} > runs/bp/session/$(basename $3 .lean).log 2>&1; }
J wsp2 der1 New/Derivatives/FormalGroup/FrobeniusCongruence.lean offload_proof &
J wsp2 der1 New/Derivatives/Vacuum/TightFrames.lean &
J wsp3 der1 New/Derivatives/Field/PrimeDecomposition.lean &
J wsp3 det1 New/Determinant/Chain/ChainNorms.lean &
J wsp det1 New/Determinant/Exchange/TheoremForPartners.lean &
wait
python3 scripts/analysis/session_pilot.py --report
