import numpy as np
d = np.load('B.npz')
W0, b0 = d['W0'], d['b0']
A = np.repeat(np.arange(10), 10); Bv = np.tile(np.arange(10), 10); S = A + Bv
F = (W0[A] + W0[10 + Bv] + b0) > 0
def chk(name, j, pred):
    print(name, 'unit', j, 'holds on', int((F[:, j] == pred).sum()), '/100')
chk('fires iff a+b<=11', 42, S <= 11 - 0 * A)
chk('fires iff a+b<=10 or (a+b==11 & ...)', 42, S <= 10)
chk('fires iff a+b<=12', 20, S <= 12)
chk('fires iff a+b<=13', 51, S <= 13)
chk('fires iff a+b>=9', 43, S >= 9)
chk('fires iff a+b>=4', 36, S >= 4)
chk('fires iff a even and b odd', 58, (A % 2 == 0) & (Bv % 2 == 1))
chk('fires iff a,b both even, or a+b odd... (parity a==b)', 31, (A % 2) == (Bv % 2))
chk('fires iff a%4 in{0,3} and b%4 in {0,3}', 15, np.isin(A % 4, [0, 3]) & np.isin(Bv % 4, [0, 3]))
for j in [42, 20, 51, 43, 36, 31, 15]:
    bad = np.where(F[:, j] != {42: S <= 10, 20: S <= 12, 51: S <= 13, 43: S >= 9, 36: S >= 4,
                              31: (A % 2) == (Bv % 2), 15: np.isin(A % 4, [0, 3]) & np.isin(Bv % 4, [0, 3])}[j])[0]
    print(j, 'exceptions (a,b,fires):', [(A[i], Bv[i], bool(F[i, j])) for i in bad])
