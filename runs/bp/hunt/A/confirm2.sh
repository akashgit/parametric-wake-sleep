#!/bin/bash
# confirm2.sh IDSFILE PLANIDSFILE SUFFIX : the full confirmation set used for the first confirmed item, for new Opus-8 failures:
# fresh trained bpc3 128 + lineage bpc2 / bpc3s1 128 each (every distinct candidate checked), fresh untrained 256 (screen 256 + this = 512),
# Opus 8 attempts in a new conversation (confirm8), Opus 8 attempts with the plan in the context (planB8; PLANIDSFILE from
# hunt_A_build_plan.py). Strict check of the passing proofs afterwards (hunt_A_strict.py --fill).
cd ~/frontier-math/wake-sleep
IDS=$1; PIDS=$2; S=$3; L=runs/bp/hunt/A/logs
nohup runs/bp/hunt/A/run_screen.sh fresh_tr_bpc3 wsp5.minic 56 4 bpc3@8320,bpc3@8321,bpc3@8327,bpc3@8325 --n 128 --ids $IDS > $L/fresh_tr_bpc3_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_screen.sh fresh_tr_bpc2 wsp5.minic 56 4 bpc2@8326 --n 128 --ids $IDS > $L/fresh_tr_bpc2_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_screen.sh fresh_tr_bpc3s1 rhbuild.minic 40 4 bpc3s1@8324 --n 128 --ids $IDS > $L/fresh_tr_bpc3s1_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_screen.sh fresh_base rhbuild.minic 40 4 bpbase2w@8301 --n 256 --ids $IDS > $L/fresh_base_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_opus.sh confirm8 wsp2.minic 24 --ids $IDS --par 2 --max-usd 95 > $L/confirm8_$S.log 2>&1 &
nohup runs/bp/hunt/A/run_opus.sh planB8 wsp2.minic 24 --ids $PIDS --par 2 --max-usd 95 > $L/planB8_$S.log 2>&1 &
echo launched
