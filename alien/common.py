"""Shared pieces of the alien lab: theory/theorem loading, prompts, proof extraction and the Lean checker.

Checker: candidates are batch-compiled (several per file, renamed NAME_c{i}) on the Lean workspace; every candidate that
looks clean is then recompiled ALONE with `#print axioms` (a broken candidate, e.g. an unterminated comment, can hide
errors in later ones). Rejected outright: sorry, admit, native_decide, decide, grind, omega, aesop, exact?/
apply?/rw?, new commands (axiom, theorem, macro, set_option, ...). Accepted axioms: none or propext/Quot.sound/
Classical.choice (anything else, e.g. sorryAx, fails).
"""
import json, os, re, subprocess, time

ROOT = os.path.expanduser("~/frontier-math/wake-sleep")
LEAN_HOST = os.environ.get("ALIEN_LEAN_HOST", "wsp.minic")
REMOTE_CODE = "/scratch/alien/code"
SSH = ["ssh", "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/alien-ssh-%C", "-o", "ControlPersist=600",
       "-o", "ServerAliveInterval=30"]

BANNED = re.compile(r"\b(sorry|admit|native_decide|decide|grind|omega|aesop|bv_decide|polyrith|exact\?|apply\?|rw\?|"
                    r"hint|axiom|unsafe|implemented_by|extern|sorryAx|Lean\.Elab|run_tac|by_elab)\b|exact\?|apply\?|rw\?|#exit|#eval")
COMMAND = re.compile(r"^\s*(theorem|lemma|def|abbrev|axiom|instance|macro|macro_rules|syntax|elab|attribute|set_option|"
                     r"namespace|section|variable|universe|opaque|notation|infix|infixl|infixr|prefix|postfix|class|structure|"
                     r"inductive|open|export|end|#\w+|@\[)\b", re.M)
OK_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}


def strip_comments(s):
    s = re.sub(r"/-.*?-/", " ", s, flags=re.S)
    return re.sub(r"--[^\n]*", "", s)


def banned(body):
    if body is None: return "no proof"
    b = strip_comments(body)
    if "/-" in b: return "unterminated comment"
    m = BANNED.search(b)
    if m: return f"banned: {m.group(0)}"
    m = COMMAND.search(b)
    if m: return f"banned command: {m.group(1)}"
    return None


# ---------- theory / theorems ----------
class Theory:
    def __init__(self, tdir):
        self.dir = tdir
        self.th = json.load(open(f"{tdir}/theory.json"))
        self.name = self.th["name"]
        hdr = open(f"{tdir}/Theory.lean").read()
        self.header = hdr[:hdr.rindex(f"end {self.name}")].rstrip() + "\n\n"
        self.footer = f"\nend {self.name}\n"

    def stmt(self, t, name=None):
        return f"theorem {name or t['name']} ({' '.join(t['vars'])} : α) : {t['stmt_body']}"

    def theorems(self, split=None):
        p = f"{self.dir}/splits.json"
        T = [json.loads(l) for l in open(f"{self.dir}/theorems_named.jsonl")]
        if split is None: return T
        names = set(json.load(open(p))[split])
        return [t for t in T if t["name"] in names]


# ---------- Lean ----------
def remote_lean(srcs, timeout=60, host=LEAN_HOST):
    """srcs: list of Lean sources -> list of (rc, out). One ssh round trip; the remote side runs <=16 Lean processes."""
    if not srcs: return []
    jobs = json.dumps([dict(id=i, src=s) for i, s in enumerate(srcs)]).encode()
    for attempt in range(5):
        try:
            r = subprocess.run(SSH + [host, f"ulimit -n 65536; python3 {REMOTE_CODE}/lean_batch.py --timeout {timeout}"],
                               input=jobs, capture_output=True, timeout=600 + 2 * timeout * len(srcs) // 16)
            res = json.loads(r.stdout.decode())
            res.sort(key=lambda d: d["id"])
            return [(d["rc"], d["out"]) for d in res]
        except Exception as e:
            err = f"{e} {r.stderr.decode()[-300:] if 'r' in dir() else ''}"; time.sleep(10)
    return [(1, f"INFRA: {err}")] * len(srcs)


ERR = re.compile(r"F\.lean:(\d+):\d+: error[^\n]*(?:\n(?!F\.lean:)[^\n]*)*")
SORRY = re.compile(r"F\.lean:(\d+):\d+: warning: declaration uses 'sorry'")


def check_many(theory, items, max_confirm=2, timeout=60):
    """items: list of (theorem, [proof bodies]). -> list of lists of (ok, msg) aligned with the proofs.
    A proof body is the text after `:=` (e.g. ' by\\n  rw [...]')."""
    results = [[(False, "")] * len(ps) for _, ps in items]
    batch_srcs, batch_meta = [], []
    for ii, (t, proofs) in enumerate(items):
        head = theory.header; line = head.count("\n") + 1; src = head; ranges = []
        for j, p in enumerate(proofs):
            why = banned(p)
            if why: results[ii][j] = (False, why); continue
            blk = theory.stmt(t, f"{t['name']}_c{j}") + " :=" + p.rstrip() + "\n\n"
            ranges.append((j, line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        if ranges:
            batch_srcs.append(src + theory.footer); batch_meta.append((ii, ranges))
    outs = remote_lean(batch_srcs, timeout)
    confirm = []   # (ii, j)
    for (ii, ranges), (rc, out) in zip(batch_meta, outs):
        if out.startswith("INFRA") or "error: timeout" in out[:40]:
            for j, a, b in ranges: results[ii][j] = (False, "INFRA/timeout")
            continue
        errs = [(int(m.group(1)), m.group(0)) for m in ERR.finditer(out)]
        sw = [int(m.group(1)) for m in SORRY.finditer(out)]
        for j, a, b in ranges:
            e = [x for l, x in errs if a <= l <= b]; w = [l for l in sw if a <= l <= b]
            if e: results[ii][j] = (False, "\n".join(x[:600] for x in e[:3]))
            elif w: results[ii][j] = (False, "uses sorry")
            else: results[ii][j] = (None, "")   # pending confirmation
        pend = sorted((j for j, _, _ in ranges if results[ii][j][0] is None), key=lambda j: len(items[ii][1][j]))
        for k, j in enumerate(pend):
            if k < max_confirm: confirm.append((ii, j))
            else: results[ii][j] = (False, "not confirmed (enough passes)")
        if not pend and len(ranges) == 1 and errs and not results[ii][ranges[0][0]][1]:
            results[ii][ranges[0][0]] = (False, "\n".join(x[:600] for _, x in errs[:3]))
    solo = []
    for ii, j in confirm:
        t = items[ii][0]
        solo.append(theory.header + theory.stmt(t) + " :=" + items[ii][1][j].rstrip() + f"\n\n#print axioms {t['name']}\n" + theory.footer)
    for (ii, j), (rc, out) in zip(confirm, remote_lean(solo, timeout)):
        errs = ERR.findall(out) if False else [m.group(0) for m in ERR.finditer(out)]
        ax = re.search(r"depends on axioms: \[([^\]]*)\]", out)
        axs = {a.strip() for a in ax.group(1).split(",")} if ax else set()
        if rc == 0 and not errs and not SORRY.search(out) and ("does not depend on any axioms" in out or (ax and axs <= OK_AXIOMS)):
            results[ii][j] = (True, "")
        else:
            results[ii][j] = (False, "failed alone: " + ("; ".join(e[:300] for e in errs[:2]) or f"axioms {sorted(axs)} rc {rc}"))
    return results


# ---------- extraction ----------
def extract(out, name):
    """The proof body of theorem `name` from the last ```lean block that states it (text after its top-level `:=`)."""
    if not out: return None
    cbs = re.findall(r"```(?:lean4?|Lean4?)?\s*\n(.*?)```", out, re.S)
    for cb in reversed(cbs):
        m = re.search(r"(?:theorem|lemma)\s+" + re.escape(name) + r"(?![\w'.])", cb)
        if not m: continue
        s = cb[m.end():]; depth = 0; i = 0
        while i < len(s):
            c = s[i]
            if c in "([{⟨": depth += 1
            elif c in ")]}⟩": depth -= 1
            elif depth == 0 and s.startswith(":=", i): break
            i += 1
        else: continue
        body = s[i + 2:]
        # cut at the next top-level command
        cut = re.search(r"\n(?=(theorem|lemma|end|example|def|#|namespace|section|/--)\b)", body)
        if cut: body = body[:cut.start()]
        return body.rstrip() + "\n"
    return None


# ---------- prompts ----------
# DeepSeek-Prover-V2's own non-CoT format (an instruction-heavy prompt made it switch to long CoT and get truncated)
PROVER = "Complete the following Lean 4 code:\n\n```lean4\n{code}```"


def prover_prompt(theory, t):
    return PROVER.format(code=theory.header + theory.stmt(t) + " := by\n")


AESOP = re.compile(r"\s*<;>\s*aesop\b[^\n]*|^\s*aesop\b[^\n]*$", re.M)
def clean(body):
    """Lenient variant: drop the module's habitual `<;> aesop` (Mathlib's Aesop is not available in Lean core)."""
    return None if body is None else AESOP.sub("", body)


def prover_response(theory, t, body):
    return f"```lean4\n{theory.stmt(t)} :={body.rstrip()}\n```"
