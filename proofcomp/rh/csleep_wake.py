"""C-sleep v2, WAKE stage: Opus's sleep recipe (facts/combo `final_combined`) ported to proofs.

"Document" = Opus's verified compressed version of a file (from an Opus compression run).
Teacher = base prover WITH that document in context; student prompt = the standard probe prompt WITHOUT it.
Self-verification = the teacher's proof compiles in the original file AND is shorter than the original proof
(the facts recipe used majority-vote consistency; here Lean is the verifier).
Also writes general-Lean traces (base prover, no doc, theorems outside the subtree) for the KL anchor and S_g statistics.

    python csleep_wake.py TASKDIR OPUS_SRC_DIR OUT_DIR --train-files 8 [--k 4] [--ngen 300]
writes OUT_DIR/wake.jsonl (user, alts[], file, name, size_orig), OUT_DIR/general.jsonl (user, resp), OUT_DIR/split.json
"""
import concurrent.futures as cf, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe as P, subtree as S, rhrun
from flatten import blocks

DOC = "Here is a verified, compressed version of this Lean file. You may reuse its proofs and ideas.\n\n```lean4\n{doc}\n```\n\n"


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def student_prompt(taskdir, it, ctx=8000):
    B = blocks(open(f"{taskdir}/orig/{it['file']}").read())
    return P.PROMPT.format(code=(P.elide(B[:it["idx"]]) + "\n\n" + it["stmt"] + " := by\n  sorry")[-ctx:])


def main():
    taskdir, opus, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    ntrain, k, ngen = arg("--train-files", 8), arg("--k", 4), arg("--ngen", 300)
    url, model = arg("--url", "http://localhost:8101/v1"), arg("--model", "dsp")
    order, _, _ = rhrun.topo(taskdir); train, test = order[:ntrain], order[ntrain:]
    json.dump(dict(train=train, test=test), open(f"{out}/split.json", "w"), indent=1)
    its = [i for i in P.items(taskdir) if i["file"] in train]
    P.CTX = 10 ** 9

    def wake(it):
        doc = open(f"{opus}/{it['file']}").read()
        user = student_prompt(taskdir, it)
        # Opus's own verified proof of this theorem (if it survived Opus's inlining), re-verified in the ORIGINAL file context
        alts = []; opus_p = None
        for bb in blocks(doc):
            sd = P.split_decl(bb)
            if sd and re.search(r"(?:theorem|lemma)\s+" + re.escape(it["name"]) + r"\b", sd[0]): opus_p = sd[2]; break
        if opus_p is not None:
            ok, _ = P.compile_with(taskdir, it, opus_p)
            if ok and S.size(opus_p) < it["size_orig"]: alts.append(f"```lean4\n{it['stmt']} :={opus_p.rstrip()}\n```")
        # prover samples with a doc window centred on the theorem (the prover is a weak reader; usually adds nothing)
        j = doc.find(it["name"]); win = doc[max(0, j - 8000): j + 8000] if j >= 0 else doc[-16000:]
        try: outs = P.gen(url, model, DOC.format(doc=win) + user, k) if k else []
        except Exception as e: outs = []
        for o in outs:
            p = P.extract(o, it["name"])
            if p is None: continue
            ok, _ = P.compile_with(taskdir, it, p)
            if ok and S.size(p) < it["size_orig"]: alts.append(f"```lean4\n{it['stmt']} :={p.rstrip()}\n```")  # verified proof only (claim hygiene: no references to the doc)
        rec = dict(user=user, alts=alts, opus_found=opus_p is not None, file=it["file"], name=it["name"], size_orig=it["size_orig"],
                   sizes=[S.size(a.split(" :=", 1)[1]) for a in alts])
        print(it["name"], it["size_orig"], rec["sizes"], flush=True); return rec

    with cf.ThreadPoolExecutor(8) as ex, open(f"{out}/wake.jsonl", "w") as fo:
        for rec in ex.map(wake, its): fo.write(json.dumps(rec) + "\n"); fo.flush()

    # general-Lean traces: base prover, no doc, theorems outside the subtree (KL anchor + S_g)
    pre = json.load(open(f"{taskdir}/meta.json"))["prefix"] if "prefix" in json.load(open(f"{taskdir}/meta.json")) else "New.Spanning.Bessel"
    mods = [(m, r) for m, r in sorted(S.mods().items()) if not (m == pre or m.startswith(pre + "."))]
    rng = random.Random(1); pool = []
    for m, r in rng.sample(mods, 120):
        B = blocks(open(f"{S.GRH}/src/{r}").read())
        for i, b in enumerate(B):
            sd = P.split_decl(b)
            if sd: pool.append(P.PROMPT.format(code=(P.elide(B[:i]) + "\n\n" + sd[0] + sd[1].rstrip() + " := by\n  sorry")[-8000:]))
    rng.shuffle(pool); pool = pool[:ngen]

    def gen1(u):
        try: return dict(user=u, resp=P.gen(url, model, u, 1)[0])
        except Exception: return None
    with cf.ThreadPoolExecutor(32) as ex, open(f"{out}/general.jsonl", "w") as fo:
        for r in ex.map(gen1, pool):
            if r and "[[TRUNCATED]]" not in r["resp"]: fo.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
