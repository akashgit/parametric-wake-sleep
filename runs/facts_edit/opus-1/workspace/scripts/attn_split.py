# Diagnostic: split full-attention outputs at question/answer positions into doc-sourced vs local parts (teacher run),
# compare with the student's undiluted local attention, and logit-lens the doc-sourced part at p0.
import sys, json, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
off, lens = offsets(); texts = json.load(open('r1.json')); meta = json.load(open('r1_meta.json'))
T = tok(); m = model(); THINK_END = T.convert_tokens_to_ids('</think>')
lm = m.lm_head.weight; fn = m.model.norm
def attn_parts(l, h, segs):
    """h: [N,1024] teacher residual (layer l-1) for a whole text. segs: list of (start,n). returns per seg dict of parts at positions start+3..start+n-1"""
    L = m.model.layers[l]; A = L.self_attn
    x = L.input_layernorm(torch.as_tensor(h))[None]; N = x.shape[1]; hd = A.head_dim
    q, gate = torch.chunk(A.q_proj(x).view(1, N, -1, hd * 2), 2, dim=-1); gate = gate.reshape(1, N, -1)
    q = A.q_norm(q.view(1, N, -1, hd)).transpose(1, 2); k = A.k_norm(A.k_proj(x).view(1, N, -1, hd)).transpose(1, 2)
    v = A.v_proj(x).view(1, N, -1, hd).transpose(1, 2)
    pid = torch.arange(N).view(1, 1, -1).expand(3, 1, -1); cos, sin = m.model.rotary_emb(x, pid)
    from transformers.models.qwen3_5.modeling_qwen3_5 import apply_rotary_pos_emb, repeat_kv
    q, k = apply_rotary_pos_emb(q, k, cos, sin); k = repeat_kv(k, A.num_key_value_groups); v = repeat_kv(v, A.num_key_value_groups)
    out = []
    for (s, n) in segs:
        pos = torch.arange(s + 3, s + n)
        sc = (q[0][:, pos] @ k[0].transpose(1, 2)) * A.scaling  # [H, P, N]
        causal = torch.arange(N)[None, :] > pos[:, None]; sc = sc.masked_fill(causal[None], float('-inf'))
        a = sc.softmax(-1)  # [H,P,N]
        docm = torch.zeros(N, dtype=torch.bool); docm[3:s] = True
        def proj(mask):
            o = torch.einsum('hpn,hnd->phd', a * mask[None, None, :].float(), v[0]).reshape(len(pos), -1)
            return A.o_proj(o * torch.sigmoid(gate[0, pos]))
        out.append(dict(doc=proj(docm), local=proj(~docm), docmass=(a * docm[None, None].float()).sum(-1).mean(0)))
    return out
pre_ti = [i for i, mm in enumerate(meta) if mm['kind'] == 'S'][0]
ti_list = [i for i, mm in enumerate(meta) if mm['kind'] == 'A'][:2] + [i for i, mm in enumerate(meta) if mm['kind'] == 'CD'][:1]
for l in [3, 7, 11, 15, 19, 23]:
    Hp = H(l - 1); stats = {}
    for ti in ti_list:
        a, b = off[ti], off[ti + 1]; h = np.asarray(Hp[a:b], dtype=np.float32)
        turns = meta[ti]['turns'][:40]
        parts = attn_parts(l, h, [(t['start'], t['n']) for t in turns])
        pre = np.asarray(Hp[off[pre_ti]:off[pre_ti] + 3], dtype=np.float32)
        for t, pp in zip(turns, parts):
            s, n = t['start'], t['n']
            stu = mixer(l, np.concatenate([pre, h[s + 3:s + n]]))[3:]
            ids = T(texts[ti]).input_ids[s:s + n] if False else None
            tt = t['type']
            for name, val in (('doc', pp['doc']), ('local_T', pp['local']), ('stu', stu), ('T-S', pp['doc'] + pp['local'] - stu)):
                st = stats.setdefault((tt, name), []); st.append(float(val.norm(dim=-1).mean()))
            stats.setdefault((tt, 'docmass'), []).append(float(pp['docmass'].mean()))
            stats.setdefault((tt, '|h|'), []).append(float(np.linalg.norm(h[s + 3:s + n], axis=1).mean()))
            if tt.endswith('latent'):
                # p0 index within turn: position of '\n\n' after </think>; relative index in parts = p0-3
                tids = T(f"<|im_start|>user\n{t['user']}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{t['asst']}<|im_end|>").input_ids
                p0 = tids.index(THINK_END) + 1; nxt = tids[p0 + 1]
                hfin = torch.as_tensor(np.asarray(H(22)[a + s + p0], dtype=np.float32))
                rms = hfin.pow(2).mean().sqrt()
                lg = lm @ ((1 + fn.weight) * pp['doc'][p0 - 3] / rms)
                rank = int((lg > lg[nxt]).sum()); stats.setdefault((tt, 'docpart_rank_of_answer@p0'), []).append(rank)
    print(f'L{l}', {f'{k[0]}/{k[1]}': round(float(np.median(v)), 3) for k, v in sorted(stats.items())}, flush=True)
