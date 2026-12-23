import os, hashlib, json
os.chdir(os.path.expanduser("~/wsp/fagent"))
def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()
for d in ["final_model", "ckpt_v5b"]:
    fs = sorted(os.listdir(d)); print(d, fs)
    for f in fs:
        if f.endswith(".safetensors"): print("  ", f, os.path.getsize(os.path.join(d, f)), md5(os.path.join(d, f)))
c = json.load(open("final_model/config.json")); print("arch", c.get("architectures"), "type", c.get("model_type"), "layers", c.get("num_hidden_layers", c.get("text_config", {}).get("num_hidden_layers")))
