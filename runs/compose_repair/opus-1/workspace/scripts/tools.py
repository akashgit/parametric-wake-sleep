import os
W='/home/USER/wsp/'
for f in ['qwen','qtools.py','apply_edit.py','eval_math.py']:
    print('=====',f); print(open(W+f).read())
for d in ['edits','final','agent/scripts']:
    print('=====',d)
    for f in sorted(os.listdir(W+d)):
        p=W+d+'/'+f
        print(f, os.listdir(p)[:8] if os.path.isdir(p) else os.path.getsize(p))
