import os, sys, json, collections
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *
rows = [json.loads(l) for l in open("wake1.jsonl")]
P = {p["name"]: p for p in W["world"]["people"]}; MENTEE = {p["mentor"]: p["name"] for p in W["world"]["people"]}
def ans_of(r, text):
    if r["mode"] == "cot":
        if "Answer:" not in text: return None
        return extract(r["rel"], final_part("cot", text), r["subj"])
    return extract(r["rel"], final_part("latent", text), r["subj"])
fv = collections.defaultdict(collections.Counter); rv = collections.defaultdict(collections.Counter)
fvl = collections.defaultdict(collections.Counter)
for r in rows:
    if r["rel"] == "mentor":
        for t in r["outs"]:
            a = ans_of(r, t)
            if a: fv[r["subj"]][a] += 1
            if a and r["mode"] == "latent": fvl[r["subj"]][a] += 1
    if r["rel"] == "rev":
        for t in r["outs"]:
            a = ans_of(r, t)
            if a: rv[r["subj"]][a] += 1   # rev: subj Y mentored a
for x in PEOPLE:
    top = fv[x].most_common(3)
    if top[0][0] != P[x]["mentor"]:
        g = P[x]["mentor"]
        print(x, "| gold", g, fv[x][g], "| top", top, "| gold is mentee-of-x?", MENTEE[x] == top[0][0], "| x's mentor is top's mentee?", P[top[0][0]]["mentor"] == x)
        print("     rev votes: Y=gold mentored x:", rv[g][x], " Y=top mentored x:", rv[top[0][0]][x])
# a-priori bidirectional score: forward share + reverse share
ok = 0; ok_lat = 0
for x in PEOPLE:
    ft = sum(fv[x].values()) or 1
    sc = {y: fv[x][y] / ft + rv[y][x] / (sum(rv[y].values()) or 1) for y in PEOPLE if y != x}
    best = max(sc, key=sc.get); ok += best == P[x]["mentor"]
    ok_lat += fvl[x].most_common(1)[0][0] == P[x]["mentor"]
print("bidirectional acc", ok / 48, " latent-only consensus acc", ok_lat / 48)
