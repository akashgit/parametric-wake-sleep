LAMS = [1.0, 10.0]; MU = 1e-3; LAYERS = [3, 7, 11, 15, 19, 21, 23]; SAVE = None; LAM_SAVE = None; ACC = 'acc2'
exec(open('solve.py').read())
for lam in (1.0, 10.0):
    print('==== direct-effect, lam', lam)
    ACC = 'acc2'; LAM = lam; LAYERS_USE = list(range(24))
    exec(open('analyze2.py').read())
print('==== direct-effect, only layers 19-23, lam 1')
LAM = 1.0; LAYERS_USE = [19, 20, 21, 22, 23]
exec(open('analyze2.py').read())
