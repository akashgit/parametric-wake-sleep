import glob, os
print(open("b8_v8.log").read())
print(sorted(glob.glob("scripts/*b8*")))
import json
m = json.load(open("r2_meta.json")); import collections
print(collections.Counter((x.get("k"), x.get("ph", x.get("phr", x.get("tmpl", "?")))) for x in m).most_common(30))
print(m[0])
