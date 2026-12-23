import numpy as np, os, json, sys, zipfile, time
sys.path.insert(0, '.')
t0 = time.time()
os.makedirs('r1', exist_ok=True)
if not os.path.exists('r1/L23.npy'):
    with zipfile.ZipFile('read_r1.npz') as z:
        for n in z.namelist():
            with z.open(n) as f, open('r1/' + n, 'wb') as g:
                while True:
                    b = f.read(1 << 26)
                    if not b: break
                    g.write(b)
print('converted', time.time() - t0)
from lib import *
off, lens = offsets()
texts = json.load(open('r1.json')); meta = json.load(open('r1_meta.json'))
T = tok(); m = model()
print('n texts', len(lens), 'total', off[-1])
# verify layer recomputation on student (no-doc) texts and one gsm text
idx = [i for i, mm in enumerate(meta) if mm['kind'] == 'S'][:3] + [i for i, mm in enumerate(meta) if mm['kind'] == 'G_gsm'][:1]
for i in idx:
    ids = T(texts[i]).input_ids; assert len(ids) == lens[i]
    a, b = off[i], off[i + 1]
    prev = embed(ids).numpy()
    errs = []
    for l in range(24):
        h = np.asarray(H(l)[a:b], dtype=np.float32)
        mix = mixer(l, prev).numpy(); hmid = prev + mix
        phi, mo = mlp_parts(l, hmid); pred = hmid + mo.numpy()
        errs.append((l, float(np.linalg.norm(pred - h) / np.linalg.norm(h - prev)), float(np.linalg.norm(h, axis=1).mean())))
        prev = h
    print(meta[i]['kind'], [(l, round(e, 3), round(n, 1)) for l, e, n in errs])
# is L23 post-norm? compare rms
h23 = np.asarray(H(23)[off[idx[0]]:off[idx[0] + 1]], dtype=np.float32); print('L23 rms per pos', np.sqrt((h23 ** 2).mean(1))[:8])
h22 = np.asarray(H(22)[off[idx[0]]:off[idx[0] + 1]], dtype=np.float32); print('L22 rms per pos', np.sqrt((h22 ** 2).mean(1))[:8])
print('time', time.time() - t0)
