#!/bin/bash
cd ~/frontier-math/wake-sleep
export LEAN_REMOTE=wsp5.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24 OPUS_TAG=fps_pilot
nohup python3 scripts/analysis/fps.py loop pilot --items runs/bp/fps/dev_items.json --only 3,34,16,45 --budget 300000 --rounds 2 --n 64 --plans 3 --par 4 --cap-usd 14 > runs/bp/fps/pilot/loop.out 2>&1 &
echo loop $!
nohup python3 scripts/analysis/fps.py self pilot --items runs/bp/fps/dev_items.json --only 38,35 --budget 300000 --rounds 2 --plans 3 --par 2 --cap-usd 11 > runs/bp/fps/pilot/self.out 2>&1 &
echo self $!
nohup python3 scripts/analysis/fps.py self pilot --items runs/bp/fps/dev_items.json --only 3 --budget 150000 --rounds 1 --plans 1 --par 1 --cap-usd 20 > runs/bp/fps/pilot/self2.out 2>&1 &   # reservation-patch check
nohup python3 scripts/analysis/fps.py retry pilot --items runs/bp/fps/dev_items.json --only 3,16 --budget 150000 --par 2 --cap-usd 20 > runs/bp/fps/pilot/retry.out 2>&1 &   # retry-arm check
