import torch
p = torch.load('probe_v4.pt'); d, th = p['configs']['d4 q0.9995']
torch.save({'d': d.float(), 'v': p['v'].float(), 'theta': float(th)}, 'probe_final.pt')
print('theta', th, 'dnorm', float(d.norm()), 'vnorm', float(p['v'].norm()))
import numpy as np
np.savetxt('probe_final_d.txt', d.numpy()); np.savetxt('probe_final_v.txt', p['v'].numpy())
