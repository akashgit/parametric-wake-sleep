import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from design0 import *
# flag-only feasibility per head and per query-position set
def flag_rows(hF, plist):
    def Ak(h): sl = slice(h*DH, (h+1)*DH); return Wk[sl] * g0[None], Wk[sl] @ b0 + bk[sl]
    A, c = Ak(hF); rows = []
    for p in plist:
        for x in toks_at(p):
            q = hq(hF, L0[x, p])
            for j in range(p + 1):
                if j == 3: continue
                for t in toks_at(j):
                    rows.append((q @ A, q @ c - q @ hk(hF, L0[t, j])))
    return rows
for hF in range(4):
    out = []
    for plist in [[4], [5], [6], [7], [8], [9], [10], [4, 5, 6], [7, 8, 9, 10], list(range(4, 11))]:
        u, M = solve(flag_rows(hF, plist))
        out.append(round(M, 2))
    print('head', hF, out)
