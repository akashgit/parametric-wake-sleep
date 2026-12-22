import os
for f in ['apply_edit.py','qtools.py']:
    print('=====',f); print(open(os.path.expanduser('~/wsp/'+f)).read())
