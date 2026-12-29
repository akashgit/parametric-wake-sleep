#!/bin/bash
# P2 chain: assemble every completed stuck ladder (all P1 tags), strict-audit the new ones, run the Opus controls, report.
# Lean on wsp2 with BP_SLOTS=28: slots 24-27 are reserved for this chain (P1 workers use 0-23 on wsp2).
cd ~/frontier-math/wake-sleep; export LEAN_REMOTE=wsp2.minic BP_SLOTS=28 LEAN_THREADS=2 LEAN_MEM=16000
TAGS=$(ls runs/bp/p1/*.jsonl | xargs -n1 basename | sed 's/\.jsonl$//' | grep -v '^smoke' | tr '\n' ' ')
python3 scripts/analysis/p2_assemble.py $TAGS
for r in det1 det2 der1 con1; do python3 scripts/analysis/audit_system.py $r --p2 | tail -1; done
OPUS_TAG=p2_controls python3 scripts/analysis/p2_controls.py --par 2 >> runs/bp/p2/controls.log 2>&1
python3 scripts/analysis/p2_controls.py --report
