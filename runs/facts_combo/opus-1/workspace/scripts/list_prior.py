import os, subprocess
for root, dirs, files in os.walk("prior"):
    for f in files:
        p = os.path.join(root, f)
        print(p, os.path.getsize(p))
print(os.listdir("scripts"))
print(open(".ledger").read())
print(subprocess.run("nvidia-smi; df -h ~; free -g", shell=True, capture_output=True, text=True).stdout)
