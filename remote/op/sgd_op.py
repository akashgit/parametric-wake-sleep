"""Gradient baseline: fine-tune on k no-definition examples (practice split, templates 0,1).  python sgd_op.py K OUTDIR [--emb-only]"""
import sys, random, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
sys.argv += [] ; K, out = int(sys.argv[1]), sys.argv[2]; emb_only = "--emb-only" in sys.argv
from op_eval import pairs, TEMPL
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.bfloat16).cuda()
P = pairs("practice", K); rng = random.Random(0)
data = []
for (a, b) in P:
    q = TEMPL[rng.choice([0, 1])].format(a=a, b=b)
    pr = tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    data.append((pr, f"{2*a+b}<|im_end|>"))
if emb_only:
    for p in m.parameters(): p.requires_grad_(False)
    E = m.get_input_embeddings().weight; E.requires_grad_(True)
    ids = torch.tensor(tok(" ⊛").input_ids).cuda()
    params = [E]
else:
    params = [p for p in m.parameters()]
opt = torch.optim.AdamW(params, lr=1e-3 if emb_only else 1e-5, weight_decay=0.0)
steps = max(100, 3 * K // 8)
for s in range(steps):
    batch = [data[rng.randrange(len(data))] for _ in range(8)]
    enc = [tok(p + a, return_tensors="pt").input_ids[0] for p, a in batch]
    plen = [len(tok(p).input_ids) for p, _ in batch]
    L = max(len(e) for e in enc); x = torch.full((8, L), tok.pad_token_id or 0); y = torch.full((8, L), -100)
    for i, (e, pl) in enumerate(zip(enc, plen)): x[i, :len(e)] = e; y[i, pl:len(e)] = e[pl:]
    loss = m(x.cuda(), labels=y.cuda()).loss
    opt.zero_grad(); loss.backward()
    if emb_only:
        mask = torch.zeros_like(E.grad); mask[ids] = 1; E.grad *= mask
    opt.step()
m.save_pretrained(out); tok.save_pretrained(out); print("saved", out, "steps", steps, "final loss", float(loss))
