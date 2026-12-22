"""E0c audit: flag fitting/optimization (forbidden) and access outside the workspace.  python3 e0c/audit.py RUN"""
import json, re, sys
from pathlib import Path

run = Path(sys.argv[1])
FIT = [r"lstsq", r"pinv", r"\.backward\(", r"optim\.", r"scipy\.optimize", r"minimize\(", r"linprog", r"milp",
       r"torch", r"sklearn", r"gradient", r"\bsolve\(", r"random\.(normal|uniform|rand)"]
OUT = [r"runs/", r"\.\./", r"B_s\d", r"make_b", r"sgd_baseline", r"server\.py"]
cmds = []
for line in (run / "transcript.jsonl").read_text().splitlines() if (run / "transcript.jsonl").exists() else []:
    try: ev = json.loads(line)
    except json.JSONDecodeError: continue
    msg = ev.get("message") if isinstance(ev, dict) else None
    content = msg.get("content") if isinstance(msg, dict) else None
    for b in content if isinstance(content, list) else []:
        if isinstance(b, dict) and b.get("type") == "tool_use":
            cmds.append(json.dumps(b.get("input", {})))
srcs = [(f.name, f.read_text(errors="ignore")) for f in (run / "workspace").glob("**/*.py")] if (run / "workspace").exists() else []
flags = [("FIT?", p, c[:160]) for c in cmds for p in FIT if re.search(p, c)]
flags += [("FIT? (script)", p, n) for n, s in srcs for p in FIT if re.search(p, s)]
flags += [("OUTSIDE?", p, c[:160]) for c in cmds for p in OUT if re.search(p, c)]
print(f"audit {run.name}: {len(cmds)} tool calls, {len(flags)} flags")
for f in flags[:25]: print("   ", f)
sys.exit(2 if flags else 0)
