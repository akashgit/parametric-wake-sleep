import os, sys, json
sys.path.insert(0, os.getcwd())
exec(open("construct.py").read())
C = dict(CBASE); C.update(out="ckpt_smoke", mode="full", limit=300, n_proto_conv=4, proto_cache=None, save=False)
build(C)
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(M)
items, BX = make_items(dict(CBASE, limit=3), random.Random(0))
st = random.Random(1)
for it in items[:12]:
    ids, rs = row_specs(it, tok, st)
    print("==", it["kind"], it["mode"], it.get("rel"), "|", it["resp"][:160].replace("\n", " / "))
    print("   ", [(tok.decode([t]), l if l[0] != "type" else l[1][:3]) for p, t, l in rs if l and l[0] in ("type", "ce_if_wrong")][:12])
