import json, glob, os, sys
keys = ["latent/direct/train", "latent/direct/heldout", "latent/reversal/heldout", "latent/twohop/heldout",
        "cot/direct/heldout", "cot/reversal/heldout", "cot/twohop/heldout"]
print("model".ljust(22), *[k.replace("/heldout", "").replace("latent", "L").replace("cot", "C").replace("/direct", "/dir").replace("/twohop", "/2hop").replace("/reversal", "/rev") for k in keys], "gsm", sep="\t")
for f in sorted(glob.glob(sys.argv[1] + "/*.json")):
    if f.endswith("_gsm.json") or "op" in os.path.basename(f)[:2]: continue
    try: s = json.load(open(f))["summary"]
    except Exception: continue
    if "latent/direct/train" not in s: continue
    g = f[:-5] + "_gsm.json"; ga = json.load(open(g))["summary"]["accuracy"] if os.path.exists(g) else ""
    print(os.path.basename(f)[:-5].ljust(22), *[f"{100*s.get(k,0):.1f}" for k in keys], ga, sep="\t")
