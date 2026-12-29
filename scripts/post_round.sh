#!/bin/bash
# after round R: strict audit, E2 top-up for newly system-solved targets, E7 finishing snapshot
R=$1; cd ~/frontier-math/wake-sleep; export LEAN_THREADS=2 LEAN_MEM=16000 LEAN_REMOTE=wsp5.minic BP_SLOTS=56
for r in det1 det2 der1 con1; do
  python3 scripts/analysis/audit_system.py $r --par 4 >> runs/bp/$r/audit_system.log 2>&1 &
  OPUS_TAG=${r}_opus_more python3 scripts/analysis/opus_alone_more.py $r --par 4 >> runs/bp/$r/opus_more.log 2>&1 &
  OPUS_TAG=${r}_finish python3 scripts/analysis/finish.py $r --upto $R --par 4 > runs/bp/$r/finish_r$R.log 2>&1 &
done; wait; echo "post-round $R done $(date +%H:%M)"
