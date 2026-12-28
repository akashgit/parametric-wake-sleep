"""Form E (parametric memory): write the research record into Qwen3-8B's weights.

Data: Opus-written Q/A pairs about the raw record (chat format, loss on the answer only)
      + the raw record itself as plain text (loss on every token).
Model: LoRA r64/a128 on all attention + MLP projections, merged at the end so vLLM can serve it.

    python train_pmem.py BASE QA_DIR CORPUS_DIR OUT [--epochs 4] [--lr 1e-4] [--bs 8]
"""
import glob, json, math, os, random, sys, time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d

base, qa_dir, corpus_dir, out = sys.argv[1:5]
EPOCHS, LR, BS, MAXLEN = arg("--epochs", 4), arg("--lr", 1e-4), arg("--bs", 8), 1024
rng = random.Random(0); torch.manual_seed(0)
tok = AutoTokenizer.from_pretrained(base)

def chat_example(q, a):
    p = tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    pi = tok(p, add_special_tokens=False)["input_ids"]; ai = tok(a + "<|im_end|>\n", add_special_tokens=False)["input_ids"]
    ids = (pi + ai)[:MAXLEN]; lab = ([-100] * len(pi) + ai)[:MAXLEN]
    return ids, lab

QA = []
for f in sorted(glob.glob(f"{qa_dir}/*.jsonl")):
    for line in open(f):
        line = line.strip()
        if not line.startswith("{"): continue
        try: r = json.loads(line)
        except Exception: continue
        if r.get("q") and r.get("a"): QA.append(chat_example(r["q"], r["a"]))
RAW = []
for f in sorted(glob.glob(f"{corpus_dir}/*")):
    ids = tok(f"SOURCE FILE: {os.path.basename(f).replace('__', '/')}\n\n" + open(f).read(), add_special_tokens=False)["input_ids"]
    for i in range(0, len(ids), MAXLEN - 64):
        w = ids[i:i + MAXLEN]; RAW.append((w, list(w)))
print(f"QA examples {len(QA)}  raw windows {len(RAW)}", flush=True)

model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).cuda()
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=64, lora_alpha=128, lora_dropout=0.0, task_type="CAUSAL_LM",
                       target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)
steps_total = EPOCHS * math.ceil((len(QA) + len(RAW)) / BS); step = 0; t0 = time.time()

def batch_loss(batch):
    L = max(len(i) for i, _ in batch)
    ids = torch.tensor([i + [tok.pad_token_id] * (L - len(i)) for i, _ in batch]).cuda()
    lab = torch.tensor([l + [-100] * (L - len(l)) for _, l in batch]).cuda()
    att = torch.tensor([[1] * len(i) + [0] * (L - len(i)) for i, _ in batch]).cuda()
    return model(input_ids=ids, attention_mask=att, labels=lab).loss

model.train()
for ep in range(EPOCHS):
    data = QA + RAW; rng.shuffle(data); tot = n = 0
    for b in range(0, len(data), BS):
        lr = LR * min(1.0, (step + 1) / 30) * 0.5 * (1 + math.cos(math.pi * step / steps_total))
        for g in opt.param_groups: g["lr"] = lr
        loss = batch_loss(data[b:b + BS]); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); opt.zero_grad(); step += 1
        tot += loss.item(); n += 1
        if step % 50 == 0: print(f"ep {ep} step {step}/{steps_total} loss {tot / n:.3f} {time.time() - t0:.0f}s", flush=True)
    print(f"epoch {ep} mean loss {tot / n:.3f}", flush=True)

model = model.merge_and_unload(); model.save_pretrained(out, safe_serialization=True); tok.save_pretrained(out)
print("saved", out, flush=True)
