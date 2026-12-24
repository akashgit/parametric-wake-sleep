"""Chunked compression (C0, no memory): Opus sees ONE declaration at a time, plus the file's context
(imports, opens, variables and the statements of earlier declarations), never the rest of the long proof.
Each chunk is a fresh `claude -p` session with a small check budget. Accepted replacements are spliced into the
running file; the final file is scored with check.py.

    python chunked.py TASK RUNNAME [--budget 6] [--min-size 250] [--memory none]
"""
import json, os, re, shutil, subprocess, sys
PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, PC)
from flatten import blocks, split_decl, strip_comments, HDR
from check import check, body_size

BRIEF = """# Task: shorten ONE declaration of a Lean 4 / Mathlib file

You see one declaration (`chunk.lean`) from a long Lean 4 file that compiles against a recent Mathlib, plus the file's context (`context.lean`: imports, `open`/`variable` lines and the statements of earlier declarations, with proofs omitted). The proof in `chunk.lean` is long and redundant. Rewrite it so that it is **as short as possible** and the whole file still compiles.

## Rules (enforced)
- The declaration's **name, statement and attributes** must stay the same.
- You may put **new helper `theorem`/`lemma` declarations** before it in your replacement. They count toward the size. No new `def`/`instance`/`axiom`.
- **Banned:** `sorry`, `admit`, `native_decide`.
- **Size:** non-whitespace characters outside comments.

## Tool
```
pcc check FILE   # splice FILE in place of the chunk, compile the whole file, verify, score. Budget: {budget} checks.
```

## Deliverable
`final_chunk.lean`: your best replacement (it must have passed `pcc check`). If nothing passes, copy `chunk.lean` unchanged.
"""

PCC = """#!/bin/sh
# pcc check FILE: splice FILE into the running file in place of the chunk, then verify and score.
set -eu
. ./.pcc
mkdir -p .checks; n=$(ls .checks | grep -c json || true)
[ "${1:-}" = check ] || { echo "usage: pcc check FILE"; exit 1; }
[ "$n" -lt "$BUDGET" ] || { echo "check budget exhausted ($n/$BUDGET)"; exit 1; }
f=.checks/$(printf %03d $n).lean; cp "$2" "$f"
python3 "$PC/agent/chunked.py" --splice-check "$STATE" "$NAME" "$f" "$TASK" > "$f.json"
python3 -c "import json,sys;r=json.load(open('$f.json'));print('OK' if r['ok'] else 'REJECTED','| chunk size',r['chunk_size'],'| original chunk size',r['chunk_size0']);print('' if r['ok'] else r['problems']);print(r.get('errors','')[-3500:])"
echo "[checks used: $((n+1))/$BUDGET]"
"""


def find_block(text, name):
    B = blocks(text)
    for i, b in enumerate(B):
        l = next((l for l in b.split("\n") if HDR.match(l)), None)
        if l and HDR.match(l).group(2) == name: return B, i
    return B, None


def splice(text, name, new):
    B, i = find_block(text, name)
    B[i] = new.rstrip("\n") + "\n"
    return "\n".join(B)


def context_view(text, upto_name):
    """Imports, open/variable/section lines and statements (no proofs) of declarations before `upto_name`."""
    out = []
    for b in blocks(text):
        l = next((l for l in b.split("\n") if HDR.match(l)), None)
        if l and HDR.match(l).group(2) == upto_name: break
        sd = split_decl(b)
        if sd: out.append(sd[0] + sd[1].rstrip() + " := …")
        elif re.match(r"\s*(public\s+)?(import|module|open|variable|section|namespace|end|noncomputable|universe|@\[|attribute|set_option)", b) or b.startswith("public section"):
            out.append(b.rstrip())
        elif re.match(r"\s*(/--|def|abbrev|instance|structure|class|inductive)", strip_comments(b).strip() or b):
            out.append(b.rstrip())  # definitions are context, shown in full
    return "\n".join(out)


def splice_check(state, name, cand, task):
    cur = open(state).read(); new = open(cand).read()
    B, i = find_block(cur, name); old = B[i]
    tmp = cand + ".full.lean"; open(tmp, "w").write(splice(cur, name, new))
    r = check(task, tmp)
    r["chunk_size"] = len(re.sub(r"\s", "", strip_comments(new))); r["chunk_size0"] = len(re.sub(r"\s", "", strip_comments(old)))
    # a chunk must not delete or rename other declarations: check() already enforces all targets present
    return r


def main():
    if sys.argv[1] == "--splice-check":
        print(json.dumps(splice_check(*sys.argv[2:6]))); return
    task_name, run = sys.argv[1], sys.argv[2]
    budget = int(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else 6
    min_size = int(sys.argv[sys.argv.index("--min-size") + 1]) if "--min-size" in sys.argv else 250
    task = f"{PC}/bench/{task_name}"; meta = json.load(open(f"{task}/meta.json"))
    runl = f"{PC}/../runs/proofcomp/{run}/{task_name}"; os.makedirs(runl, exist_ok=True)
    ws0 = os.path.expanduser(f"~/agent-ws/pc-{run}-{task_name}"); os.makedirs(ws0, exist_ok=True)
    state = f"{ws0}/state.lean"; shutil.copy(f"{task}/flat.lean", state)
    log = []
    for name in meta["targets"]:
        cur = open(state).read(); B, i = find_block(cur, name)
        if i is None: continue
        blk = B[i]; size0 = len(re.sub(r"\s", "", strip_comments(blk)))
        if size0 < min_size: continue
        ws = f"{ws0}/chunk_{name.replace('.', '_')}"; os.makedirs(ws, exist_ok=True)
        open(f"{ws}/chunk.lean", "w").write(blk); open(f"{ws}/context.lean", "w").write(context_view(cur, name))
        open(f"{ws}/BRIEF.md", "w").write(BRIEF.format(budget=budget))
        open(f"{ws}/.pcc", "w").write(f"STATE={state}\nNAME={name}\nTASK={task}\nPC={PC}\nBUDGET={budget}\n")
        open(f"{ws}/pcc", "w").write(PCC); os.chmod(f"{ws}/pcc", 0o755)
        env = dict(os.environ, PATH=f"{ws}:" + os.environ["PATH"])
        with open(f"{runl}/chunk_{name.replace('.', '_')}.jsonl", "w") as tf:
            subprocess.run(["claude", "-p", open(f"{ws}/BRIEF.md").read(), "--model", "opus", "--output-format", "stream-json", "--verbose",
                            "--allowedTools", "Bash(pcc:*)", "Bash(./pcc:*)", "Read(./**)", "Write(./**)", "Edit(./**)",
                            "--disallowedTools", "Read(//Users/**/frontier-math/**)", "Read(../**)", "Bash(cat:*)", "Bash(find:*)", "Bash(grep:*)"],
                           cwd=ws, env=env, stdout=tf, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=3600)
        fc = f"{ws}/final_chunk.lean"; acc = False; size1 = size0
        if os.path.exists(fc):
            r = splice_check(state, name, fc, task)
            if r["ok"] and r["chunk_size"] < size0:
                newtext = splice(open(state).read(), name, open(fc).read())
                open(state, "w").write(newtext); acc = True; size1 = r["chunk_size"]
        log.append(dict(name=name, size0=size0, size1=size1, accepted=acc)); print(log[-1], flush=True)
        json.dump(log, open(f"{runl}/chunks.json", "w"), indent=1)
    r = check(task, state); shutil.copy(state, f"{runl}/final.lean")
    json.dump({k: v for k, v in r.items() if k != "errors"}, open(f"{runl}/score.json", "w"))
    print(task_name, {k: v for k, v in r.items() if k != "errors"})


if __name__ == "__main__":
    main()
