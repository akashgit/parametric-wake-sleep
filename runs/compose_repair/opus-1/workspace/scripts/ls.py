import os
for d in ['/home/USER/wsp/agent','/home/USER/wsp/compose','/home/USER/wsp/practice','/home/USER/wsp']:
    try:
        for f in sorted(os.listdir(d)):
            p=os.path.join(d,f); print(d, f, os.path.getsize(p) if os.path.isfile(p) else 'DIR')
    except Exception as e: print(d,e)
