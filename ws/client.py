import json
import os
import urllib.request
import urllib.error


class Client:
    def __init__(self, port=None):
        self.url = f"http://127.0.0.1:{port or int(os.environ.get('WS_PORT', 8765))}"

    def call(self, endpoint, payload=None):
        data = json.dumps(payload or {}).encode()
        req = urllib.request.Request(self.url + endpoint, data=data, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(json.loads(e.read()).get("error", str(e))) from None

    def info(self):
        return self.call("/info")

    def probe(self, vecs):
        return self.call("/probe", {"vecs": [list(map(float, v)) for v in vecs]})

    def pairs(self):
        return self.call("/pairs")["pairs"]

    def submit_vecs(self, vecs):
        return self.call("/submit", {"vecs": [list(map(float, v)) for v in vecs]})

    def submit_embed(self, embed):
        return self.call("/submit", {"embed": [list(map(float, v)) for v in embed]})

    def shutdown(self):
        return self.call("/shutdown")
