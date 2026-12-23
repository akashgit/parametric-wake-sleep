import subprocess, os, time
print(subprocess.run("ps -eo pid,etimes,pcpu,rss,args | grep -E 'opagent2/scripts' | grep -v grep", shell=True, capture_output=True, text=True).stdout)
for f in ["blk_v7.pt", "blk_v6.pt"]:
    print(f, os.path.exists(f), time.ctime(os.path.getmtime(f)) if os.path.exists(f) else "")
print(time.ctime())
