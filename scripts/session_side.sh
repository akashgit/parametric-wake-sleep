#!/bin/bash
# Long-session follow-up: the "side" arm (Opus's retries in a side branch; only the proof + a short lesson return), same 3 files and
# frozen step order as session_long.sh, compared pairwise with its retry / offload arms. Hard stop at experiments $990.
cd ~/frontier-math/wake-sleep; export LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=28 OPUS_TAG=session_side OPUS_STOP_AT=990 LEAN_REMOTE=wsp2.minic
O=runs/bp/session_long
J() { python3 scripts/analysis/session_pilot.py $1 $2 --max-steps 90 --rounds 4 --arms side --out $O > $O/side_$(basename $2 .lean).log 2>&1; }
J det1 New/Determinant/Chain/ChainNorms.lean &
J det1 New/Determinant/Exchange/TheoremForPartners.lean &
J der1 New/Derivatives/Vacuum/TightFrames.lean &
wait
python3 scripts/analysis/session_pilot.py --report --out $O > $O/report_side.txt
