"""E0 RL arms (paper Sec. E0, arms C and D): a short on-policy LoRA trainer with Lean's 0/1 reward, one GPU per run.
Generation: vLLM in-process (LoRA hot-swapped every step); training: HF + PEFT on the same GPU; reward: local Lean (`lake env lean`
in /scratch/lean/grh), every candidate batch-compiled with `#print axioms` per candidate (pass = no error, no sorry warning, axioms
line present with standard axioms only).
  C  GRPO: groups of G=16, group-normalised advantages, groups with no success dropped, unlikeliness bonus (He et al. 2025): correct
     samples ranked by sequence likelihood, the most likely gets reward 1 - beta_rank (G_c - 1)/G_c, the least likely 1 (beta_rank 0.25);
     KL penalty to the base (k3 estimator, beta_kl 0.02).
  D  PKPO (Walder & Karkhanis 2025), binary rewards: s_i = k/n if correct, (k/n) rho(n-1, c, k-1) if not (rho = unbiased pass@k),
     minus the leave-one-out baseline (k/n) rho(n-1, c - r_i, k); k annealed linearly 1 -> 8 over the run; same KL penalty.
One gradient step per generation batch (on-policy: ratio 1). Stops when the GPU-hour cap is reached; saves OUT/final.
Every verified rollout is logged (in-loop yield): OUT/rollouts.jsonl; per-step stats: OUT/steps.jsonl.
    python e0_rl.py TASK.json OUT --arm C|D --lr 2e-5 --gpu-hours 0.5 [--prompts-per-step 8] [--g 16] [--lean-par 4] [--seed 0]
TASK.json: {"tid", "fold", "lemmas": [{"name", "stmt", "ctx", "prompt", "kind": "train"|"open"}]}"""
import json, math, os, random, re, subprocess, sys, tempfile, time, concurrent.futures as cf
os.environ.setdefault("VLLM_ALLOW_RUNTIME_LORA_UPDATING", "True")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d

TASK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ARM, LR, HOURS, PPS, G = arg("--arm", "C"), arg("--lr", 2e-5), arg("--gpu-hours", 0.5), arg("--prompts-per-step", 8), arg("--g", 16)
LEANPAR, SEED, BASE = arg("--lean-par", 4), arg("--seed", 0), arg("--base", "/scratch/bp/models/DeepSeek-Prover-V2-7B")
BETA_RANK, BETA_KL, MAXLEN, MAXGEN, KMAX, MB = 0.25, 0.02, 4096, 2048, 8, 4
LEAN_ROOT, LEAN_MEM, LEAN_J = "/scratch/lean/grh", int(os.environ.get("LEAN_MEM", 16000)), int(os.environ.get("LEAN_THREADS", 2))
BANNED = re.compile(r"\b(sorry|admit|native_decide|implemented_by|extern|ofReduceBool)\b|^\s*axiom\b", re.M)
STD = {"propext", "Classical.choice", "Quot.sound"}
task = json.load(open(TASK)); LEM = task["lemmas"]; rng = random.Random(SEED); torch.manual_seed(SEED)
T0 = time.time()


def strip_comments(s): return re.sub(r"--[^\n]*", "", re.sub(r"/-.*?-/", "", s, flags=re.S))


def extract(out, name):
    """the proof of `name` from the last ```lean4 block (statement up to the first top-level ':=' after the name)."""
    cbs = re.findall(r"```lean4?\n(.*?)```", out, re.S)
    if not cbs: return None
    b = cbs[-1]; m = re.search(r"(?:theorem|lemma)\s+" + re.escape(name) + r"(?![\w'.])", b)
    if not m: return None
    s = b[m.end():]; depth = 0; i = 0; pend = 0
    while i < len(s):
        c = s[i]
        if c in "([{⟨": depth += 1
        elif c in ")]}⟩": depth -= 1
        elif s.startswith("--", i):
            j = s.find("\n", i); i = len(s) if j < 0 else j; continue
        elif depth == 0 and re.match(r"(?<![\w.'])(?:let|have|letI|haveI)\s", s[i:i + 7]) and (i == 0 or not (s[i - 1].isalnum() or s[i - 1] in "_.'")): pend += 1
        elif depth == 0 and s.startswith(":=", i):
            if pend: pend -= 1
            else:
                p = s[i + 2:]
                nxt = re.search(r"\n(?=(?:theorem|lemma|example|def|end|namespace|section)\b)", p)
                return p[:nxt.start()] if nxt else p
        i += 1
    return None


def lean(src, timeout=900):
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp", delete=False) as f: f.write(src); fn = f.name
    try:
        r = subprocess.run(f"cd {LEAN_ROOT} && timeout -s KILL {timeout} lake env lean -M {LEAN_MEM} -j {LEAN_J} {fn}", shell=True,
                           capture_output=True, text=True, timeout=timeout + 60, env=dict(os.environ, PATH=os.path.expanduser("~/.elan/bin") + ":" + os.environ["PATH"]))
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return 137, "excessive time"
    finally:
        for x in (fn, fn + ".memkill"):
            if os.path.exists(x): os.remove(x)


def check(name, stmt, ctx, proofs, batch=16):
    res = {}; idx = [i for i, p in enumerate(proofs) if p is not None and not BANNED.search(strip_comments(p))]
    head = ctx + "\n\n"; first = head.count("\n") + 1
    def run(ids):
        src, ranges, line = head, [], first
        for i in ids:
            nm = f"{name}_e0r{i}"; st = re.sub(r"((?:theorem|lemma)\s+)" + re.escape(name) + r"(?![\w'.])", r"\g<1>" + nm, stmt, count=1)
            blk = st + " :=" + proofs[i].rstrip() + "\n\n"; ranges.append((i, nm, line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        src += "".join(f"#print axioms {nm}\n" for _, nm, _, _ in ranges)
        rc, out = lean(src)
        errs = [int(m.group(1)) for m in re.finditer(r":(\d+):\d+: error", out)]
        if rc != 0 and not errs: return None
        sw = [int(m.group(1)) for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out)]
        ax = {n_.split(".")[-1]: {a.strip() for a in (a_ or "").split(",") if a.strip()}
              for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out)}
        return {i: (not any(a <= l <= b for l in errs) and not any(a <= l <= b for l in sw) and nm in ax and not (ax[nm] - STD), nm in ax)
                for i, nm, a, b in ranges}
    def split(ids):
        r = run(ids)
        if r is None:
            if len(ids) == 1: return {ids[0]: False}
            h = len(ids) // 2; return {**split(ids[:h]), **split(ids[h:])}
        out = {i: v[0] for i, v in r.items()}
        miss = [i for i, v in r.items() if not v[1]]
        if miss and len(ids) > 1:
            h = max(1, len(miss) // 2) if len(miss) == len(ids) else len(miss)
            for part in ([miss[:h], miss[h:]] if h < len(miss) else [miss]):
                if part: out.update(split(part))
        return out
    groups = [idx[k:k + batch] for k in range(0, len(idx), batch)]
    with cf.ThreadPoolExecutor(max(1, min(LEANPAR, len(groups)))) as ex:
        for r in ex.map(split, groups): res.update(r)
    return [bool(res.get(i, False)) for i in range(len(proofs))]


def rho(n, c, k):
    if k <= 0: return 0.0
    if n - c < k: return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def advantages(rew, lps):
    """rew: 0/1 per sample of one group; lps: sequence log-likelihoods. -> advantages (None = group dropped)."""
    n, c = len(rew), sum(rew)
    if c == 0 or c == n: return None
    if ARM == "C":
        cor = sorted([i for i in range(n) if rew[i]], key=lambda i: -lps[i])     # most likely first
        r = [0.0] * n
        for q, i in enumerate(cor): r[i] = 1.0 - BETA_RANK * (len(cor) - 1 - q) / len(cor)
        mu = sum(r) / n; sd = (sum((x - mu) ** 2 for x in r) / n) ** 0.5
        return [(x - mu) / (sd + 1e-4) for x in r]
    k = max(1, min(KMAX, 1 + int((KMAX - 1) * min(1.0, (time.time() - T0) / (HOURS * 3600)))))
    s = [(k / n) if rew[i] else (k / n) * (rho(n - 1, c, k - 1) if k > 1 else 0.0) for i in range(n)]
    b = [(k / n) * rho(n - 1, c - rew[i], k) for i in range(n)]
    return [(si - bi) * n / k for si, bi in zip(s, b)]       # rescaled so that k = 1 gives the RLOO advantage scale


# ---------------------------------------------------------------- models
from vllm import LLM, SamplingParams
from vllm.lora.request import LoRARequest
llm = LLM(model=BASE, enable_lora=True, max_lora_rank=16, max_loras=2, gpu_memory_utilization=0.38, max_model_len=MAXLEN + MAXGEN,
          enable_prefix_caching=True, seed=SEED)
tok = AutoTokenizer.from_pretrained(BASE)
if tok.pad_token_id is None: tok.pad_token = tok.eos_token
model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16).cuda()
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
pm = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.0, task_type="CAUSAL_LM",
                                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
opt = torch.optim.AdamW([p for p in pm.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)


def chat(p): return tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True)


def seq_logp(batch_ids, rlen):
    """per-token log-probs of the last rlen[j] tokens of each sequence. Left padding + logits_to_keep: only the response positions'
    logits are materialised (full-vocabulary logits over 6k-token prompts do not fit next to vLLM)."""
    L = max(len(i) for i in batch_ids); K = max(rlen) + 1
    ids = torch.tensor([[tok.pad_token_id] * (L - len(i)) + i for i in batch_ids]).cuda()
    att = torch.tensor([[0] * (L - len(i)) + [1] * len(i) for i in batch_ids]).cuda()
    pos = (att.cumsum(1) - 1).clamp(min=0)
    logits = pm(input_ids=ids, attention_mask=att, position_ids=pos, logits_to_keep=K).logits[:, :-1].float()
    lp = torch.log_softmax(logits, -1).gather(-1, ids[:, L - K + 1:].unsqueeze(-1)).squeeze(-1)
    mask = torch.zeros_like(lp)
    for j, r in enumerate(rlen): mask[j, (K - 1) - r:] = 1
    return lp, mask


def update(samples):
    """samples: [(prompt_ids, resp_ids, adv)]: one gradient step over all, in micro-batches."""
    pm.train(); opt.zero_grad(); tot = 0.0; ntok = sum(len(r) for _, r, _ in samples); kl_sum = 0.0
    for b in range(0, len(samples), MB):
        mb = samples[b:b + MB]; ids = [(p + r)[-(MAXLEN + MAXGEN):] for p, r, _ in mb]; rlen = [min(len(r), len(i) - 1) for i, (_, r, _) in zip(ids, mb)]
        lp, mask = seq_logp(ids, rlen)
        with torch.no_grad(), pm.disable_adapter(): ref, _ = seq_logp(ids, rlen)
        adv = torch.tensor([a for _, _, a in mb], device=lp.device).unsqueeze(1)
        d = ref - lp; kl = torch.exp(d) - d - 1
        loss = ((-adv * lp + BETA_KL * kl) * mask).sum() / max(1, len(samples)) / max(1.0, ntok / len(samples))
        loss.backward(); tot += loss.item(); kl_sum += (kl * mask).sum().item()
    torch.nn.utils.clip_grad_norm_(pm.parameters(), 1.0); opt.step(); opt.zero_grad()
    return tot, kl_sum / max(1, ntok)


# ---------------------------------------------------------------- loop
order = []; step = 0; lora = None; seen_ok = set()
sp = SamplingParams(n=G, temperature=1.0, top_p=0.95, max_tokens=MAXGEN, logprobs=0, seed=None)
while time.time() - T0 < HOURS * 3600:
    if len(order) < PPS: L_ = LEM[:]; rng.shuffle(L_); order += L_
    batch, order = order[:PPS], order[PPS:]
    t1 = time.time()
    outs = llm.generate([chat(x["prompt"]) for x in batch], sp, lora_request=lora, use_tqdm=False)
    t2 = time.time()
    groups = []
    def judge(j):
        x = batch[j]; o = outs[j]; texts = [c.text for c in o.outputs]
        proofs = [extract(t, x["name"]) for t in texts]
        dist = sorted({p.strip() for p in proofs if p}); okd = check(x["name"], x["stmt"], x["ctx"], dist) if dist else []
        good = {d for d, ok in zip(dist, okd) if ok}
        rew = [int(bool(p) and p.strip() in good) for p in proofs]
        lps = [c.cumulative_logprob or 0.0 for c in o.outputs]
        return j, rew, lps, good
    with cf.ThreadPoolExecutor(len(batch)) as ex: J = list(ex.map(judge, range(len(batch))))
    t3 = time.time(); samples = []; stats = []
    for j, rew, lps, good in J:
        x = batch[j]; o = outs[j]
        for g_ in good:
            if (x["name"], g_) not in seen_ok:
                seen_ok.add((x["name"], g_))
                with open(f"{OUT}/rollouts.jsonl", "a") as f: f.write(json.dumps(dict(tid=task["tid"], fold=task["fold"], lemma=x["name"], kind=x["kind"], step=step, proof=g_)) + "\n")
        adv = advantages(rew, lps)
        stats.append(dict(lemma=x["name"][-30:], kind=x["kind"], c=sum(rew), kept=adv is not None))
        if adv is None: continue
        pids = tok(chat(x["prompt"]), add_special_tokens=False)["input_ids"]
        for c, a in zip(o.outputs, adv):
            if abs(a) > 1e-9: samples.append((pids, list(c.token_ids), a))
    loss = kl = 0.0
    if samples:
        loss, kl = update(samples)
        pm.save_pretrained(f"{OUT}/cur_{step % 2}")
        lora = LoRARequest(f"s{step}", step + 1, f"{OUT}/cur_{step % 2}")
    t4 = time.time()
    rec = dict(step=step, secs=round(t4 - T0), gen=round(t2 - t1, 1), lean=round(t3 - t2, 1), train=round(t4 - t3, 1), samples=len(samples),
               loss=round(loss, 5), kl=round(kl, 6), groups=stats, open_ok=sum(s["c"] > 0 for s in stats if s["kind"] == "open"))
    with open(f"{OUT}/steps.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
    print(f"step {step} t={rec['secs']}s gen {rec['gen']} lean {rec['lean']} train {rec['train']} samples {len(samples)} "
          f"succ {[s['c'] for s in stats]} kl {kl:.4f}", flush=True)
    step += 1
pm.save_pretrained(f"{OUT}/final")
json.dump(dict(steps=step, gpu_secs=round(time.time() - T0), arm=ARM, lr=LR, hours=HOURS, verified_rollouts=len(seen_ok)), open(f"{OUT}/done.json", "w"))
print("E0 RL DONE", step, "steps", flush=True)
