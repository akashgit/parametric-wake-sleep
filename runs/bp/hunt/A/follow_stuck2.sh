#!/bin/bash
# widening 2 follow loop (replaces follow_stuck.sh): trained passes of the first (tr3s, 64) and second (tr3s2, +128) bpc3 passes
# -> untrained 256 (base256s, base on wsp2 :8301) -> Opus 8 (opus8s). Until 07:20.
cd ~/frontier-math/wake-sleep
while true; do
  [ "$(date +%H%M)" -ge 0720 ] && [ "$(date +%H)" -lt 12 ] && break
  for P in tr3s tr3s2; do
    LEAN_REMOTE=wsp2.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 python3 scripts/analysis/hunt_A_screen.py base256s --arms bpbase2w@8301 --n 256 --stop-first --wave 64 --prev-pass $P --src stuck --par 12 --chunk 32 >> runs/bp/hunt/A/logs/base256s.log 2>&1
  done
  LEAN_REMOTE=wsp2.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 OPUS_TAG=hunt_A_opus8s python3 scripts/analysis/hunt_A_opus.py opus8s --screen base256s --par 4 --max-usd 80 >> runs/bp/hunt/A/logs/opus8s.log 2>&1
  sleep 90
done
echo FOLLOW END >> runs/bp/hunt/A/logs/opus8s.log
