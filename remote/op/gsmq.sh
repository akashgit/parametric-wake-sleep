until test -f compose/done; do sleep 30; done
for m in L1 noop; do HF_HUB_OFFLINE=1 .venv/bin/python eval_math.py edits/$m final/gsm200_$m.json --gsm8k --n 200 > op/gsm200_$m.log 2>&1; done
touch op/gsmq.done
