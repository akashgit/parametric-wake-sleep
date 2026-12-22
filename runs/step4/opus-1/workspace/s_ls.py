import os, subprocess, time
for f in sorted(os.listdir('.')): print(f, os.path.getsize(f), time.ctime(os.path.getmtime(f)))
print(subprocess.run("ps aux | grep -E 'qtools|vllm' | grep -v grep | head", shell=True, capture_output=True, text=True).stdout)
print(open('ledger.json').read())
