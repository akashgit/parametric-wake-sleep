"""Restart rhrun drivers right after their current chunk finishes, so they pick up new code without losing an Opus session.
    python3 restart_at_boundary.py RUN [RUN ...]      (task: frames)
Once a run's chunks.json has grown, kill the driver's whole process tree (driver, claude -p, checks) and let resume.sh relaunch it
(resume-safe: finished files are skipped; the just-started next chunk restarts from scratch).
"""
import json, os, subprocess, sys, time

RUNS = os.path.expanduser("~/frontier-math/wake-sleep/runs/proofcomp_rh")
RESUME = os.path.expanduser("~/frontier-math/wake-sleep/scripts/resume.sh")


def n(r):
    try: return len(json.load(open(f"{RUNS}/{r}/frames/chunks.json")))
    except Exception: return 0


def tree(p):
    kids = subprocess.run(["pgrep", "-P", str(p)], capture_output=True, text=True).stdout.split()
    return [str(p)] + [q for k in kids for q in tree(k)]


base = {r: n(r) for r in sys.argv[1:]}
todo = list(base)
while todo:
    time.sleep(15)
    for r in list(todo):
        if n(r) <= base[r]: continue
        time.sleep(5)
        pid = subprocess.run(["pgrep", "-f", f"rhrun.py .* {r} "], capture_output=True, text=True).stdout.split()
        if pid:
            subprocess.run(["kill"] + tree(pid[0]))
            print(f"[restart] {r} after chunk {n(r)} (killed tree of {pid[0]}) {time.strftime('%H:%M')}", flush=True)
        todo.remove(r); time.sleep(3)
        out = subprocess.run(["bash", RESUME], capture_output=True, text=True).stdout
        print("\n".join(l for l in out.splitlines() if "relaunching" in l), flush=True)
print("[restart] all done", time.strftime("%H:%M"), flush=True)
