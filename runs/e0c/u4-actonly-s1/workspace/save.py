import sys
D = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c-u4-actonly-s1/'
data = sys.stdin.read()
open(D + 'out.json', 'w').write(data)
print(len(data), data[:200])
