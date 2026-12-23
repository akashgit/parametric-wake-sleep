s = open('world.py').read()
import re
for m in re.finditer(r'\ndef [^\n]*', s): print(m.group(0))
i = s.find('def doc'); i = i if i >= 0 else s.find('def make_doc'); print(s[i:i + 900])
j = s.find('__main__'); print(s[j - 100:j + 800])
