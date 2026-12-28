"""Cycle-2 data mixes on top of a textbook base (replay everything, train from the base prover).

    python mix_data.py OUT.jsonl --base TEXTBOOK.jsonl [--wake W.jsonl ...] [--book-for W.jsonl ...] [--per-thm 2] [--exclude-names SPLIT]
  --wake      add every verified proof in these wake files (module or Opus), up to --per-thm per theorem
  --book-for  instead add the generator's reference proof for every theorem solved in these files (quantity control)
Prints counts; theorems already in the base set are skipped.
"""
import json, random, re, sys
from common import Theory, prover_prompt, prover_response

R = "/Users/akasriva/frontier-math/wake-sleep/runs/alien/thA"


def args(k):
    out, on = [], False
    for a in sys.argv[2:]:
        if a.startswith("--"): on = (a == k); continue
        if on: out.append(a)
    return out


def main():
    out = sys.argv[1]; per = int(args("--per-thm")[0]) if args("--per-thm") else 2
    th = Theory(R); T = {t["name"]: t for t in th.theorems()}
    rows = [json.loads(l) for f in args("--base") for l in open(f)]
    base_names = {re.search(r"theorem (thm_\d+)", r["prompt"]).group(1) for r in rows}
    proofs = {}
    for f in args("--wake"):
        for l in open(f):
            r = json.loads(l)
            if r["name"] in base_names: continue
            for p in r.get("proofs", []) + r.get("proofs_lenient", []):
                L = proofs.setdefault(r["name"], [])
                if len(L) < per and " ".join(p.split()) not in {" ".join(q.split()) for q in L}: L.append(p)
    extra = [dict(prompt=prover_prompt(th, T[n]), response=prover_response(th, T[n], p)) for n, ps in proofs.items() for p in ps]
    book = set()
    for f in args("--book-for"):
        for l in open(f):
            r = json.loads(l)
            if r["name"] not in base_names and (r["ok"] or r.get("ok_lenient")): book.add(r["name"])
    extra += [dict(prompt=prover_prompt(th, T[n]), response=prover_response(th, T[n], " " + (T[n]["proof_rw"] or T[n]["proof_calc"]))) for n in sorted(book)]
    rows += extra; random.Random(0).shuffle(rows)
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps(dict(out=out, base=len(rows) - len(extra), extra=len(extra), wake_theorems=len(proofs), book_theorems=len(book))))


if __name__ == "__main__":
    main()
