s = open('build_S0.py').read()
old = "use = ~DEF\n"
new = """use = ~DEF
if cfg.get("def_neg"):
    # with-definition prompts are NEGATIVES for S0: fire only when ⊛ appears without its definition
    use = np.ones(N, bool); HAS = HAS & ~DEF
"""
assert old in s; s = s.replace(old, new); open('build_S0.py', 'w').write(s)
e = open('build_E.py').read()
old = "        Om = ~T & ~(Sm & dp)\n"
new = "        Om = ~T if cfg.get('s0_def_neg') else (~T & ~(Sm & dp))\n"
assert old in e; e = e.replace(old, new); open('build_E.py', 'w').write(e)
print("ok")
