BASE = dict(KAPPA=2.0, ALPHAG=1.0, SHRINK=1e-2, LAMG=4.0, SCALE=1.25, COMP=1e-3, NAME='tmp', SPELL=True, CLOZE=True, CE=True,
            STYLE_W=1.0, STYLE_TYPES=True, HOLD='A3', SAVE=False, DIAG=False, END=True, ZW=4.0, R3=True, W3=3.0, ANS=True,
            R5=True, W5=3.0, ANS5_HOLD=False, ZB=0.0, ZND=1.0, ZP=1.0, LAT5_KINDS=None, HOLD_REV=True, ORTHO=0.5,
            STYLE_FILE='lk_style', STYLE_KEY='tgt', STYLE_MIN=4, DIAG2=False, UNION=False,
            R6=True, W6=3.0, ANS6_HOLD=True, ZL=1.0, CATW=(), BT=0.0, BS=1.0, BCATS=())
CONFIGS = [dict(BT=0.3, BS=1.5, BCATS=('ans', 'cz')), dict(BT=0.5, BS=2.0, BCATS=('ans', 'cz')), dict(BT=0.3, BS=1.5), dict(BT=0.3, BS=1.5, BCATS=('ans', 'cz'), CATW=('ans',), ALPHAG=1.0)]
for cfg in CONFIGS:
    globals().update(BASE); globals().update(cfg)
    print('########', cfg, flush=True)
    exec(open('build_lk23b.py').read())
