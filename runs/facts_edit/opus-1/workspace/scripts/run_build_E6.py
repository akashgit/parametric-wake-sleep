KAPPA = 2.0; ALPHAG = 1.0; SHRINK = 1e-2; LAMG = 4.0; SCALE = 1.25; COMP = 1e-3; NAME = 'E6'
SPELL = True; CLOZE = True; CE = True; STYLE_W = 1.0; STYLE_TYPES = True; HOLD = None; SAVE = True; DIAG = False
END = True; ZW = 4.0; R3 = True; W3 = 3.0; ANS = True
R5 = True; W5 = 3.0; ANS5_HOLD = False; ZB = 0.0; ZND = 1.0; ZP = 1.0; LAT5_KINDS = None; HOLD_REV = False; ORTHO = 0.5
STYLE_FILE = 'lk_style'; STYLE_KEY = 'tgt'; STYLE_MIN = 4; DIAG2 = False; UNION = False
R6 = True; W6 = 3.0; ANS6_HOLD = False; ZL = 1.0; CATW = (); BT = 0.0; BS = 1.0; BCATS = ()
exec(open('build_lk23b.py').read())
