import torch, re
C='/home/USER/wsp/compose/'
for f in ['edit_compose.py','queue.log','queue.sh','done']:
    print('==',f); print(open(C+f).read())
p=torch.load(C+'probe_v3.pt')
for k,v in p.items():
    print(k, type(v), getattr(v,'shape',v) if hasattr(v,'shape') else v)
d,v,th=p['d'].float(),p['v'].float(),float(p['theta'])
print('|d|',d.norm(),'|v|',v.norm(),'d.v',d@v, 'theta',th)
src=open('/home/USER/wsp/agent/edit_repD.py').read()
ns={}; exec(src,ns)
dirs={k:ns['_t'](ns[k]) for k in ['R1','R2','U13','U17']}
for k,x in dirs.items():
    print(k,'cos d',float(x@d),'cos v',float(x@v/v.norm()))
import itertools
for a,b in itertools.combinations(dirs,2): print(a,b,float(dirs[a]@dirs[b]))
