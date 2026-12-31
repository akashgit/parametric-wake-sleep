#!/bin/bash
# widening 3 follow loop: trained passes (tr3n) -> untrained 256 (base256n) -> Opus 8 (opus8n). Runs until killed or 07:20.
cd ~/frontier-math/wake-sleep
while true; do
  [ "$(date +%H%M)" -ge 0720 ] && [ "$(date +%H)" -lt 12 ] && break
  LEAN_REMOTE=wsp2.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 python3 scripts/analysis/hunt_A_screen.py base256n --arms bpbase2w@8301,bpbase5g7@8327 --n 256 --stop-first --wave 64 --prev-pass tr3n --src nev --par 12 --chunk 32 >> runs/bp/hunt/A/logs/base256n.log 2>&1
  LEAN_REMOTE=wsp2.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 OPUS_TAG=hunt_A_opus8n python3 scripts/analysis/hunt_A_opus.py opus8n --screen base256n --par 4 --max-usd 80 >> runs/bp/hunt/A/logs/opus8n.log 2>&1
  sleep 120
done
echo FOLLOW END >> runs/bp/hunt/A/logs/opus8n.log
