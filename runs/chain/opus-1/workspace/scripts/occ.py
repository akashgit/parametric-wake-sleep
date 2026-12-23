import os, torch, json
from transformers import AutoModelForCausalLM
from safetensors.torch import load_file
B = os.path.expanduser('~/wsp/edits/cons_v6')
V = torch.load(os.path.expanduser('~/wsp/opagent/lr_all3.pt'))
M0 = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.bfloat16)
M6 = AutoModelForCausalLM.from_pretrained(B, dtype=torch.bfloat16)
s0 = M0.state_dict(); s6 = M6.state_dict()
occ = {}
for k in s6:
    if not torch.equal(s0[k], s6[k]):
        if 'mlp' not in k: print('changed non-mlp', k)
for l in range(24):
    g6 = M6.model.layers[l].mlp.gate_proj.weight.float(); g0 = M0.model.layers[l].mlp.gate_proj.weight.float()
    d6 = M6.model.layers[l].mlp.down_proj.weight.float(); d0 = M0.model.layers[l].mlp.down_proj.weight.float()
    rows = ((g6 - g0).abs().sum(1) > 0).nonzero().flatten().tolist()
    cols = ((d6 - d0).abs().sum(0) > 0).nonzero().flatten().tolist()
    occ[l] = sorted(set(rows) | set(cols))
    print(l, len(rows), len(cols), sorted(rows) == sorted(V[l]['js']), 'gain', V[l].get('gain'))
json.dump(occ, open('occupied.json', 'w'))
print(type(M6.model), M6.model.layers[0])
print(M6.model.layers[3])
