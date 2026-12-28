import os, re, sys, collections
D = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*(theorem|lemma|def|abbrev|structure)\s+(\S+)", re.M)
def names(root):
    c = collections.Counter()
    for d,_,fs in os.walk(root):
        for f in fs:
            if f.endswith(".lean"):
                for k,n in D.findall(open(os.path.join(d,f),errors="replace").read()): c[(k in ("def","abbrev","structure"), n.split(".")[-1])] += 1
    return c
o = names("rh_orig/lean/src"); r = names("lean/grh/src")
for isdef in (False, True):
    R = {n for (d,n) in r if d==isdef}; O = {n for (d,n) in o if d==isdef}
    print("defs" if isdef else "theorems", "readable", len(R), "also in original", len(R & O), f"{len(R&O)/len(R):.1%}", "| original distinct", len(O))
