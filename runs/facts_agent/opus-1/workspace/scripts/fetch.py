"""Fetch remote files into ./remote/ (local cache). usage: python3 scripts/fetch.py NAME [NAME...]"""
import subprocess, sys, os
os.makedirs("remote", exist_ok=True)
for n in sys.argv[1:]:
    out = subprocess.run(["ssh", "gpu-host", "fq", "get", n], capture_output=True).stdout
    open(os.path.join("remote", os.path.basename(n)), "wb").write(out)
    print(n, len(out))
