"""Track B: criteria checks for pieces of a practice tree (step-level X) and for whole problems.

    python3 hunt_B_eval.py barb KEY PIECE [--rounds 8]          Opus with the plan: 8 attempts on PIECE, context = the problem prefix +
                                                                every earlier piece (sorry facts) + the plan as a comment
    python3 hunt_B_eval.py fresh KEY PIECE ARM N --servers m@port,...   fresh samples, every pass confirmed alone (exact k/N)
           ARM = base or an adapter name on the LoRA server (e.g. <safe>_r2)
    python3 hunt_B_eval.py assemble KEY                          strict audit of the whole tree if the root is proved
Results appended to runs/bp/hunt/B/eval.jsonl.
"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
import hunt_B_practice as H
B = HC.B
EV = os.path.join(HC.OUT, "eval.jsonl")


def arg(k, d): return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
def write(rec):
    rec["t"] = time.strftime("%H:%M:%S")
    with open(EV, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k not in ("att", "proofs")})[:600], flush=True)


def barb(k, n, rounds):
    st = H.ingest(k)
    plan = H.plan_code(st)[len(st["prefix"]):]
    lib = "/- The plan for the main theorem (lemmas, their status, and how they combine); the target below is one of its pieces:\n" + plan.replace("/-", "/ -").replace("-/", "- /") + "\n-/\n\n"
    prefix = H.ctx(st, n)
    # opus_task builds code = lib + prefix + target: put the plan comment after the header (imports must come first)
    hdr_end = 0
    for m in re.finditer(r"^(?:import|open|set_option)\b.*$", prefix, re.M): hdr_end = m.end()
    full = prefix[:hdr_end] + "\n\n" + lib + prefix[hdr_end:]
    r = B.opus_task(dict(name=n, stmt=st["nodes"][n]["stmt"]), full, "", rounds)
    use = [u for u in r.get("use", []) if u]
    write(dict(kind="barb", key=k, piece=n, ok=r["ok"], rounds=r["rounds"], tokens=sum(u["ctx"] + u["out"] for u in use),
               out_tokens=sum(u["out"] for u in use), cost=round(sum(u["cost"] for u in use), 4), proof=r.get("proof"), why=r.get("why", ""),
               att=r.get("att", [])))


def fresh(k, n, arm, N, servers):
    st = H.load(k)
    stmt = st["nodes"][n]["stmt"] if n in st["nodes"] else st["practice"][n]["stmt"]
    c = H.ctx(st, n); t = dict(name=n, stmt=stmt)
    for m, port in servers: B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=m)
    model = servers[0][0] if arm == "base" else arm
    if arm != "base": B.ARMS[arm] = dict(url=f"http://localhost:{servers[0][1]}/v1", model=arm)
    prompt = B.NOCOT.format(name=n, code=(c + "\n\n" + stmt + " := by\n  sorry")[-8000:])
    k_ok = 0; tot = 0; proofs = []
    for i in range(0, N, 32):
        m = servers[(i // 32) % len(servers)][0] if arm == "base" else arm
        outs = B.prover(m, prompt, min(32, N - i))
        pr = [B.extract(o, n) for o in outs]
        u, idx = HC.dedup_proofs(pr)
        ru = HC.check_all(t, c, u)
        if any(e.startswith("INFRA") for _, e in ru): continue
        res = [ru[j] for j in idx]; tot += len(outs); k_ok += sum(1 for ok, _ in res if ok)
        proofs += [u[j] for j, (ok, _) in enumerate(ru) if ok]
    write(dict(kind="fresh", key=k, piece=n, arm=arm, n=tot, k=k_ok, proofs=sorted(set(proofs), key=len)[:5]))


def assemble(k):
    st = H.ingest(k); S = H.proved_set(st)
    if st["root"] not in S: write(dict(kind="assemble", key=k, ok=False, why="root not proved")); return
    need, chosen = set(), {}
    def go(n):
        if n in need: return
        need.add(n)
        pr = next(p for p in st["nodes"][n]["proofs"] if all(d in S for d in p["deps"]))
        chosen[n] = pr
        for d in pr["deps"]: go(d)
    go(st["root"])
    src = st["prefix"] + "".join(f"\n\n{st['nodes'][n]['stmt']} :={chosen[n]['proof'].rstrip()}" for n in st["order"] if n in need)
    root = st["root"]; P = {p["key"]: p for p in HC.load_problems()}
    same = P[k]["stmt"].strip() == st["nodes"][root]["stmt"].strip()
    banned = bool(B.S.BANNED.search(B.S.strip_comments(src[len(st["prefix"]):])))
    rc, out = B.lean(src + f"\n\n#print axioms {root.rstrip('.')}\n")
    errs = re.findall(r":\d+:\d+: error[^\n]*", out); sw = re.findall(r"declaration uses [`']sorry[`']", out)
    ax = re.search(r"depends on axioms: \[([^\]]*)\]", out)
    axs = [a.strip() for a in ax.group(1).split(",")] if ax else []
    ok = rc == 0 and not errs and not sw and same and not banned and set(axs) <= {"propext", "Classical.choice", "Quot.sound"}
    write(dict(kind="assemble", key=k, ok=ok, same_stmt=same, banned=banned, errors=errs[:3], sorry=len(sw), axioms=axs,
               pieces={n: chosen[n]["by"] for n in chosen}, src=src))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "barb": barb(sys.argv[2], sys.argv[3], arg("--rounds", 8))
    elif mode == "fresh": fresh(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), [s.split("@") for s in arg("--servers", "").split(",")])
    elif mode == "assemble": assemble(sys.argv[2])
