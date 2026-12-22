.venv/bin/python eval_math.py edits/repD final/repD_think_math500.json --thinking 2>/dev/null | tail -1
.venv/bin/python eval_math.py edits/repD final/repD_think_gsm8k.json --thinking --gsm8k --n 500 2>/dev/null | tail -1
.venv/bin/python eval_math.py edits/repD final/repD_math500.json 2>/dev/null | tail -1
echo Q2DONE > final/queue2.done
