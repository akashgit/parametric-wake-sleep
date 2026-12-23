# Final evaluation summary: edited model on g9 vs base on g9b (same retention prompts + awake references).
import json, collections, re, math, os, glob
TAG = os.environ.get("T", "")
if not TAG:
    TAG = sorted(glob.glob("gen_g9v*.json"), key=os.path.getmtime)[-1][len("gen_"):-len(".json")]
it = json.load(open("g9.json")); r = json.load(open(f"gen_{TAG}.json"))
itb = json.load(open("g9b.json")); rb = json.load(open("gen_g9base.json")) if os.path.exists("gen_g9base.json") else None
def wilson(c, n, z=1.96):
    if n == 0: return (0, 0)
    p = c / n; d = 1 + z * z / n; m = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (m - h, m + h)
def acc(items, res, keys):
    c = n = 0
    for i, x in zip(items, res):
        if i["k"] in keys: n += 1; c += bool(x.get("correct"))
    return c, n
print(f"== {TAG} ==")
ks = list(dict.fromkeys(i["k"] for i in it))
for k in ks:
    c, n = acc(it, r, {k}); lo, hi = wilson(c, n)
    line = f"{k:10s} n={n:3d}  edit {c/n:.2f} [{lo:.2f},{hi:.2f}]"
    if rb is not None and k in {i['k'] for i in itb}:
        cb, nb = acc(itb, rb, {k}); line += f"   base {cb/nb:.2f}"
    print(line)
G = {"all no-def ◇ (8 phrasings)": {"nd_p0", "nd_p1", "nd_u_int", "nd_u_tell", "nd_u_work", "nd_u_res", "nd_u_num", "nd_u_det"},
     "given phrasings p0+p1": {"nd_p0", "nd_p1"},
     "held-out int template": {"nd_u_int"},
     "unseen 5": {"nd_u_tell", "nd_u_work", "nd_u_res", "nd_u_num", "nd_u_det"},
     "never-evaluated-before 2 (num, det)": {"nd_u_num", "nd_u_det"},
     "level-3 (no ◇ def)": {"l3_tri", "l3_tri1", "l3_circ", "l3_heart"},
     "⊛ retention": {"s_p0", "s_p1", "s_int"}}
for g, keys in G.items():
    c, n = acc(it, r, keys); lo, hi = wilson(c, n); print(f"{g:38s} {c}/{n} = {c/n:.3f} [{lo:.2f},{hi:.2f}]")
nd = ["nd_p0", "nd_p1", "nd_u_int", "nd_u_tell", "nd_u_work", "nd_u_res", "nd_u_num", "nd_u_det"]
pm = [acc(it, r, {k})[0] / acc(it, r, {k})[1] for k in nd]; print(f"equal-weight mean over the 8 phrasings: {sum(pm)/len(pm):.3f}")
if rb is not None:
    print("-- base (cons_v6) on the same retention prompts, and awake references (◇ definition in the prompt) --")
    for k in list(dict.fromkeys(i["k"] for i in itb)):
        cb, nb = acc(itb, rb, {k}); print(f"  base {k:12s} n={nb:3d} {cb/nb:.2f}")
    for g, keys in [("⊛", {"s_p0", "s_p1", "s_int"}), ("plus", {"plus"}), ("gsm", {"gsm"}), ("l3 no ◇ def", {"l3_tri", "l3_tri1", "l3_circ", "l3_heart"}),
                    ("awake l3 (◇ def present)", {"aw_l3_tri", "aw_l3_tri1", "aw_l3_circ", "aw_l3_heart"}), ("awake core", {"aw_p0", "aw_p1", "aw_u_int"})]:
        cb, nb = acc(itb, rb, keys); ce, ne = acc(it, r, keys) if not g.startswith("awake") else (0, 0)
        print(f"  {g:26s} base {cb}/{nb} = {cb/max(nb,1):.3f}" + (f" | edit {ce}/{ne} = {ce/max(ne,1):.3f}" if ne else ""))
    # paired GSM comparison on identical items
    gi = [(i["prompt"], bool(x.get("correct"))) for i, x in zip(it, r) if i["k"] == "gsm"]
    gb = {i["prompt"]: bool(x.get("correct")) for i, x in zip(itb, rb) if i["k"] == "gsm"}
    both = collections.Counter((gb[p], e) for p, e in gi); print("  gsm paired (base, edit):", dict(both))
# answer-type analysis for no-def ◇
cat = collections.Counter()
for i, x in zip(it, r):
    if not i["k"].startswith("nd_"): continue
    a, b = map(int, re.findall(r"(\d+) ◇ (\d+)", i["prompt"])[0]); p = x.get("pred")
    cat[{2*a+b+10: "2a+b+10", 2*a+b: "2a+b", a*b+10: "ab+10", a*b: "ab", a+b+10: "a+b+10", a+b: "a+b", a: "a", b: "b"}.get(p, "other")] += 1
print("no-def ◇ answer types:", cat.most_common())
print("restates (a ⊛ b) + 10-style RHS:", sum(bool(re.search(r"\(\s*a\s*(\\oplus|\\otimes|⊛|\\circledast)\s*b\s*\)\s*\+\s*10|\(\d+ ⊛ \d+\) \+ 10", x.get("text", ""))) for i, x in zip(it, r) if i["k"].startswith("nd_")), "of", sum(i["k"].startswith("nd_") for i in it))
