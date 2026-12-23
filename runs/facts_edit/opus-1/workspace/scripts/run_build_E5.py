# Final edit E5 (options not listed in the original E5 run are set to their "off" values = builder state at E5 build time)
KAPPA = 2.0; ALPHAG = 1.0; SHRINK = 1e-2; LAMG = 4.0; SCALE = 1.25; COMP = 1e-3; NAME = globals().get('NAME', 'E5')
SPELL = True; CLOZE = True; CE = True; STYLE_W = 1.0; STYLE_TYPES = True; HOLD = None; SAVE = True; DIAG = False
END = True; ZW = 4.0; R3 = True; W3 = 3.0; ANS = True
R5 = True; W5 = 3.0; ANS5_HOLD = False; ZB = 0.0; ZND = 1.0; ZP = 1.0; LAT5_KINDS = None
HOLD_REV = False; ORTHO = 0.0; STYLE_FILE = 'lk_style'; STYLE_KEY = 'tgt'; STYLE_MIN = 4; STYLE_KEEPCRIT = True
DIAG2 = False; UNION = False; R6 = False; W6 = 0.0; ANS6_HOLD = False; ZL = 0.0; CATW = (); BT = 0.0; BS = 1.0; BCATS = ()
exec(open('build_lk23b.py').read())
