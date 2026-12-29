"""P1(d) per-problem practice: one small LoRA ADAPTER per file (not merged), trained on top of BASE (e.g. the practised apprentice
bpc3) on that file's local verified proofs. The base model is loaded once; each file gets a fresh adapter, saved to OUT/FILEID, then
removed. vLLM serves all adapters on one BASE server (--enable-lora --lora-modules FILEID=OUT/FILEID ...).
    python train_ttt.py BASE DATADIR OUT --files F1,F2,... [--epochs 4] [--lr 1e-4] [--r 16] [--bs 4] [--seed 0] [--min-steps 30]
--min-steps: small files are repeated so that every adapter gets at least this many optimizer steps."""
import json, math, os, random, sys, time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d

base, ddir, out = sys.argv[1:4]
EPOCHS, LR, R, BS, SEED, MINSTEPS, MAXLEN = arg("--epochs", 4), arg("--lr", 1e-4), arg("--r", 16), arg("--bs", 4), arg("--seed", 0), arg("--min-steps", 30), 3072
files = [f for f in arg("--files", "").split(",") if f]
tok = AutoTokenizer.from_pretrained(base)
if tok.pad_token_id is None: tok.pad_token = tok.eos_token

def example(prompt, resp):
    p = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
    pi = tok(p, add_special_tokens=False)["input_ids"]; ai = tok(resp, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    pi = pi[-(MAXLEN - len(ai)):] if len(pi) + len(ai) > MAXLEN else pi
    return (pi + ai)[:MAXLEN], ([-100] * len(pi) + ai)[:MAXLEN]

model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).cuda()
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
cfg = LoraConfig(r=R, lora_alpha=2 * R, lora_dropout=0.0, task_type="CAUSAL_LM",
                 target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])

def batch_loss(m, batch):
    L = max(len(i) for i, _ in batch)
    ids = torch.tensor([i + [tok.pad_token_id] * (L - len(i)) for i, _ in batch]).cuda()
    lab = torch.tensor([l + [-100] * (L - len(l)) for _, l in batch]).cuda()
    att = torch.tensor([[1] * len(i) + [0] * (L - len(i)) for i, _ in batch]).cuda()
    return m(input_ids=ids, attention_mask=att, labels=lab).loss

for f in files:
    if os.path.exists(f"{out}/{f}/adapter_config.json"): print(f, "exists", flush=True); continue
    D = [example(r["prompt"], r["response"]) for r in map(json.loads, open(f"{ddir}/{f}.jsonl"))]
    if not D: print(f, "no data", flush=True); continue
    rng = random.Random(SEED); torch.manual_seed(SEED)
    reps = max(1, math.ceil(MINSTEPS * BS / (EPOCHS * len(D))))          # tiny files: repeat the data
    pm = get_peft_model(model, cfg)
    opt = torch.optim.AdamW([p for p in pm.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)
    total = EPOCHS * math.ceil(len(D) * reps / BS); step = 0; t0 = time.time(); pm.train()
    for ep in range(EPOCHS):
        data = D * reps; rng.shuffle(data); tot = n = 0
        for b in range(0, len(data), BS):
            lr = LR * min(1.0, (step + 1) / 5) * 0.5 * (1 + math.cos(math.pi * step / total))
            for g in opt.param_groups: g["lr"] = lr
            loss = batch_loss(pm, data[b:b + BS]); loss.backward()
            torch.nn.utils.clip_grad_norm_(pm.parameters(), 1.0); opt.step(); opt.zero_grad(); step += 1; tot += loss.item(); n += 1
    pm.save_pretrained(f"{out}/{f}")
    print(f, f"examples {len(D)} x{reps} steps {step} last-epoch loss {tot / max(n, 1):.3f} {time.time() - t0:.0f}s", flush=True)
    model = pm.unload()                                       # remove the adapter (no merge): the next file starts from BASE again
    del pm, opt; torch.cuda.empty_cache()
print("TTT DONE", flush=True)
