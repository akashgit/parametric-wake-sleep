"""One wake-sleep cycle of the alien lab (resume-safe: every step is skipped when its output exists).

    python cycle.py K --wake-split SPLIT [--opus-calls N] [--arms exp,book] [--prev MODEL_DIR] [--skip-wake]

Cycle K:
  1. SLEEP  experience data = every verified proof from the wake files of cycles 0..K-1 (Opus + module; replay, so no
            overwriting); `book` arm = the generator's reference proofs for the same theorems. Each arm LoRA-trains the
            BASE prover (train_bp.py, bs 4, 3 epochs) on wsp3: exp on GPU 3, book on GPU 2.
  2. TEST   serve each trained model and measure the module alone on `heldout` and `heldout_deep` (8 samples).
  3. WAKE   (for cycle K+1) the exp model attempts SPLIT (8 samples); Opus (batches of 6, 2 rounds) attempts the
            theorems the module failed, up to --opus-calls calls. -> runs/alien/thA/cK/{mod,opus}_practice.jsonl
Layout: runs/alien/thA/c0 holds the base measurements and the wake of the base module (base_practice, opus_practice).
Remote: /scratch/alien/{data,models} on wsp3; ports 8311 (exp), 8312 (book); tunnel: ssh -N -L 8311:localhost:8311 -L 8312:localhost:8312 wsp3.minic
"""
import glob, json, os, subprocess, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.expanduser("~/frontier-math/wake-sleep/runs/alien/thA")
GPU_HOST = "wsp3.minic"; BASE = "/scratch/bp/models/DeepSeek-Prover-V2-7B"
ARM = {"exp": dict(gpu=3, port=8311), "book": dict(gpu=2, port=8312)}


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def sh(cmd, **kw):
    print("+", cmd if isinstance(cmd, str) else " ".join(cmd), flush=True)
    return subprocess.run(cmd, shell=isinstance(cmd, str), **kw)


def remote(cmd, check=True):
    return sh(["ssh", GPU_HOST, cmd], check=check, capture_output=True, text=True)


def wake_files(k):
    """Verified wake proofs of cycles 0..k-1, Opus first (preferred when capping proofs per theorem)."""
    fs = []
    for j in range(k):
        d = f"{R}/c{j}"
        fs += sorted(glob.glob(f"{d}/opus_practice*.jsonl")) + sorted(glob.glob(f"{d}/*_practice*.jsonl"))
    seen = []; [seen.append(f) for f in fs if f not in seen]
    return seen


def wait_server(port, mins=20):
    for _ in range(mins * 6):
        try: urllib.request.urlopen(f"http://localhost:{port}/v1/models", timeout=5); return True
        except Exception: time.sleep(10)
    return False


def start_train(k, arm, data_local):
    """Launch LoRA training of the base prover on the arm's GPU (nohup, survives ssh drops). -> model name."""
    name = f"c{k}_{arm}"; rd = "/scratch/alien"
    if remote(f"test -f {rd}/models/{name}/config.json", check=False).returncode == 0: return name
    sh(["scp", "-q", data_local, f"{GPU_HOST}:{rd}/data/{name}.jsonl"], check=True)
    g = ARM[arm]["gpu"]
    # free the GPU of OUR servers only (pid files we wrote); never touch other processes
    remote(f"cd {rd}; for p in serve_*.pid; do grep -qz 'CUDA_VISIBLE_DEVICES={g}' /proc/$(cat $p)/environ 2>/dev/null && kill $(cat $p); done; true", check=False)
    time.sleep(20)
    remote(f"cd {rd}; CUDA_VISIBLE_DEVICES={g} nohup ~/wsp/.venv/bin/python train_bp.py {BASE} data/{name}.jsonl models/{name} "
           f"--epochs 3 --bs 4 < /dev/null > train_{name}.log 2>&1 & echo $! > train_{name}.pid")
    return name


def wait_train(name):
    rd = "/scratch/alien"
    while True:
        r = remote(f"test -f {rd}/models/{name}/config.json && grep -q '^saved' {rd}/train_{name}.log && echo done || "
                   f"(kill -0 $(cat {rd}/train_{name}.pid) 2>/dev/null && echo running || echo dead)", check=False).stdout.strip()
        if r == "done": return
        if r == "dead": raise SystemExit(f"training {name} died: " + remote(f"tail -5 {rd}/train_{name}.log", check=False).stdout)
        time.sleep(60)


def serve(arm, name):
    g, port = ARM[arm]["gpu"], ARM[arm]["port"]
    remote(f"bash /scratch/alien/serve_alien.sh {g} {port} {name} /scratch/alien/models/{name}")
    if not wait_server(port): raise SystemExit(f"server {name} did not come up")


def prover(split, out, port, model):
    if os.path.exists(out) and sum(1 for _ in open(out)) >= len(json.load(open(f"{R}/splits.json"))[split]): return
    sh([sys.executable, f"{HERE}/lab.py", "prover", R, split, out, "--url", f"http://localhost:{port}/v1", "--model", model, "--n", "8"], check=True)


def main():
    k = int(sys.argv[1]); d = f"{R}/c{k}"; os.makedirs(d, exist_ok=True)
    arms = arg("--arms", "exp,book").split(",")
    sd = f"{d}/sleep"
    if not os.path.exists(f"{sd}/experience.jsonl"):
        sh([sys.executable, f"{HERE}/sleep_data.py", R, sd] + wake_files(k), check=True)
    names = {}
    for arm in arms:
        data = f"{sd}/{'experience' if arm == 'exp' else 'textbook'}.jsonl"
        names[arm] = start_train(k, arm, data)
    for arm in arms: wait_train(names[arm])
    for arm in arms:
        serve(arm, names[arm])
        for split in ["heldout", "heldout_deep"]:
            prover(split, f"{d}/{arm}_{split}.jsonl", ARM[arm]["port"], names[arm])
    sh([sys.executable, f"{HERE}/lab.py", "report"] + sorted(glob.glob(f"{d}/*_heldout*.jsonl")))
    if "--skip-wake" in sys.argv: return
    split = arg("--wake-split", "practice2")
    mod = f"{d}/mod_practice.jsonl"
    prover(split, mod, ARM["exp"]["port"], names["exp"])
    failed = [json.loads(l)["name"] for l in open(mod) if not (json.loads(l)["ok"] or json.loads(l).get("ok_lenient"))]
    json.dump(failed, open(f"{d}/mod_failed.json", "w"))
    calls = arg("--opus-calls", 60)
    if calls > 0:
        sh([sys.executable, f"{HERE}/lab.py", "opus", R, split, f"{d}/opus_practice.jsonl", "--names", f"{d}/mod_failed.json",
            "--batch", "6", "--rounds", "2", "--par", "10", "--max-calls", str(calls), "--shuffle"], check=True)
    sh([sys.executable, f"{HERE}/lab.py", "report", mod, f"{d}/opus_practice.jsonl"])


if __name__ == "__main__":
    main()
