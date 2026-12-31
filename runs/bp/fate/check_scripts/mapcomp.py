import sys, re, json
out = open(sys.argv[1]).read(); idx = json.load(open(sys.argv[2]))
def prob(l):
    for t, a, b in idx:
        if a <= l <= b: return t
    return "?"
errs, warns, sorry = {}, {}, set()
for m in re.finditer(r":(\d+):(\d+): (error|warning):? ?(.*)", out):
    l, kind, msg = int(m.group(1)), m.group(3), m.group(4)
    p = prob(l)
    if kind == "warning" and "sorry" in msg: sorry.add(p); continue
    (errs if kind == "error" else warns).setdefault(p, []).append(f"L{l}: {msg[:160]}")
print("problems with sorry warning:", len(sorry), "  X:", sum(t.startswith('X') for t in sorry), " H:", sum(t.startswith('H') for t in sorry))
print("ERRORS by problem:"); [print(" ", p, v) for p, v in errs.items()]
print("NON-sorry WARNINGS by problem:"); [print(" ", p, v) for p, v in warns.items()]
missing = [t for t, _, _ in idx if t not in sorry]
print("no sorry warning (statement did not elaborate):", missing)
