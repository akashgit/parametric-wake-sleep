from common import *
import build0, build1, build2, copy, sys
def digerr(mm, op=10):
    s, a, b = data(6000, 777, op)
    R = run(mm, s); pred = R['logits'][:, 7:11].argmax(-1)
    bad = pred != s[:, 8:12]
    return bad.float().mean(0).numpy().round(4), round(bad.any(1).float().mean().item(), 4)
for skip in [{'g'}, {'g', 'u', 'U'}]:
    build2.SKIP = skip
    m = model.load('B.pt')
    info = build0.stage0(m, verbose=False)
    info1 = build1.stage1(m, info, verbose=False)
    build2.stage2(m, info, info1, verbose=False)
    print('skip', skip, 'add', digerr(m), 'sub', digerr(m, 11))
