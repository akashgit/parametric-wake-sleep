"""Remote side of the checker (runs on the Lean workspace). Reads a JSON list [{"id", "src"}] on stdin, compiles every
file with plain `lean` (Lean core, no lake project), at most 16 Lean processes in total across all concurrent callers
(flock slots), and prints a JSON list [{"id", "rc", "out", "secs"}].

    python3 lean_batch.py [--par 16] [--timeout 60] < jobs.json
"""
import concurrent.futures as cf, fcntl, json, os, subprocess, sys, tempfile, time

LEAN = [os.path.expanduser("~/.elan/bin/lean"), "+leanprover/lean4:v4.35.0"]
ROOT = "/scratch/alien"; SLOTS = 16


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def slot():
    os.makedirs(f"{ROOT}/locks", exist_ok=True)
    while True:
        for i in range(SLOTS):
            f = open(f"{ROOT}/locks/slot{i}", "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
            except OSError: f.close()
        time.sleep(0.05)


def run(job, timeout):
    os.makedirs(f"{ROOT}/tmp", exist_ok=True)
    fd, path = tempfile.mkstemp(suffix=".lean", dir=f"{ROOT}/tmp")
    with os.fdopen(fd, "w") as f: f.write(job["src"])
    lk = slot(); t0 = time.time()
    try:
        r = subprocess.run(LEAN + [path], capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        rc, out = r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired: rc, out = 124, "error: timeout"
    finally:
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
        os.unlink(path)
    return dict(id=job["id"], rc=rc, out=out.replace(path, "F.lean")[-200000:], secs=round(time.time() - t0, 2))


def main():
    jobs = json.load(sys.stdin)
    par, timeout = arg("--par", 16), arg("--timeout", 60)
    with cf.ThreadPoolExecutor(par) as ex:
        res = list(ex.map(lambda j: run(j, timeout), jobs))
    json.dump(res, sys.stdout)


if __name__ == "__main__":
    main()
