"""Lean checks over several hosts (E0's checker, shared): `install(B)` replaces bpwake's B.lean with a pool over the hosts in
LEAN_HOSTS / LEAN_HOSTS_FILE ("host:slots[@first],..."), one lock file per slot (/tmp/pc/locks/bplean_{host}_{i}, the same files as
B.slot and e0.py, so tools sharing a host never oversubscribe it). The file is re-read every 60 s. Same limits as B.lean: `lean -M`,
the memory watchdog, a 1180 s kill; a run killed at the time limit says "excessive time". Without LEAN_HOSTS(_FILE), B.lean is kept."""
import fcntl, os, random, re, subprocess, threading, time

HOSTS, _t, _hl, _rr = [], [0.0], threading.Lock(), [0]


def _parse(txt):
    return [(h.split(":")[0], int(h.split(":")[1].split("@")[0]), int(h.split("@")[1]) if "@" in h else 0) for h in txt.split(",") if h.strip()]


def _refresh():
    f = os.environ.get("LEAN_HOSTS_FILE", "")
    if not f or time.time() - _t[0] < 60: return
    _t[0] = time.time()
    try:
        new = _parse(open(f).read().strip())
        if new: HOSTS[:] = new
    except OSError: pass


def install(B):
    HOSTS[:] = _parse(os.environ.get("LEAN_HOSTS", "")); _refresh()
    if not HOSTS: return False
    S = B.S; J = int(os.environ.get("LEAN_THREADS", 1))

    def on(h, i, src):
        ssh = [f"ControlPath=/tmp/pc/ssh-%C-h{i // 8}" if x.startswith("ControlPath=") else x for x in S.SSH]
        cmd = (f'cd {S.RBASE}/grh && f=$(mktemp /tmp/bpXXXXXX.lean) && cat > $f && timeout -s KILL 1180 lake env lean -M {B.LEAN_MEM} -j {J} $f; '
               f'rc=$?; [ -f $f.memkill ] && echo "excessive memory (watchdog killed this check)"; rm -f $f $f.memkill; exit $rc')
        err = ""
        for attempt in range(6):
            t0 = time.time()
            try:
                r = subprocess.run(ssh + [h, S.RENV + cmd], input=src.encode(), capture_output=True, timeout=1200)
                out = (r.stdout + r.stderr).decode(errors="replace"); rc = r.returncode
                if rc == 255 and attempt < 5 and not re.search(r":\d+:\d+: (error|warning)", out):
                    time.sleep(random.uniform(10, 30) * (attempt + 1)); continue
                if rc == 137 and time.time() - t0 > 1150: out += "\nexcessive time (remote timeout, 1180 s)"
                if rc == 0 and B.CRASH.search(out): rc = 99
                return rc, out
            except subprocess.TimeoutExpired: return 1, "error: timeout"
            except Exception as e: err = str(e); time.sleep(10)
        return 1, f"error: ssh {err}"

    def lean(src):
        os.makedirs("/tmp/pc/locks", exist_ok=True)
        while True:
            with _hl: _refresh(); start = _rr[0]; _rr[0] += 1
            for k in range(len(HOSTS)):
                h, n, o = HOSTS[(start + k) % len(HOSTS)]
                for i in range(o, o + n):
                    f = open(f"/tmp/pc/locks/bplean_{h.split('.')[0]}_{i}", "w")
                    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except OSError: f.close(); continue
                    try: return on(h, i, src)
                    finally: fcntl.flock(f, fcntl.LOCK_UN); f.close()
            time.sleep(2)

    B.lean = lean
    return True
