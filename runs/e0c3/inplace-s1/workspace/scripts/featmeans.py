from common import *
from stageB import build_stageB
sd, iA, iB = build_stageB()
m = model.GPT(); m.load_state_dict(sd); m.eval()
fd = iB['feat_dir']; names = list(fd); F = torch.stack([fd[n] for n in names], 1)
a, b, s = data(4000, seed=31, op=model.MINUS)
phi = (normed(pre_attn1(m, s[:, :11]).double()) @ F.double())
np.set_printoptions(linewidth=200)
print(names)
for p in range(3, 11):
    print(p, phi[:, p].mean(0).numpy().round(3))
# tok_t vs value linear check at workers
for p in (4, 5, 6):
    v = s[:, p].double()
    print('worker', p, 'tok_t/(v+1) mean,std', float((phi[:, p, 7] / (v + 1)).mean()), float((phi[:, p, 7] / (v + 1)).std()))
A = torch.tensor(np.stack(digits(a.numpy() if torch.is_tensor(a) else a), 1) if False else 0)
