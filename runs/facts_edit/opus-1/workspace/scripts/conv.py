# wrapper sets NAMES: convert read_<name>.npz into <name>/L*.npy (mmap-able)
import zipfile, os
for name in NAMES:
    os.makedirs(name, exist_ok=True)
    with zipfile.ZipFile(f'read_{name}.npz') as z:
        for n in z.namelist():
            with z.open(n) as f, open(f'{name}/' + n, 'wb') as g:
                while True:
                    b = f.read(1 << 26)
                    if not b: break
                    g.write(b)
    print('converted', name, sorted(os.listdir(name))[:3])
