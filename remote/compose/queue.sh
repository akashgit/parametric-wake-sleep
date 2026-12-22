until grep -q SGD_DONE ~/wsp/op/sgd_all.log; do sleep 30; done
cd ~/wsp
GPU_UTIL=0.45 .venv/bin/python eval_math.py edits/compose_D_R1 final/compose_think_math500.json --thinking 2>/dev/null | tail -1
GPU_UTIL=0.45 .venv/bin/python eval_math.py edits/compose_D_R1 final/compose_math500.json 2>/dev/null | tail -1
echo COMPOSE_DONE > compose/done
