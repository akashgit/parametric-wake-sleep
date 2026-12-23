KAPPA = 2.0; ALPHAG = 1.0; SHRINK = 1e-2; LAMG = 1.0; SCALES = [1.25]; NREP = 5000; TRAIN_ALL = False; DROP_EOS = True
for COMP in [None, 1e-3, 1e-2]:
    print('==== COMP', COMP)
    exec(open('lookup_sim2.py').read())
