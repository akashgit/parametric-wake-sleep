import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from design0 import *
def g_rows(h, i):
    sl = slice(h*DH, (h+1)*DH)
    A = Wq[sl] * g0[None]; c = Wq[sl] @ b0 + bq[sl]
    rows = []
    for d in DIG:
        ki = hk(h, L0[d, i])
        for j in range(3):
            if j == i: continue
            for d2 in DIG:
                kd = ki - hk(h, L0[d2, j]); rows.append((kd @ A, kd @ c))
    return rows
for h in range(4):
    print('head', h, [round(solve(g_rows(h, i))[1], 2) for i in range(3)])
