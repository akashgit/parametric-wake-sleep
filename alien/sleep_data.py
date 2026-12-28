"""Build sleep data for the module from a wake phase.

    python sleep_data.py THEORY_DIR OUT_DIR WAKE1.jsonl [WAKE2.jsonl ...] [--per-thm 2] [--textbook-extra N]
writes OUT_DIR/experience.jsonl  verified wake proofs (module and Opus), up to --per-thm distinct proofs per theorem;
       OUT_DIR/textbook.jsonl    the generator's reference proofs for the SAME theorems (one per theorem, rw form if any);
       OUT_DIR/textbook_big.jsonl (if --textbook-extra N) reference proofs for N theorems of the textbook split
       and a summary in OUT_DIR/sleep_data.json. Format: {"prompt", "response"} (train_bp.py).
"""
import collections, json, os, random, sys
from common import Theory, prover_prompt, prover_response


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def ref_body(t):
    p = t["proof_rw"] or t["proof_calc"]
    return " " + p


def main():
    tdir, out = sys.argv[1], sys.argv[2]
    wakes = [a for a in sys.argv[3:] if a.endswith(".jsonl")]
    per = arg("--per-thm", 2); extra = arg("--textbook-extra", 0)
    th = Theory(tdir); T = {t["name"]: t for t in th.theorems()}
    os.makedirs(out, exist_ok=True)
    proofs = collections.defaultdict(list); src = collections.Counter()
    for w in wakes:
        for l in open(w):
            r = json.loads(l)
            for p in r.get("proofs", []) + r.get("proofs_lenient", []):
                norm = " ".join(p.split())
                if (r["ok"] or r.get("ok_lenient")) and norm not in {" ".join(q.split()) for q in proofs[r["name"]]} and len(proofs[r["name"]]) < per:
                    proofs[r["name"]].append(p); src[os.path.basename(w)] += 1
    rng = random.Random(0)
    exp = [dict(prompt=prover_prompt(th, T[n]), response=prover_response(th, T[n], p)) for n, ps in proofs.items() for p in ps]
    book = [dict(prompt=prover_prompt(th, T[n]), response=prover_response(th, T[n], ref_body(T[n]))) for n in proofs]
    rng.shuffle(exp); rng.shuffle(book)
    with open(f"{out}/experience.jsonl", "w") as f:
        for d in exp: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    with open(f"{out}/textbook.jsonl", "w") as f:
        for d in book: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    summ = dict(theorems=len(proofs), experience=len(exp), textbook=len(book), by_source=dict(src),
                by_depth=dict(collections.Counter(T[n]["depth"] for n in proofs)))
    if extra:
        pool = th.theorems("textbook"); rng.shuffle(pool)
        big = [dict(prompt=prover_prompt(th, t), response=prover_response(th, t, ref_body(t))) for t in pool[:extra]]
        with open(f"{out}/textbook_big.jsonl", "w") as f:
            for d in big: f.write(json.dumps(d, ensure_ascii=False) + "\n")
        summ["textbook_big"] = len(big)
    json.dump(summ, open(f"{out}/sleep_data.json", "w"), indent=1)
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
