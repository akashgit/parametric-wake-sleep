"""E0 supervised arms (paper Sec. E0): one LoRA adapter per theorem, trained from BASE on that theorem's pairs; the base model is loaded
once and every theorem gets a fresh adapter (train_ttt.py's recipe: r=16, alpha=32, 4 epochs, lr 1e-4, bs 4, cosine, --min-steps 30).
Rows with "neg": 1 (arm B) use the NFT loss (Chen et al. 2025, negative-aware fine-tuning): with R_t = pi_theta(y_t)/pi_ref(y_t)
(pi_ref = BASE, the adapter disabled) and r = the lemma's success-rate estimate, a negative's per-token loss is
-log max((1 - r R_t) / (1 - r), eps); positives keep the SFT loss (same gradient as -log R_t).
    python e0_sft.py BASE DATADIR OUT --files t1,t5,... [--epochs 4] [--lr 1e-4] [--r 16] [--bs 4] [--seed 0] [--min-steps 30]
    python e0_sft.py BASE DATAFILE OUTDIR --merge            (start prover: one adapter on DATAFILE, merged into BASE, saved in full)
GPU seconds per adapter are appended to OUT/gpu_log.jsonl."""
import json, math, os, random, sys, time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d

base, ddir, out = sys.argv[1:4]
EPOCHS, LR, R, BS, SEED, MINSTEPS, MAXLEN, EPS = arg("--epochs", 4), arg("--lr", 1e-4), arg("--r", 16), arg("--bs", 4), arg("--seed", 0), arg("--min-steps", 30), 3072, 0.05
MERGE = "--merge" in sys.argv
files = [f for f in arg("--files", "").split(",") if f]
tok = AutoTokenizer.from_pretrained(base)
if tok.pad_token_id is None: tok.pad_token = tok.eos_token


def example(row):
    p = tok.apply_chat_template([{"role": "user", "content": row["prompt"]}], tokenize=False, add_generation_prompt=True)
    pi = tok(p, add_special_tokens=False)["input_ids"]; ai = tok(row["response"], add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    pi = pi[-(MAXLEN - len(ai)):] if len(pi) + len(ai) > MAXLEN else pi
    return dict(ids=(pi + ai)[:MAXLEN], lab=([-100] * len(pi) + ai)[:MAXLEN], neg=int(row.get("neg", 0)), r=float(row.get("r", 0.0)))


model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).cuda()
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
cfg = LoraConfig(r=R, lora_alpha=2 * R, lora_dropout=0.0, task_type="CAUSAL_LM",
                 target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])


def token_logp(m, batch):
    L = max(len(e["ids"]) for e in batch)
    ids = torch.tensor([e["ids"] + [tok.pad_token_id] * (L - len(e["ids"])) for e in batch]).cuda()
    lab = torch.tensor([e["lab"] + [-100] * (L - len(e["lab"])) for e in batch]).cuda()
    att = torch.tensor([[1] * len(e["ids"]) + [0] * (L - len(e["ids"])) for e in batch]).cuda()
    logits = m(input_ids=ids, attention_mask=att).logits[:, :-1].float()
    tgt = lab[:, 1:]; mask = (tgt != -100)
    lp = torch.log_softmax(logits, -1).gather(-1, tgt.clamp(min=0).unsqueeze(-1)).squeeze(-1)
    return lp, mask


def batch_loss(pm, batch):
    lp, mask = token_logp(pm, batch)
    neg = torch.tensor([e["neg"] for e in batch], device=lp.device).bool()
    loss = torch.zeros((), device=lp.device)
    pos_tok = (-(lp * mask).sum(1) / mask.sum(1).clamp(min=1))
    if neg.any():
        with torch.no_grad(), pm.disable_adapter():
            ref, _ = token_logp(pm, batch)
        r = torch.tensor([e["r"] for e in batch], device=lp.device).unsqueeze(1)
        ratio = torch.exp(lp - ref)
        nl = -torch.log(torch.clamp((1 - r * ratio) / (1 - r), min=EPS))
        neg_tok = (nl * mask).sum(1) / mask.sum(1).clamp(min=1)
        per = torch.where(neg, neg_tok, pos_tok)
    else: per = pos_tok
    return per.mean()


def train(D, tag):
    rng = random.Random(SEED); torch.manual_seed(SEED)
    reps = max(1, math.ceil(MINSTEPS * BS / (EPOCHS * len(D))))
    pm = get_peft_model(model, cfg)
    opt = torch.optim.AdamW([p for p in pm.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)
    total = EPOCHS * math.ceil(len(D) * reps / BS); step = 0; t0 = time.time(); pm.train(); tot = n = 0
    for ep in range(EPOCHS):
        data = D * reps; rng.shuffle(data); tot = n = 0
        for b in range(0, len(data), BS):
            lr = LR * min(1.0, (step + 1) / 5) * 0.5 * (1 + math.cos(math.pi * step / total))
            for g in opt.param_groups: g["lr"] = lr
            loss = batch_loss(pm, data[b:b + BS]); loss.backward()
            torch.nn.utils.clip_grad_norm_(pm.parameters(), 1.0); opt.step(); opt.zero_grad(); step += 1; tot += loss.item(); n += 1
    secs = time.time() - t0
    print(tag, f"examples {len(D)} (neg {sum(e['neg'] for e in D)}) x{reps} steps {step} last-epoch loss {tot / max(n, 1):.3f} {secs:.0f}s", flush=True)
    return pm, opt, dict(tag=tag, examples=len(D), neg=sum(e["neg"] for e in D), reps=reps, steps=step, loss=round(tot / max(n, 1), 4), gpu_secs=round(secs, 1))


if MERGE:
    D = [example(json.loads(l)) for l in open(ddir)]
    pm, opt, info = train(D, os.path.basename(ddir))
    t0 = time.time(); m = pm.merge_and_unload(); m.save_pretrained(out, safe_serialization=True); tok.save_pretrained(out)
    info["merge_secs"] = round(time.time() - t0, 1)
    with open(os.path.join(out, "gpu_log.jsonl"), "a") as f: f.write(json.dumps(dict(info, base=base, out=out)) + "\n")
    print("MERGED", out, flush=True); sys.exit()

os.makedirs(out, exist_ok=True)
for f in files:
    if os.path.exists(f"{out}/{f}/adapter_config.json"): print(f, "exists", flush=True); continue
    D = [example(json.loads(l)) for l in open(f"{ddir}/{f}.jsonl")]
    if not D: print(f, "no data", flush=True); continue
    pm, opt, info = train(D, f)
    pm.save_pretrained(f"{out}/{f}")
    with open(f"{out}/gpu_log.jsonl", "a") as fh: fh.write(json.dumps(dict(info, base=base, data=ddir)) + "\n")
    model = pm.unload(); del pm, opt; torch.cuda.empty_cache()
print("E0 SFT DONE", flush=True)
