#!/bin/bash
# Master script of the replication (docs/self_extension/LEAP.md, "Replication plan"): S1 det1 (running chain5), S2 det2 (ladders
# being written), S3 der1 and S4 con1 (Opus baselines running) -> stage 0 for each new set -> global rounds 1..3 on all four.
set -u; S=~/frontier-math/wake-sleep/scripts; RH=~/frontier-math/wake-sleep/proofcomp/rh; BP=~/frontier-math/wake-sleep/runs/bp
waitfor() { while pgrep -f "$1" > /dev/null; do sleep 60; done; }
( waitfor "bpteach[.]py det2 teach"; echo "== $(date +%H:%M) stage 0 det2"; bash $S/stage0.sh det2 ) &
( waitfor "bpwake[.]py der1"; echo "== $(date +%H:%M) der1 baseline: $(python3 -c "import json;R=[json.loads(l) for l in open('$BP/der1/opus.jsonl')];print(sum(r['ok'] for r in R),'/',len(R),'Opus')")"; bash $S/stage0.sh der1 ) &
( waitfor "bpwake[.]py con1"; echo "== $(date +%H:%M) con1 baseline: $(python3 -c "import json;R=[json.loads(l) for l in open('$BP/con1/opus.jsonl')];print(sum(r['ok'] for r in R),'/',len(R),'Opus')")"; bash $S/stage0.sh con1 ) &
( waitfor "teach_chain5[.]sh"; echo "== $(date +%H:%M) det1: frozen-arm assembly"; cd $RH
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 LEAN_THREADS=4 python3 bpteach.py det1 assemble --arm frozen >> $BP/det1/assemble_frozen.log 2>&1
  python3 /tmp/pc/miss/whole_cmp.py det1 ) &
wait
for R in 1 2 3; do bash $S/global_round.sh $R det1 det2 der1 con1; done
echo "== $(date +%H:%M) replication done"; python3 $S/opus_spend.py
