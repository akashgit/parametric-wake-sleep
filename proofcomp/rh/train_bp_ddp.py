"""Multi-GPU (torchrun) LoRA training of the prover on (prompt -> proof) pairs; merged model saved by rank 0.
    torchrun --nproc_per_node 4 train_bp_ddp.py BASE DATA.jsonl OUT [--epochs 1] [--lr 1e-4] [--bs 4]
Batches are length-bucketed (less padding); each rank takes every world-th batch.
"""
import json, math, os, random, sys, time
import torch, torch.distributed as dist
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d

base, data, out = sys.argv[1:4]
EPOCHS, LR, BS, MAXLEN = arg("--epochs", 1), arg("--lr", 1e-4), arg("--bs", 4), 3072
dist.init_process_group("nccl"); rank, world = dist.get_rank(), dist.get_world_size(); torch.cuda.set_device(rank)
rng = random.Random(0); torch.manual_seed(0)
tok = AutoTokenizer.from_pretrained(base)
if tok.pad_token_id is None: tok.pad_token = tok.eos_token

def example(prompt, resp):
    p = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
    pi = tok(p, add_special_tokens=False)["input_ids"]; ai = tok(resp, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    if len(pi) + len(ai) > MAXLEN: pi = pi[-max(256, MAXLEN - len(ai)):]
    return (pi + ai)[:MAXLEN], ([-100] * len(pi) + ai)[:MAXLEN]

D = [example(r["prompt"], r["response"]) for r in map(json.loads, open(data))]
D.sort(key=lambda x: len(x[0])); batches = [D[i:i + BS] for i in range(0, len(D), BS)]
if rank == 0: print(f"examples {len(D)} batches {len(batches)} tokens {sum(len(x[0]) for x in D)}", flush=True)

model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).cuda()
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False}); model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=64, lora_alpha=128, lora_dropout=0.0, task_type="CAUSAL_LM",
                       target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
ddp = torch.nn.parallel.DistributedDataParallel(model, device_ids=[rank], find_unused_parameters=False)
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)
per_rank = len(batches) // world; steps_total = EPOCHS * per_rank; step = 0; t0 = time.time()

def loss_of(batch):
    L = max(len(i) for i, _ in batch)
    ids = torch.tensor([i + [tok.pad_token_id] * (L - len(i)) for i, _ in batch]).cuda()
    lab = torch.tensor([l + [-100] * (L - len(l)) for _, l in batch]).cuda()
    att = torch.tensor([[1] * len(i) + [0] * (L - len(i)) for i, _ in batch]).cuda()
    return ddp(input_ids=ids, attention_mask=att, labels=lab).loss

ddp.train()
for ep in range(EPOCHS):
    order = list(range(len(batches))); random.Random(ep).shuffle(order); mine = order[rank::world][:per_rank]; tot = n = 0
    for b in mine:
        lr = LR * min(1.0, (step + 1) / 30) * 0.5 * (1 + math.cos(math.pi * step / steps_total))
        for g in opt.param_groups: g["lr"] = lr
        loss = loss_of(batches[b]); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); opt.zero_grad(); step += 1
        tot += loss.item(); n += 1
        if rank == 0 and step % 100 == 0: print(f"ep {ep} step {step}/{steps_total} loss {tot / n:.3f} {time.time() - t0:.0f}s", flush=True)
    if rank == 0: print(f"epoch {ep} mean loss {tot / max(n, 1):.3f}", flush=True)
dist.barrier()
if rank == 0:
    merged = model.merge_and_unload(); merged.save_pretrained(out, safe_serialization=True); tok.save_pretrained(out); print("saved", out, flush=True)
dist.barrier(); dist.destroy_process_group()
