"""LoRA SFT of a Lean prover on (prompt -> answer) pairs (the C-sleep 'sleep' step). Loss on the answer only.

    torchrun --nproc_per_node 2 train_prover.py MODEL_DIR DATA.jsonl OUT_DIR [--epochs 1] [--lr 1e-4] [--tok 16384] [--maxlen 6144]
"""
import json, math, os, random, sys, time
import torch, torch.distributed as dist
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def main():
    mdir, data, out = sys.argv[1:4]
    epochs, lr, tokb, maxlen = arg("--epochs", 1), arg("--lr", 1e-4), arg("--tok", 16384), arg("--maxlen", 6144)
    dist.init_process_group("nccl"); rk, ws = dist.get_rank(), dist.get_world_size(); dev = rk % torch.cuda.device_count()
    torch.cuda.set_device(dev)
    tok = AutoTokenizer.from_pretrained(mdir)
    model = AutoModelForCausalLM.from_pretrained(mdir, dtype=torch.bfloat16, attn_implementation="sdpa").to(dev)
    model.gradient_checkpointing_enable(); model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=64, lora_alpha=128, target_modules="all-linear", lora_dropout=0.0))
    ex = []
    for l in open(data):
        p = json.loads(l)
        pr = tok.apply_chat_template([{"role": "user", "content": p["prompt"]}], tokenize=False, add_generation_prompt=True)
        a = tok(p["answer"] + tok.eos_token, add_special_tokens=False)["input_ids"]; q = tok(pr, add_special_tokens=False)["input_ids"]
        q = q[-(maxlen - len(a)):] if len(a) < maxlen // 2 else None
        if q is not None: ex.append((q, a))
    # token-budget batches of similar length
    rng = random.Random(0); idx = sorted(range(len(ex)), key=lambda i: len(ex[i][0]) + len(ex[i][1]))
    batches, cur = [], []
    for i in idx:
        L = len(ex[i][0]) + len(ex[i][1])
        if cur and (len(cur) + 1) * max(L, max(len(ex[j][0]) + len(ex[j][1]) for j in cur)) > tokb: batches.append(cur); cur = []
        cur.append(i)
    if cur: batches.append(cur)
    batches = batches[: len(batches) // ws * ws]
    steps = epochs * len(batches) // ws
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * s / steps)))
    if rk == 0: print(f"{len(ex)} examples, {len(batches)} batches, {steps} steps/rank", flush=True)
    model.train(); step = 0; t0 = time.time()
    for ep in range(epochs):
        order = batches[:]; rng.shuffle(order)
        for bi in range(rk, len(order), ws):
            b = order[bi]; L = max(len(ex[i][0]) + len(ex[i][1]) for i in b)
            ids = torch.full((len(b), L), tok.pad_token_id or 0); lab = torch.full((len(b), L), -100); att = torch.zeros((len(b), L), dtype=torch.long)
            for r, i in enumerate(b):
                q, a = ex[i]; s = q + a; ids[r, :len(s)] = torch.tensor(s); lab[r, len(q):len(s)] = torch.tensor(a); att[r, :len(s)] = 1
            loss = model(input_ids=ids.to(dev), attention_mask=att.to(dev), labels=lab.to(dev)).loss
            loss.backward()
            for p in params:
                if p.grad is not None: dist.all_reduce(p.grad); p.grad /= ws
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); opt.zero_grad(); step += 1
            if rk == 0 and step % 20 == 0: print(f"ep {ep} step {step}/{steps} loss {loss.item():.4f} {time.time() - t0:.0f}s", flush=True)
    if rk == 0: model.save_pretrained(out); tok.save_pretrained(out); print("saved", out, flush=True)
    dist.barrier(); dist.destroy_process_group()


if __name__ == "__main__":
    main()
