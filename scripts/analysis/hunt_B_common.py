"""Shared helpers for Track B (outside problems). Import this instead of bpwake directly.

* Lean slots: Track B owns slots 40..79 of the global per-host lock pool on rhbuild (Track A uses 0..39). `slot()` is patched to
  take only B_SLOT_LO..B_SLOT_HI-1 so that Track B never starves Track A. Other hosts (after v3 is done) use their own range.
* check_all: like bpwake.check, but confirms EVERY batch pass alone (bpwake.check confirms at most 2), so k/N counts are exact.
* Opus brief adapted to a stand-alone competition problem (bpwake's brief describes a large development, which would mislead).
"""
import concurrent.futures as cf, contextlib, fcntl, json, os, re, sys, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
import subtree as S

ROOT = os.path.expanduser("~/frontier-math/wake-sleep")
OUT = os.path.join(ROOT, "runs/bp/hunt/B")
LO = int(os.environ.get("B_SLOT_LO", 40)); HI = int(os.environ.get("B_SLOT_HI", 80))


@contextlib.contextmanager
def _slot(n=None):
    os.makedirs("/tmp/pc/locks", exist_ok=True)
    while True:
        for i in range(LO, HI):
            f = open(f"/tmp/pc/locks/bplean_{S.REMOTE.split('.')[0]}_{i}", "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: f.close(); continue
            try: yield i
            finally: fcntl.flock(f, fcntl.LOCK_UN); f.close()
            return
        time.sleep(2)


B.slot = _slot

# bpwake.extract has two bugs that hit outside benchmarks (found 31 Dec 00:55): (1) it splits code into blocks at every column-0
# line, so a statement whose continuation lines start at column 0 (PutnamBench, many ProverBench statements: `(x : ℝ)` / `: goal`
# on their own lines) is cut in two and NO proof is ever extracted; (2) it matches the name with `\b`, which fails for names ending
# in `'`. Both make every attempt fail as "banned/none". Replacement: locate `theorem NAME` (name not followed by a name character)
# in the last code block and cut at the next column-0 declaration keyword.
DECL = re.compile(r"^(?:theorem|lemma|def|example|instance|end|namespace|section|open|noncomputable|abbrev|structure|inductive|variable|"
                  r"set_option|private|protected|universe|import|class|macro|syntax|attribute)\b|^(?:#|@\[|/--)", re.M)


def find_decl(code, name):
    ms = list(re.finditer(r"^[ \t]*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|nonrec|noncomputable)\s+)*(?:theorem|lemma)\s+" + re.escape(name)
                          + r"(?![\w'.])", code, re.M))
    if not ms: return None
    rest = code[ms[-1].start():].lstrip()
    nxt = DECL.search(rest, 1)
    while nxt and nxt.start() == 0: nxt = DECL.search(rest, nxt.end())
    return B.split_decl((rest[:nxt.start()] if nxt else rest).rstrip() + "\n")


def extract(out, name):
    cbs = re.findall(r"```lean4?\n(.*?)```", out or "", re.S)
    if not cbs: return None
    sd = find_decl(cbs[-1], name)
    return sd[2] if sd else None


B.extract = extract

B.OPUS_BRIEF = """You are proving one competition-style mathematics problem formalized in Lean 4 + Mathlib (Lean v4.35.0, a recent Mathlib). Below: the file header and the theorem statement (any earlier declarations are given; you may use them and anything in Mathlib).

Write a complete proof. Rules: no `sorry`, `admit`, `native_decide` or new axioms; do not change the statement. Output exactly one ```lean4 code block containing the theorem with its proof (the statement line(s) followed by `:= by ...` or a term)."""


# 31 Dec 04:30: bpwake.opus calls `claude -p --tools ""`, which still exposes the user's MCP servers (playwright, vocci, world-model).
# On hard problems Opus sometimes calls `mcp__playwright__browser_navigate` (to live.lean-lang.org); the call is denied, the CLI sends a
# second request, and the process is killed at the 900 s timeout: no answer, no ledger entry, tokens still billed. Track B's Opus calls
# from now on add `--strict-mcp-config` (no MCP servers; tested: the model then reports no tools). Same function otherwise.
import subprocess as _sp
_orig_run = B.subprocess.run
class _SubprocessShim:
    def __getattr__(self, k): return getattr(_sp, k)
    @staticmethod
    def run(cmd, *a, **kw):
        if isinstance(cmd, list) and cmd[:2] == ["claude", "-p"] and "--strict-mcp-config" not in cmd: cmd = cmd + ["--strict-mcp-config"]
        return _orig_run(cmd, *a, **kw)
B.subprocess = _SubprocessShim()


def load_problems(ok_only=True):
    P = [json.loads(l) for l in open(os.path.join(OUT, "problems.jsonl"))]
    return [p for p in P if p["ok"]] if ok_only else P


def check_all(t, prefix, proofs, par=8):
    """Batch check (bpwake.check), then confirm every batch pass ALONE in parallel. -> list of (ok, err)."""
    res = B.check(t, prefix, proofs)
    if any(e.startswith("INFRA") for _, e in res): return res
    todo = [i for i, (ok, e) in enumerate(res) if e == "not confirmed (enough passes)"]
    if not todo: return res
    def solo(i):
        r = B.check(t, prefix, [proofs[i]])[0]
        return i, r
    with cf.ThreadPoolExecutor(min(par, len(todo))) as ex:
        for i, r in ex.map(solo, todo): res[i] = r
    return res


def dedup_proofs(proofs):
    """Map identical (whitespace-normalized) proofs to one check; returns (unique list, index map)."""
    uniq, idx, seen = [], [], {}
    for p in proofs:
        k = None if p is None else re.sub(r"\s+", " ", p).strip()
        if k not in seen: seen[k] = len(uniq); uniq.append(p)
        idx.append(seen[k])
    return uniq, idx
