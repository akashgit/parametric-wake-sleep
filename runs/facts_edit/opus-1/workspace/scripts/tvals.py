# Teacher "doc reads" per layer at every turn position (positions 3..n-1 of each turn), saved to tv/L{l}.npy.
#  full attention : o_proj( sigmoid(gate) * sum_{j in prefix} a_pj v_j )   (prefix = doc + earlier turns; excludes chat-prefix 0-2 and the turn itself)
#  linear attention: mixer(full teacher context) - mixer(pristine chat prefix + same turn)   (= read of the prefix's recurrent state)
import sys, json, os, time, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb, repeat_kv
torch.set_num_threads(80)
os.makedirs('tv', exist_ok=True)
off, lens = offsets(); meta = json.load(open('r1_meta.json')); texts = json.load(open('r1.json'))
m = model(); T = tok()
turns = [(ti, k, t['start'], t['n']) for ti, mm in enumerate(meta) for k, t in enumerate(mm.get('turns', []))]
tpos = np.concatenate([[0], np.cumsum([n - 3 for _, _, _, n in turns])]); np.save('tv/tpos.npy', tpos)
json.dump(turns, open('tv/turns.json', 'w'))
pre_ti = [i for i, mm in enumerate(meta) if mm['kind'] == 'S'][0]
def batched_mixer(l, seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    Ly = m.model.layers[l]; xn = Ly.input_layernorm(x)
    out = Ly.linear_attn(hidden_states=xn, cache=None, attention_mask=None)
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
for l in LAYERS:
    t0 = time.time(); Ly = m.model.layers[l]
    V = np.zeros((tpos[-1], 1024), np.float16)
    Hp = H(l - 1) if l > 0 else None
    pre = np.asarray(Hp[off[pre_ti]:off[pre_ti] + 3], dtype=np.float32) if l > 0 else embed(T(texts[pre_ti]).input_ids[:3]).numpy()
    byt = {}
    for gi, (ti, k, s, n) in enumerate(turns): byt.setdefault(ti, []).append((gi, s, n))
    for ti, lst in byt.items():
        a, b = off[ti], off[ti + 1]
        h = np.asarray(Hp[a:b], dtype=np.float32) if l > 0 else embed(T(texts[ti]).input_ids).numpy()
        if hasattr(Ly, 'linear_attn'):
            full = batched_mixer(l, [h])[0]
            seqs = [np.concatenate([pre, h[s + 3:s + n]]) for _, s, n in lst]
            for j in range(0, len(seqs), 48):
                outs = batched_mixer(l, seqs[j:j + 48])
                for (gi, s, n), o in zip(lst[j:j + 48], outs):
                    V[tpos[gi]:tpos[gi + 1]] = full[s + 3:s + n] - o[3:]
        else:
            A = Ly.self_attn; x = Ly.input_layernorm(torch.as_tensor(h))[None]; N = x.shape[1]; hd = A.head_dim
            q, gate = torch.chunk(A.q_proj(x).view(1, N, -1, hd * 2), 2, dim=-1); gate = gate.reshape(1, N, -1)
            q = A.q_norm(q.view(1, N, -1, hd)).transpose(1, 2); kk = A.k_norm(A.k_proj(x).view(1, N, -1, hd)).transpose(1, 2)
            v = A.v_proj(x).view(1, N, -1, hd).transpose(1, 2)
            pid = torch.arange(N).view(1, 1, -1).expand(3, 1, -1); cos, sin = m.model.rotary_emb(x, pid)
            q, kk = apply_rotary_pos_emb(q, kk, cos, sin); kk = repeat_kv(kk, A.num_key_value_groups)[0]; v = repeat_kv(v, A.num_key_value_groups)[0]
            for gi, s, n in lst:
                pos = torch.arange(s + 3, s + n)
                sc = (q[0][:, pos] @ kk.transpose(1, 2)) * A.scaling
                sc = sc.masked_fill((torch.arange(N)[None, :] > pos[:, None])[None], float('-inf'))
                att = sc.softmax(-1)
                msk = torch.zeros(N); msk[3:s] = 1
                o = torch.einsum('hpn,hnd->phd', att * msk[None, None], v).reshape(len(pos), -1)
                V[tpos[gi]:tpos[gi + 1]] = A.o_proj(o * torch.sigmoid(gate[0, pos])).numpy()
    np.save(f'tv/L{l}.npy', V)
    print(f'L{l} {time.time() - t0:.0f}s |v| mean {np.linalg.norm(V.astype(np.float32), axis=1).mean():.3f}', flush=True)
