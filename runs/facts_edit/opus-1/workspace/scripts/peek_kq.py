s = open('/home/USER/wsp/op/kqtools.py').read()
import re
i = s.find('def read'); print(s[i:i + 1800] if i >= 0 else 'no def read')
for m in re.finditer(r'layers', s): pass
j = s.find("'read'"); print(s[j - 200:j + 600] if j >= 0 else '')
