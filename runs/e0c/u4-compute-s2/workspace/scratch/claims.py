import numpy as np
d = np.load('B.npz'); W0, b0, W1, b1 = [d[k] for k in ['W0', 'b0', 'W1', 'b1']]
P = W0[:10, None, :] + W0[None, 10:20, :] + b0
S = np.add.outer(np.arange(10), np.arange(10))
def fires_iff(k, cond):
    on = P[:, :, k] > 0
    return np.array_equal(on, cond(S)), int((on != cond(S)).sum())
print('58 fires iff a+b odd', fires_iff(58, lambda s: s % 2 == 1))
print('31 fires iff a+b even (s<=16)', fires_iff(31, lambda s: (s % 2 == 0) & (s <= 16)))
print('30 fires iff a+b%3!=0', fires_iff(30, lambda s: s % 3 != 0))
print('9 off iff a+b%3==2', fires_iff(9, lambda s: s % 3 != 2))
print('29 off iff a+b%3==1', fires_iff(29, lambda s: s % 3 != 1))
for k, th in [(43, 9), (36, 4), (46, 6)]:
    print(k, 'fires iff a+b>=%d' % th, fires_iff(k, lambda s: s >= th))
for k, th in [(19, 13), (51, 13), (42, 10), (26, 11), (0, 11), (20, 12)]:
    print(k, 'fires iff a+b<=%d' % th, fires_iff(k, lambda s: s <= th))
for k in [43, 36, 19, 51, 26, 42]:
    print(k, 'slope a', np.polyfit(range(10), W0[:10, k], 1)[0].round(3), 'slope b', np.polyfit(range(10), W0[10:20, k], 1)[0].round(3), 'argmax W1', W1[k].argmax(), 'W1 row', W1[k].round(2))
print('58 W1 odd-class mean %.2f even-class mean %.2f' % (W1[58, 1::2].mean(), W1[58, 0::2].mean()))
print('31 W1 odd-class mean %.2f even-class mean %.2f' % (W1[31, 1::2].mean(), W1[31, 0::2].mean()))
