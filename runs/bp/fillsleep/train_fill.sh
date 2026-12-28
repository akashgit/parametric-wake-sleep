#!/bin/bash
# Mac-side: wait for hole data, make datasets, train 3 fill modules on wsp3 GPUs 2/3, serve them on 8305-8307.
D=~/frontier-math/wake-sleep/runs/bp/fillsleep
while ! grep -q DONE $D/holes_f14.log; do sleep 30; done
python3 - <<'PY'
import json
d=[json.loads(l) for l in open("/Users/akasriva/frontier-math/wake-sleep/runs/bp/fillsleep/holes_f14.jsonl")]
w=[x for x in d if x["kind"]=="whole"]
open("/Users/akasriva/frontier-math/wake-sleep/runs/bp/fillsleep/whole_f14.jsonl","w").writelines(json.dumps(dict(prompt=x["prompt"],response=x["response"]))+"\n" for x in w)
open("/Users/akasriva/frontier-math/wake-sleep/runs/bp/fillsleep/wholeholes_f14.jsonl","w").writelines(json.dumps(dict(prompt=x["prompt"],response=x["response"]))+"\n" for x in d)
print(len(w), len(d))
PY
ssh wsp3.minic 'mkdir -p /scratch/bp/fill'
scp -q $D/whole_f14.jsonl $D/wholeholes_f14.jsonl wsp3.minic:/scratch/bp/fill/
ssh wsp3.minic 'cd /scratch/bp && PY=~/wsp/.venv/bin/python
(CUDA_VISIBLE_DEVICES=2 $PY train_bp.py models/DeepSeek-Prover-V2-7B fill/whole_f14.jsonl fill/fw > fill/train_fw.log 2>&1;
 CUDA_VISIBLE_DEVICES=2 $PY train_bp.py studied fill/wholeholes_f14.jsonl fill/fsh > fill/train_fsh.log 2>&1) &
CUDA_VISIBLE_DEVICES=3 $PY train_bp.py models/DeepSeek-Prover-V2-7B fill/wholeholes_f14.jsonl fill/fh > fill/train_fh.log 2>&1
wait
bash serve_bp.sh 2 8305 bpfw /scratch/bp/fill/fw 0.42
bash serve_bp.sh 3 8306 bpfh /scratch/bp/fill/fh 0.88
sleep 90
bash serve_bp.sh 2 8307 bpfsh /scratch/bp/fill/fsh 0.42
for p in 8305 8306 8307; do for i in $(seq 60); do curl -s localhost:$p/v1/models >/dev/null && break; sleep 10; done; done
ls fill; tail -2 fill/train_*.log'
for p in 8305 8306 8307; do nohup ~/bin/tun.sh wsp3.minic $p > /dev/null 2>&1 & done; sleep 8
for p in 8305 8306 8307; do curl -s -m 5 localhost:$p/v1/models | head -c 100; echo; done
echo TRAINED_AND_SERVED
