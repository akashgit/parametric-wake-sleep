import os, torch
print(open('/proc/meminfo').read()[:300])
print('cpus', os.cpu_count(), 'torch threads', torch.get_num_threads())
