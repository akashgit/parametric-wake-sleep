"""Gradient consolidation baselines for the synthetic-facts document.
   python train_facts.py METHOD PARAM OUT WORLD.json [TEACHER.json] [--steps N]
METHOD: ft_doc   LM loss on the document (sentence order reshuffled every step)
        ft_aug   LM loss on the 5-phrasing augmented document
        ft_qa    SFT on direct questions (train templates) with gold answers
        cd_logit context distillation: student (no doc) matches teacher (doc in context) token distributions on wake traces
        cd_act   cd_logit + residual-stream matching at every layer on the aligned (question + response) positions
PARAM:  lora (r=64, all linear layers) | full
The model is saved merged (plain Qwen checkpoint) so vLLM can evaluate it."""
import json, sys, random, math, torch, torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer
METHOD, PARAM, OUT, WPATH = sys.argv[1:5]; TPATH = sys.argv[5] if len(sys.argv) > 5 and not sys.argv[5].startswith("--") else None
STEPS = int(sys.argv[sys.argv.index("--steps") + 1]) if "--steps" in sys.argv else 400
M = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "Qwen/Qwen3.5-0.8B"; dev = "cuda"; SEED = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 0; rng = random.Random(SEED); torch.manual_seed(SEED)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B"); W = json.load(open(WPATH))
model = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).to(dev)
teacher = None
if METHOD.startswith("cd"):
    teacher = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).to(dev).eval()
    for p in teacher.parameters(): p.requires_grad_(False)
if PARAM == "lora":
    from peft import LoraConfig, get_peft_model
    model = get_peft_model(model, LoraConfig(r=64, lora_alpha=128, target_modules="all-linear", lora_dropout=0.0))
    lr = 2e-4
else:
    lr = 1e-5
if "--lr" in sys.argv: lr = float(sys.argv[sys.argv.index("--lr") + 1])
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * 0.5 * (1 + math.cos(math.pi * s / STEPS)))
model.train(); model.gradient_checkpointing_enable() if PARAM == "full" else None
from world import DOC_T, facts, Q
from eval_facts import SUF
FACTS = facts(W["world"])
def doc_sample(phr):
    S = [DOC_T[r][rng.choice(phr)].format(n=n, v=v) for (r, n, v) in FACTS]; rng.shuffle(S); return " ".join(S)
def lm_batch(texts):
    enc = tok(texts, return_tensors="pt", padding=True); x = enc.input_ids.to(dev); y = x.clone(); y[enc.attention_mask.to(dev) == 0] = -100
    return x, enc.attention_mask.to(dev), y
def sft_batch(pairs):  # (prompt, answer) -> loss only on answer
    xs, ys = [], []
    for p, a in pairs:
        pi = tok(p).input_ids; ai = tok(a + "<|im_end|>").input_ids; xs.append(pi + ai); ys.append([-100] * len(pi) + ai)
    L = max(map(len, xs)); pad = tok.pad_token_id
    x = torch.tensor([s + [pad] * (L - len(s)) for s in xs]); y = torch.tensor([s + [-100] * (L - len(s)) for s in ys])
    return x.to(dev), (x != pad).long().to(dev) if False else torch.tensor([[1] * len(s) + [0] * (L - len(s)) for s in xs]).to(dev), y.to(dev)
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
if METHOD == "ft_qa":
    QA = [(chat(q["q"] + SUF["latent"]), q["a"]) for q in W["questions"] if q["type"] == "direct" and q["split"] == "train"]
if METHOD.startswith("cd"):
    T = json.load(open(TPATH)); TR = []
    for d in T:
        s = tok(d["student_prompt"] + d["response"] + "<|im_end|>").input_ids; t = tok(d["teacher_prompt"] + d["response"] + "<|im_end|>").input_ids
        k = 0
        while k < min(len(s), len(t)) and s[-1 - k] == t[-1 - k]: k += 1      # aligned suffix (question + response)
        r = len(tok(d["response"] + "<|im_end|>").input_ids)
        TR.append((s, t, k, r))
    print("aligned suffix tokens: mean", sum(x[2] for x in TR) / len(TR), "response tokens mean", sum(x[3] for x in TR) / len(TR))
for step in range(STEPS):
    if METHOD in ("ft_doc", "ft_aug"):
        texts = [doc_sample([0] if METHOD == "ft_doc" else range(5)) for _ in range(2)]
        if METHOD == "ft_aug": texts = [t[:9000] for t in texts]
        x, am, y = lm_batch(texts); loss = model(input_ids=x, attention_mask=am, labels=y).loss
    elif METHOD == "ft_qa":
        x, am, y = sft_batch([QA[rng.randrange(len(QA))] for _ in range(16)]); loss = model(input_ids=x, attention_mask=am, labels=y).loss
    else:
        loss = 0.0; B = 4
        for (s, t, k, r) in [TR[rng.randrange(len(TR))] for _ in range(B)]:
            k = min(k, len(s) - 1)
            so = model(input_ids=torch.tensor([s], device=dev), output_hidden_states=METHOD == "cd_act")
            with torch.no_grad(): to = teacher(input_ids=torch.tensor([t], device=dev), output_hidden_states=METHOD == "cd_act")
            # distribution matching on positions predicting response tokens (the last r tokens)
            sl = so.logits[0, -r - 1:-1].float(); tl = to.logits[0, -r - 1:-1].float()
            l = F.kl_div(F.log_softmax(sl, -1), F.log_softmax(tl, -1), log_target=True, reduction="batchmean")
            if METHOD == "cd_act":
                la = 0.0
                for hs, ht in zip(so.hidden_states[1:], to.hidden_states[1:]):
                    a, b = hs[0, -k:].float(), ht[0, -k:].float()
                    la = la + ((a - b) ** 2).mean() / (b ** 2).mean()
                l = l + la / len(so.hidden_states[1:]) * 10.0
            loss = loss + l / B
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step()
    if step % 50 == 0 or step == STEPS - 1: print(f"step {step} loss {float(loss):.4f}", flush=True)
if PARAM == "lora": model = model.merge_and_unload()
model.save_pretrained(OUT); tok.save_pretrained(OUT); print("saved", OUT)
