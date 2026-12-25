"""End-to-end check of the deliverable: run predict.py on val as a subprocess (timed), then score its output positionally (score_pred.py)."""
import subprocess, sys, time
t0 = time.time()
r = subprocess.run([sys.executable, "predict.py", "val.jsonl", "pred_val.jsonl"], capture_output=True, text=True)
print(r.stdout[-3000:]); print(r.stderr[-3000:] if r.returncode else "", "returncode", r.returncode)
print(f"predict.py wall time {time.time() - t0:.0f}s")
r = subprocess.run([sys.executable, "score_pred.py", "pred_val.jsonl"], capture_output=True, text=True); print(r.stdout, r.stderr[-2000:])
