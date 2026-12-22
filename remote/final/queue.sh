while pgrep -f "eval_math.py edits/think2_loopexit final/edit" >/dev/null; do sleep 20; done
.venv/bin/python eval_math.py edits/noop final/noop_think_math500.json --thinking 2>/dev/null | tail -1 > final/noop_think_math500.sum
.venv/bin/python eval_math.py edits/think2_loopexit final/edit_think_math500.json --thinking 2>/dev/null | tail -1 > final/edit_think_math500.sum
.venv/bin/python eval_math.py edits/noop final/noop_think_gsm8k.json --thinking --gsm8k --n 500 2>/dev/null | tail -1 > final/noop_think_gsm8k.sum
echo QUEUE_DONE > final/queue.done
