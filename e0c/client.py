"""Agent-side CLI for the activation-only arm:  e0c info | probe --file F | probe --vec '[...]' | submit --file F"""
import json, os, sys, urllib.request, urllib.error
from pathlib import Path

url = f"http://127.0.0.1:{os.environ['E0C_PORT']}"


def call(ep, payload=None):
    req = urllib.request.Request(url + ep, data=json.dumps(payload or {}).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: return json.loads(e.read())


a = sys.argv[1:]
if not a or a[0] not in ("info", "probe", "submit"):
    print(json.dumps({"error": "usage: e0c info | probe --file F | probe --vec JSON | submit --file F"})); sys.exit(1)
if a[0] == "info":
    print(json.dumps(call("/info")))
elif a[0] == "probe":
    vecs = json.loads(a[2]) if a[1] == "--vec" else json.loads(Path(a[2]).read_text())
    if vecs and not isinstance(vecs[0], list): vecs = [vecs]
    print(json.dumps(call("/probe", {"vecs": vecs})))
else:
    print(json.dumps(call("/submit", {"patch": json.loads(Path(a[2]).read_text())})))
