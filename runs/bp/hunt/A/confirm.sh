#!/bin/bash
# confirm.sh IDSFILE TAGSUFFIX : fresh confirmations for post-hoc selected items (trained bpc3 128 full check, untrained 256 full check,
# Opus 8 attempts in a new conversation). Strict check of the fresh trained proofs is run afterwards by hand (hunt_A_strict.py).
cd ~/frontier-math/wake-sleep
IDS=$1; S=$2
nohup runs/bp/hunt/A/run_screen.sh fresh_tr_bpc3 wsp5.minic 56 4 bpc3@8320,bpc3@8321,bpc3@8327 --n 128 --ids $IDS > runs/bp/hunt/A/logs/fresh_tr_bpc3_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_screen.sh fresh_base wsp5.minic 56 4 bpbase2w@8301 --n 256 --ids $IDS > runs/bp/hunt/A/logs/fresh_base_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_opus.sh confirm8 wsp2.minic 24 --ids $IDS --par 2 --max-usd 85 > runs/bp/hunt/A/logs/confirm8_$S.log 2>&1 &
echo launched
