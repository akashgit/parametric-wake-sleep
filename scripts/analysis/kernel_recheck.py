"""Independent kernel re-check of solves on RH-Lean theorems: the real file prefix + the solve's source is compiled to an .olean
(lean --root) and replayed through Lean's kernel by `leanchecker` in a fresh process.
Usage: LEAN_REMOTE=host python3 scripts/analysis/kernel_recheck.py FILE.jsonl [--out LOG]   (rows with solved=True and 'src')"""
import sys, os, json, hashlib
_argv = sys.argv; sys.argv = ["fps.py", "kc", "A", "--items", os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/adapt2/main/definitive38.json")]
import importlib.util
sp = importlib.util.spec_from_file_location("fps", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fps.py")); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
sys.argv = _argv; B = F.B; KC = "/tmp/loop_kc"
ITEMS = {x["tid"]: x for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/definitive38.json")))}
for l in open(sys.argv[1]):
    d = json.loads(l)
    if not d.get("solved") or not d.get("src"): continue
    x = ITEMS[d["tid"]]; src = F.real_head(x) + d["src"].strip("\n") + "\n"
    mod = f"KC{d['tid']}" + hashlib.md5(src.encode()).hexdigest()[:8]
    cmd = (f"cd {B.S.RBASE}/grh && mkdir -p {KC} && f={KC}/{mod}.lean && cat > $f && "
           f"timeout -s KILL 1500 lake env lean --root={KC} -M 16000 -j 2 -o {KC}/{mod}.olean $f > {KC}/{mod}.log 2>&1; rc=$?; "
           f"if [ $rc -ne 0 ]; then echo COMPILE_FAIL $rc; tail -5 {KC}/{mod}.log; exit 0; fi; "
           f"timeout -s KILL 2400 lake env bash -c 'LEAN_PATH=$LEAN_PATH:{KC} leanchecker {mod}' 2>&1 | tail -5; echo KC_RC ${{PIPESTATUS[0]}}; rm -f {KC}/{mod}.*")
    r = B._remote(0, cmd, 4000, src.encode()); o = (r.stdout + r.stderr).decode(errors="replace")
    print(json.dumps(dict(tid=d["tid"], cond=d.get("cond"), arm=d.get("arm"), kernel_ok="KC_RC 0" in o, tail=o[-300:])), flush=True)
