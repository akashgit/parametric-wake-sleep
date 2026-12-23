import os, torch
from transformers import AutoTokenizer
from safetensors.torch import load_file
B = os.path.expanduser('~/wsp/edits/cons_v6')
tok = AutoTokenizer.from_pretrained(B)
for s in [" ◇", "◇", " ⊛", "⊛", "a ◇ b", "37 ◇ 12", " ◆", " ○", " △", " ◈", " ⊕", " ⊗", " ⊙", " ♡", " ⊞", " ⋄", " ⬦", " ⊚", " ⊜", " ⊝", "(a ⊛ b)", "(a ◇ b)"]:
    ids = tok.encode(s); print(repr(s), ids, [tok.convert_ids_to_tokens(i) for i in ids])
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
q = "What is 37 ◇ 12? Reply with only the number."
t = tok.apply_chat_template([{"role": "user", "content": D + q}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
print(repr(t))
ids = tok(t).input_ids; print(len(ids)); print([tok.decode([i]) for i in ids])
t2 = tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
ids2 = tok(t2).input_ids; print(len(ids2)); print([tok.decode([i]) for i in ids2])
# which byte tokens: find all vocab tokens that equal the 2nd-byte token of ◇
# neuron occupancy of previous edit
V = torch.load(os.path.expanduser('~/wsp/opagent/lr_all3.pt'))
W6 = load_file(os.path.join(B, 'model.safetensors'))
print([k for k in W6.keys()][:5])
from huggingface_hub import snapshot_download
import glob
orig = glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--Qwen--Qwen3.5-0.8B/snapshots/*/model*.safetensors'))
print(orig)
W0 = {}
for f in orig: W0.update(load_file(f))
k0 = [k for k in W0 if 'layers.0.mlp.gate_proj' in k]; print(k0)
pre6 = [k for k in W6 if 'layers.0.mlp.gate_proj' in k]; print(pre6)
def key(W, l, n):
    c = [k for k in W if f'layers.{l}.mlp.{n}' in k and 'mtp' not in k]
    return c[0]
tot_changed = 0
for l in range(24):
    g6 = W6[key(W6, l, 'gate_proj')].float(); g0 = W0[key(W0, l, 'gate_proj')].float()
    rows = ((g6 - g0).abs().sum(1) > 0).nonzero().flatten().tolist()
    print(l, 'changed gate rows', len(rows), 'js match', sorted(rows) == sorted(V[l]['js']))
# other changed tensors
for k in W6:
    k0c = k if k in W0 else None
    if k0c is None:
        cand = [kk for kk in W0 if kk.endswith(k.split('model.')[-1])]
        k0c = cand[0] if cand else None
    if k0c is None: print('missing', k); continue
    if W6[k].shape != W0[k0c].shape: print('shape', k); continue
    if not torch.equal(W6[k], W0[k0c]):
        if 'mlp' not in k: print('changed non-mlp', k)
