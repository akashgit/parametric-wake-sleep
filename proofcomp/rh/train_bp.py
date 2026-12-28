"""Blueprint sleep: LoRA-train the base prover on verified (prompt -> proof) pairs, then merge (vLLM serves the merged model).
    python train_bp.py BASE DATA.jsonl OUT [--epochs 3] [--lr 1e-4] [--bs 8]
"""
import json, math, random, sys, time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d

base, data, out = sys.argv[1:4]
EPOCHS, LR, BS, MAXLEN = arg("--epochs", 3), arg("--lr", 1e-4), arg("--bs", 4), 3072
rng = random.Random(0); torch.manual_seed(0)
tok = AutoTokenizer.from_pretrained(base)
if tok.pad_token_id is None: tok.pad_token = tok.eos_token

def example(prompt, resp):
    p = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
    pi = tok(p, add_special_tokens=False)["input_ids"]; ai = tok(resp, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    pi = pi[-(MAXLEN - len(ai)):] if len(pi) + len(ai) > MAXLEN else pi
    return (pi + ai)[:MAXLEN], ([-100] * len(pi) + ai)[:MAXLEN]

D = [example(r["prompt"], r["response"]) for r in map(json.loads, open(data))]
print(f"examples {len(D)}", flush=True)

model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).cuda()
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=64, lora_alpha=128, lora_dropout=0.0, task_type="CAUSAL_LM",
                       target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)
steps_total = EPOCHS * math.ceil(len(D) / BS); step = 0; t0 = time.time()

def batch_loss(batch):
    L = max(len(i) for i, _ in batch)
    ids = torch.tensor([i + [tok.pad_token_id] * (L - len(i)) for i, _ in batch]).cuda()
    lab = torch.tensor([l + [-100] * (L - len(l)) for _, l in batch]).cuda()
    att = torch.tensor([[1] * len(i) + [0] * (L - len(i)) for i, _ in batch]).cuda()
    return model(input_ids=ids, attention_mask=att, labels=lab).loss

model.train()
for ep in range(EPOCHS):
    data = list(D); rng.shuffle(data); tot = n = 0
    for b in range(0, len(data), BS):
        lr = LR * min(1.0, (step + 1) / 10) * 0.5 * (1 + math.cos(math.pi * step / steps_total))
        for g in opt.param_groups: g["lr"] = lr
        loss = batch_loss(data[b:b + BS]); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); opt.zero_grad(); step += 1
        tot += loss.item(); n += 1
        if step % 50 == 0: print(f"ep {ep} step {step}/{steps_total} loss {tot / n:.3f} {time.time() - t0:.0f}s", flush=True)
    print(f"epoch {ep} mean loss {tot / n:.3f}", flush=True)

model = model.merge_and_unload(); model.save_pretrained(out, safe_serialization=True); tok.save_pretrained(out)
print("saved", out, flush=True)
