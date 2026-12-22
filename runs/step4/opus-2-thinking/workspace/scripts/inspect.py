import os, re
src = open(os.path.expanduser('~/wsp/qtools.py')).read()
i = src.find('def gen'); print(src[i:i+3000] if i>=0 else src[:4000])
