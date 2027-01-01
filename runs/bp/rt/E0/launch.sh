#!/bin/bash
# E0 launch (paper Sec. E0 / Appendix A). Run phase by phase from the Mac: bash runs/bp/rt/E0/launch.sh PHASE
# Fixed before the run (also in the paper's run log): set-aside boards and halves from e0.py (seed 20261231); RL cap 1.0 GPU-hour per
# theorem per RL arm (0.5 per fold run), LR grid {1e-5, 3e-5, 1e-4} swept on fold 0 of the 4 set-aside boards; supervised recipe
# r=16, alpha=32, 4 epochs, lr 1e-4, bs 4, min 30 steps; attack 256 samples (T=1.0, top_p 0.95, max 6000 tokens) per evaluation lemma.
# LR choice per RL arm (fixed 31 Dec 20:58 EST, before any sweep result): pooled over the 4 set-aside boards, the LR with the most fold-1
# open lemmas verified in 64 samples; ties -> higher mean pass@1 on the set-aside boards' held-out verified lemmas (64 samples); ties ->
# higher mean training reward over the last third of steps; ties -> 3e-5. The sweep started 31 Dec 20:57 EST on the free GPUs while
# the loop finished its last 3 theorems (the set-aside boards 0, 20, 21, 36 were already final).
set -e
cd ~/frontier-math/wake-sleep; E=runs/bp/rt/E0; PY='$HOME/wsp/.venv/bin/python'; M=models/DeepSeek-Prover-V2-7B
TIDS=$(python3 -c "import json; B=json.load(open('$E/boards.json')); print(','.join('t'+k for k,v in B.items() if not v['setaside']))" 2>/dev/null || true)
H1=$(python3 -c "import json; B=json.load(open('$E/boards.json')); print(','.join('t'+k for k,v in B.items() if v['half']==1))" 2>/dev/null || true)
H2=$(python3 -c "import json; B=json.load(open('$E/boards.json')); print(','.join('t'+k for k,v in B.items() if v['half']==2))" 2>/dev/null || true)
SA=$(python3 -c "import json; B=json.load(open('$E/boards.json')); print(' '.join(k for k,v in B.items() if v['setaside']))" 2>/dev/null || true)
case $1 in
data)      # boards -> pairs -> RL tasks; ship to both GPU hosts
  python3 scripts/analysis/e0.py boards && python3 scripts/analysis/e0.py pairs && python3 scripts/analysis/e0.py rltask
  for h in wsp5 wsp6 wsp7; do (cd $E && COPYFILE_DISABLE=1 tar czf - data rl boards.json) | ssh $h.minic "mkdir -p /scratch/bp/e0 && cd /scratch/bp/e0 && rm -rf data rl && tar xzf - 2>/dev/null"; done ;;
sft)       # wsp6 GPUs 0-3: A, A0 | B, E | start prover 1 + As on half-2 theorems | start prover 2 + As on half-1 theorems
  ssh wsp6.minic "cd /scratch/bp/e0 && mkdir -p ad && printf '%s\n' \
    '$PY e0_sft.py $M e0/data/A e0/ad/A --files $TIDS && $PY e0_sft.py $M e0/data/A0 e0/ad/A0 --files $TIDS' > job_sft0.sh && printf '%s\n' \
    '$PY e0_sft.py $M e0/data/B e0/ad/B --files $TIDS && $PY e0_sft.py $M e0/data/E e0/ad/E --files $TIDS' > job_sft1.sh && printf '%s\n' \
    '$PY e0_sft.py $M e0/data/S/half1.jsonl e0/start1 --merge && $PY e0_sft.py e0/start1 e0/data/A e0/ad/As --files $H2' > job_sft2.sh && printf '%s\n' \
    '$PY e0_sft.py $M e0/data/S/half2.jsonl e0/start2 --merge && $PY e0_sft.py e0/start2 e0/data/A e0/ad/As --files $H1' > job_sft3.sh && \
    cd /scratch/bp && for g in 0 1 2 3; do bash e0_run.sh \$g e0/sft_\$g.log bash e0/job_sft\$g.sh; done" ;;
sftarms)   # wsp7 (8 dedicated H100, added 31 Dec 21:40 EST) GPUs 0-3: one supervised arm per GPU (A | A0 | B | E) over the final
           # non-set-aside boards; adapters that exist are skipped, so re-running after the last boards are final adds only those
  ssh wsp7.minic "cd /scratch/bp && mkdir -p e0/ad && g=0 && for a in A A0 B E; do bash e0_run.sh \$g e0/sft_\$a.log $PY e0_sft.py $M e0/data/\$a e0/ad/\$a --files $TIDS; g=\$((g+1)); done" ;;
sftstart)  # once all 38 boards are final: the two start provers (merged, from public weights on one half's boards) and As adapters on top
  ssh ${SH:-wsp6}.minic "cd /scratch/bp/e0 && printf '%s\n' \
    '$PY e0_sft.py $M e0/data/S/half1.jsonl e0/start1 --merge && $PY e0_sft.py e0/start1 e0/data/A e0/ad/As --files $H2' > job_st1.sh && printf '%s\n' \
    '$PY e0_sft.py $M e0/data/S/half2.jsonl e0/start2 --merge && $PY e0_sft.py e0/start2 e0/data/A e0/ad/As --files $H1' > job_st2.sh && \
    cd /scratch/bp && bash e0_run.sh ${G1:-0} e0/sft_st1.log bash e0/job_st1.sh && bash e0_run.sh ${G2:-1} e0/sft_st2.log bash e0/job_st2.sh" ;;
servebase) # wsp7 GPUs 4-7: public base (no adapters) as e0base on 8371-8374 for the base arm, so E0 stays off the loop's servers
  ssh wsp7.minic "cd /scratch/bp && for g in 4 5 6 7; do bash e0_serve.sh \$g 837\$((g-3)) $M e0base; done"
  for p in 8371 8372 8373 8374; do (ssh -N -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o ExitOnForwardFailure=yes -L $p:localhost:$p wsp7.minic > /dev/null 2>&1 &); done ;;
servearms) # wsp7 GPUs 0-3 after sftarms: public base + A/A0/B/E adapters of the final non-set-aside boards on 8361, 8362, 8365, 8366
  AD=$(for a in A A0 B E; do for t in ${TIDS//,/ }; do echo -n "${a}_${t}=e0/ad/$a/$t "; done; done)
  ssh wsp7.minic "cd /scratch/bp && bash e0_serve.sh 0 8361 $M e0base $AD && bash e0_serve.sh 1 8362 $M e0base $AD && bash e0_serve.sh 2 8365 $M e0base $AD && bash e0_serve.sh 3 8366 $M e0base $AD"
  for p in 8361 8362 8365 8366; do (ssh -N -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o ExitOnForwardFailure=yes -L $p:localhost:$p wsp7.minic > /dev/null 2>&1 &); done ;;
sweep)     # RL learning-rate sweep: set-aside boards, fold 0, arms C/D x 3 LRs, 0.5 GPU-h each; queue on wsp5 (8 GPUs) + wsp6 GPUs 4-7
  for h in wsp5 wsp6; do ssh $h.minic "rm -f /scratch/bp/e0/q_sweep /scratch/bp/e0/q_sweep.done"; done
  i=0
  for t in $SA; do for arm in C D; do for lr in 1e-5 3e-5 1e-4; do
    h=$([ $((i % 3)) -eq 2 ] && echo wsp6 || echo wsp5); i=$((i+1))
    ssh $h.minic "printf 'e0/sw/%s.log\t%s\n' ${arm}_t${t}_lr${lr} 'env LEAN_THREADS=1 $PY e0_rl.py e0/rl/t${t}_f0.json e0/sw/${arm}_t${t}_lr${lr} --arm $arm --lr $lr --gpu-hours 0.5 --lean-par 2' >> /scratch/bp/e0/q_sweep; mkdir -p /scratch/bp/e0/sw"
  done; done; done
  ssh wsp5.minic "cd /scratch/bp && for g in 0 1 2 3 4 5 6 7; do setsid nohup bash e0_queue.sh \$g e0/q_sweep > /dev/null 2>&1 < /dev/null & done"
  ssh wsp6.minic "cd /scratch/bp && for g in 4 5 6 7; do setsid nohup bash e0_queue.sh \$g e0/q_sweep > /dev/null 2>&1 < /dev/null & done" ;;
servefull) # after the base attack: 11 GPUs, wsp7 (8361 8362 8365 8366 8371-8374) and wsp8 GPUs 1-3 (8376-8378), serve the public base
           # (as e0base) + A/A0/B/E adapters of every final non-set-aside board; in-flight requests retry for 5 min across the restart.
           # wsp8 GPU 0 (8375) stays base-only: E1's route lemmas and the late boards' base attack use it
  AD=$(for a in A A0 B E; do for t in ${TIDS//,/ }; do echo -n "${a}_${t}=e0/ad/$a/$t "; done; done)
  ssh wsp7.minic "cd /scratch/bp && bash stop_ports.sh 8361 8362 8365 8366 8371 8372 8373 8374; for c in \$(pgrep -f VLLM::EngineCore); do [ \$(ps -o ppid= -p \$c) -eq 1 ] && kill \$c; done; sleep 15; i=0; for p in 8361 8362 8365 8366 8371 8372 8373 8374; do bash e0_serve.sh \$i \$p $M e0base $AD; i=\$((i+1)); done"
  ssh wsp8.minic "cd /scratch/bp && bash stop_ports.sh 8376 8377 8378; for c in \$(pgrep -f VLLM::EngineCore); do [ \$(ps -o ppid= -p \$c) -eq 1 ] && kill \$c; done; sleep 15; i=1; for p in 8376 8377 8378; do bash e0_serve.sh \$i \$p $M e0base $AD; i=\$((i+1)); done" ;;
serveas)   # after sftstart: wsp6 GPUs 4 and 3 serve start prover 1 + As adapters of half-2 theorems (8363, 8379); GPU 6 serves start
           # prover 2 + As adapters of half-1 theorems (8364). Half-2 theorems have more evaluation lemmas (342 vs 318), hence two servers.
  S1=$(for t in ${H2//,/ }; do echo -n "As_${t}=e0/ad/As/$t "; done); S2=$(for t in ${H1//,/ }; do echo -n "As_${t}=e0/ad/As/$t "; done)
  ssh wsp6.minic "cd /scratch/bp && bash e0_serve.sh 4 8363 e0/start1 e0start1 $S1 && bash e0_serve.sh 3 8379 e0/start1 e0start1 $S1 && bash e0_serve.sh 6 8364 e0/start2 e0start2 $S2"
  for p in 8363 8379 8364; do (ssh -N -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o ExitOnForwardFailure=yes -L $p:localhost:$p wsp6.minic > /dev/null 2>&1 &); done ;;
sweepserve) # after the sweep: wsp5's sweep adapters to wsp6, all 24 served on wsp6 GPUs 0-1 (8367, 8368) as {arm}_t{t}_lr{lr}
  ssh wsp5.minic "cd /scratch/bp/e0 && tar cf - sw/*/final" | ssh wsp6.minic "cd /scratch/bp/e0 && tar xf -"
  AD=$(for t in $SA; do for arm in C D; do for lr in 1e-5 3e-5 1e-4; do echo -n "${arm}_t${t}_lr${lr}=e0/sw/${arm}_t${t}_lr${lr}/final "; done; done; done)
  ssh wsp6.minic "cd /scratch/bp && bash e0_serve.sh 0 8367 $M e0base $AD && bash e0_serve.sh 1 8368 $M e0base $AD"
  for p in 8367 8368; do (ssh -N -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o ExitOnForwardFailure=yes -L $p:localhost:$p wsp6.minic > /dev/null 2>&1 &); done ;;
sweepattack) # 64 samples on the set-aside boards' fold-1 open + held-out verified lemmas for each (arm, LR); then e0.py sweeppick
  for h in wsp5 wsp6; do mkdir -p $E/sw; ssh $h.minic "cd /scratch/bp/e0 && tar cf - sw/*/steps.jsonl" | (cd $E && tar xf -); done
  for arm in C D; do for lr in 1e-5 3e-5 1e-4; do E0_LEAN_HOSTS=${E0_LEAN_HOSTS:-wsp.minic:130,rhbuild.minic:120} E0_LEAN_J=1 LEAN_MEM=16000 \
    nohup python3 scripts/analysis/e0.py attack "$arm@$lr" --setaside --n 64 --par 8 > $E/sweepattack_${arm}_$lr.log 2>&1 & done; done ;;
rl)        # main RL: final non-set-aside theorems x 2 folds x {C, D} at the chosen LRs (args: LR_C LR_D). RL_GPUS="host:g,g host:g..."
           # lists the free GPUs; jobs are dealt to per-host queues in proportion to their GPUs (rlworkers adds workers later)
  LRC=$2; LRD=$3; [ -z "$LRD" ] && { echo "usage: rl LR_C LR_D"; exit 2; }; RG=${RL_GPUS:-"wsp5:6 wsp6:0,1,2,5,7"}
  SLOTS=(); for hg in $RG; do h=${hg%%:*}; gs=${hg#*:}; for g in ${gs//,/ }; do SLOTS+=($h); done; done
  for h in $(printf '%s\n' "${SLOTS[@]}" | sort -u); do ssh $h.minic "mkdir -p /scratch/bp/e0/rlrun; touch /scratch/bp/e0/q_rl"; done
  i=0
  for t in ${TIDS//,/ }; do t=${t#t}; for f in 0 1; do for arm in C D; do
    lr=$([ $arm = C ] && echo $LRC || echo $LRD); h=${SLOTS[$((i % ${#SLOTS[@]}))]}; i=$((i+1))
    [ -e $E/rlqueued/${arm}_t${t}_f${f} ] && continue; mkdir -p $E/rlqueued; touch $E/rlqueued/${arm}_t${t}_f${f}
    ssh $h.minic "printf 'e0/rlrun/%s.log\t%s\n' ${arm}_t${t}_f${f} 'env LEAN_THREADS=1 $PY e0_rl.py e0/rl/t${t}_f${f}.json e0/rlrun/${arm}_t${t}_f${f} --arm $arm --lr $lr --gpu-hours 0.5 --lean-par 2' >> /scratch/bp/e0/q_rl"
  done; done; done
  for hg in $RG; do h=${hg%%:*}; gs=${hg#*:}; ssh $h.minic "cd /scratch/bp && for g in ${gs//,/ }; do setsid nohup bash e0_queue.sh \$g e0/q_rl > /dev/null 2>&1 < /dev/null & done" ; done ;;
serverl)   # after RL: each RL host serves the public base (e0base) + the C/D adapters it trained (e0/rlrun/{arm}_t{t}_f{f}/final, served as
           # C_t{t}_f{f}) on the GPUs in RL_SERVE ("host:g,g ..."); port 838g/839g/840g/841g on wsp5/6/7/8; then servers.json gets C/D with
           # "where" (adapter -> the urls of its host). Adapters stay where they were trained (no copies).
  WH=/tmp/e0_rlwhere.txt; : > $WH
  for hg in ${RL_SERVE:-"wsp5:0,1,2,3,4,5,6,7 wsp6:0,1,2,3,4,5,6,7"}; do h=${hg%%:*}; gs=${hg#*:}; pb=$((833 + ${h#wsp}))
    AD=$(ssh $h.minic "cd /scratch/bp && for d in e0/rlrun/*/final; do n=\${d#e0/rlrun/}; echo -n \"\${n%/final}=\$d \"; done")
    NA=$(echo $AD | wc -w); echo "$h: $NA adapters on GPUs $gs"
    ssh $h.minic "cd /scratch/bp && for g in ${gs//,/ }; do MAX_CPU_LORAS=$((NA + 4 > 16 ? NA + 4 : 16)) bash e0_serve.sh \$g $pb\$g $M e0base $AD; done"
    for g in ${gs//,/ }; do lsof -tiTCP:$pb$g -sTCP:LISTEN | xargs kill 2>/dev/null   # a stale tunnel to another host would hold the port
      (ssh -N -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o ExitOnForwardFailure=yes -L $pb$g:localhost:$pb$g $h.minic > /dev/null 2>&1 &)
      for a in $AD; do echo "${a%%=*} http://localhost:$pb$g/v1" >> $WH; done; done
  done
  python3 - $E/servers.json $WH <<'EOF'
import json, sys, collections
S = json.load(open(sys.argv[1])); W = collections.defaultdict(list)
for l in open(sys.argv[2]): a, u = l.split(); W[a].append(u)
for arm in "CD": S[arm] = {"model": arm + "_t{tid}_f{fold}", "where": {a: u for a, u in W.items() if a.startswith(arm + "_")}}
json.dump(S, open(sys.argv[1], "w"), indent=1); print({arm: len(S[arm]["where"]) for arm in "CD"})
EOF
  ;;
serveaw)   # weight-averaged arm: adapters e0/ad/Aw/t{t} = the winner's adapters with lora_alpha 32 -> 16 (W + dW/2, i.e. the average of
           # base and fine-tuned weights); built on wsp7/wsp8 from A (1 Jan 06:35 EST, before C/D were attacked; if C or D beats A, these rows
           # are renamed AwA and Aw is rebuilt from the winner). Served on wsp7 GPUs 1-3 (8362 8365 8366) and wsp8 GPUs 1-3 (8376-8378).
  AD=$(for t in ${TIDS//,/ }; do echo -n "Aw_${t}=e0/ad/Aw/$t "; done)
  ssh wsp7.minic "cd /scratch/bp && bash stop_ports.sh 8362 8365 8366 > /dev/null; i=1; for p in 8362 8365 8366; do bash e0_serve.sh \$i \$p $M e0base $AD; i=\$((i+1)); done"
  ssh wsp8.minic "cd /scratch/bp && bash stop_ports.sh 8376 8377 8378 > /dev/null; i=1; for p in 8376 8377 8378; do bash e0_serve.sh \$i \$p $M e0base $AD; i=\$((i+1)); done" ;;
rlworkers) # add RL queue workers: rlworkers HOST G,G,...   (e.g. after the loop frees its GPUs)
  ssh $2.minic "cd /scratch/bp && for g in ${3//,/ }; do setsid nohup bash e0_queue.sh \$g e0/q_rl > /dev/null 2>&1 < /dev/null & done" ;;
stoploop)  # after the loop: stop its practised/base servers on wsp5 and wsp6 (the public-base servers 8301 on wsp2 and 8307 on wsp3 stay)
  ssh wsp5.minic "bash /scratch/bp/stop_ports.sh 8320 8321 8322 8323 8324 8325 8327"; ssh wsp6.minic "bash /scratch/bp/stop_ports.sh 8332 8336 8343 8360" ;;
serve)     # after sft: LoRA servers on wsp6 GPUs 0-3 (public base + A/A0/B/E adapters on 8361, 8362; start provers + As on 8363, 8364)
  AD=$(for a in A A0 B E; do for t in ${TIDS//,/ }; do echo -n "${a}_${t}=e0/ad/$a/$t "; done; done)
  ssh wsp6.minic "cd /scratch/bp && bash e0_serve.sh 0 8361 $M e0base $AD && bash e0_serve.sh 1 8362 $M e0base $AD"
  S1=$(for t in ${H2//,/ }; do echo -n "As_${t}=e0/ad/As/$t "; done); S2=$(for t in ${H1//,/ }; do echo -n "As_${t}=e0/ad/As/$t "; done)
  ssh wsp6.minic "cd /scratch/bp && bash e0_serve.sh 2 8363 e0/start1 e0start1 $S1 && bash e0_serve.sh 3 8364 e0/start2 e0start2 $S2"
  for p in 8361 8362 8363 8364; do (ssh -N -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o ExitOnForwardFailure=yes -L $p:localhost:$p wsp6.minic > /dev/null 2>&1 &); done ;;
attack)    # one attack process per arm (args: ARM...), Lean on the wsp node + rhbuild, single-threaded checks
  shift; for a in "$@"; do E0_LEAN_HOSTS=${E0_LEAN_HOSTS:-wsp.minic:130,rhbuild.minic:120} E0_LEAN_J=1 LEAN_MEM=16000 nohup python3 scripts/analysis/e0.py attack $a --n 256 --par ${PAR:-24} > $E/attack_$a.log 2>&1 & done ;;
*) echo "phases: serveas servefull sweepserve sweepattack data sftarms sftstart servebase servearms stoploop sft serve sweep rl attack"; exit 2 ;;
esac
