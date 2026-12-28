"""ONLINE SLEEP for the overflow experiment: wake (Opus compresses files) -> sleep (the prover is trained on Opus's edits so far
with Opus's recipe, continuing from the previous cycle's cleaned model: fine-tune, clean up, fine-tune, clean up ...) -> the new
skills model serves the --skill post-pass for the next files.

    python online_sleep.py RUN TASK CYCLE [--gpu 0] [--port 8102] [--name skill]
Data = seed pairs (Bessel runs, Bessel 9-12 held out) + pairs from Opus's own accepted versions in this run
(~/agent-ws/rh-RUN-TASK/opus/...). Called by rhrun.py --sleep-every K; blocks until the new model is served.
"""
import json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe as P
import skill_data as SD

HOST = "wsp.minic"; R = "~/wsp/pc"; PY = "~/wsp/.venv/bin/python"
HOLD = {"SobolevBound.lean", "OpenCellBound.lean", "OpenCellPairing.lean", "Orthonormality.lean"}


def sh(cmd, check=True):
    print("[online_sleep]", cmd[:200], flush=True)
    return subprocess.run(["ssh", HOST, cmd], check=check, capture_output=True, text=True).stdout


def main():
    run, task, cyc = sys.argv[1], sys.argv[2], int(sys.argv[3])
    gpu, port, name = P.arg("--gpu", "0"), P.arg("--port", "8102"), P.arg("--name", "skill")
    recs, st, seen = SD.collect(HOLD, {"bessel"}, "[pe]*")   # seed: pilot* + expB* Bessel runs only (no runs on this task)
    od = os.path.expanduser(f"~/agent-ws/rh-{run}-{task}/opus"); n = 0
    for root, _, fs in os.walk(od):
        for fn in fs:
            p = os.path.join(root, fn); rel = os.path.relpath(p, od)
            r = SD.pairs(task, rel, open(p).read(), run, seen); recs += r; n += len(r)
    st[f"{run}/own"] = n
    loc = f"/tmp/pc/online/{run}/c{cyc}"
    rd = f"{R}/online/{run}"
    # resume safety: the remote chain survives a dropped ssh (e.g. a Mac reboot), so never start a duplicate cycle
    while sh(f"pgrep -f '[c]sleep_train.py .*online/{run}/c{cyc}/' || true", check=False).strip():
        print("[online_sleep] cycle", cyc, "already training on the GPU; waiting", flush=True); time.sleep(60)
    if "saved" in sh(f"grep -s 'saved.*/c{cyc}/comb' {rd}/c{cyc}/clean.log || true", check=False):   # cycle already finished
        if f'"{name}"' not in sh(f"curl -s localhost:{port}/v1/models || true", check=False):
            sh(f"cd {R} && (kill $(cat serve_{name}.pid) 2>/dev/null; sleep 10; bash serve.sh {gpu} {port} {name} {rd}/c{cyc}/comb) < /dev/null")
    else:
        SD.write(loc, recs, st)
        sh(f"mkdir -p {rd}/c{cyc}"); subprocess.run(["scp", "-q", f"{loc}/wake.jsonl", f"{HOST}:{rd.replace('~', '~')}/c{cyc}/wake.jsonl"], check=True)
        init = f"--init {rd}/c{cyc - 1}/comb" if cyc > 1 else ""   # sleep starts from, and clean-up is measured against, this cycle's starting model
        sh(f"cd {R} && (kill $(cat serve_{name}.pid) 2>/dev/null; sleep 10; "
           f"CUDA_VISIBLE_DEVICES={gpu} {PY} csleep_train.py sleep models/DeepSeek-Prover-V2-7B {rd}/c{cyc}/wake.jsonl cs2/general_snap.jsonl {rd}/c{cyc} {init} > {rd}/c{cyc}/sleep.log 2>&1 && "
           f"CUDA_VISIBLE_DEVICES={gpu} {PY} csleep_train.py clean models/DeepSeek-Prover-V2-7B {rd}/c{cyc}/wake.jsonl cs2/general_snap.jsonl {rd}/c{cyc} {init} > {rd}/c{cyc}/clean.log 2>&1 && "
           f"rm -rf {rd}/c{cyc}/grad {rd}/c{cyc - 1}/comb; "   # disk: keep only the newest cleaned model (~13 GB per checkpoint); only after a successful clean
           f"M={rd}/c{cyc}/comb; [ -d $M ] || M={rd}/c{cyc - 1}/comb; bash serve.sh {gpu} {port} {name} $M) < /dev/null")   # a failed cycle keeps serving the previous model
    for _ in range(60):
        try: urllib.request.urlopen(f"http://localhost:{port}/v1/models", timeout=10); break
        except Exception: time.sleep(10)
    if "saved" not in sh(f"grep -s 'saved.*/c{cyc}/comb' {rd}/c{cyc}/clean.log || true", check=False):
        print("[online_sleep] cycle", cyc, "FAILED (no cleaned model); previous model still served", flush=True); return
    os.makedirs(loc, exist_ok=True)
    json.dump(dict(cycle=cyc, pairs=len(recs), own=n, t=time.time()), open(f"{loc}/done.json", "w")); print("[online_sleep] served", name, cyc, flush=True)


if __name__ == "__main__":
    main()
