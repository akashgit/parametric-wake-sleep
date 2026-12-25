"""C-sleep v2: Opus's sleep recipe (runs/facts_combo/opus-1/workspace/scripts/{sleep_grad,proj}.py, = `final_combined`) ported
to a Lean prover. Single GPU.

  sleep  : MLP-only LoRA (r64, a128) trained with CE on the verified wake targets + token-level KL to the base model on general-Lean
           traces; LoRA input matrices projected off the dominant subspace of general-trace MLP inputs (null_frac 0.75) after
           every step. Merged -> OUT/grad.
  clean  : closed-form interference removal on the merged update, per MLP matrix: dW' = dW Sf (Sf + lam Sg)^-1
           (Sf / Sg = second moments of the matrix's inputs, measured in the slept model, on wake contexts / general traces). -> OUT/comb

    python csleep_train.py sleep BASE WAKE.jsonl GENERAL.jsonl OUT [--init DIR] [--epochs 3] [--bs 8] [--lr 2e-4]
    python csleep_train.py clean BASE WAKE.jsonl GENERAL.jsonl OUT [--src OUT/grad] [--lam 0.3]
`--init` lets sleep start from a previous cycle's cleaned model (fine-tune, clean up, fine-tune, clean up ...).
"""
import json, math, os, random, sys, time
import torch, torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

MLP = ["gate_proj", "up_proj"] if "--mlp-in-only" in sys.argv else ["gate_proj", "up_proj", "down_proj"]  # --mlp-in-only: 32B adaptation (down_proj stats too large)
STATM = ("gate_proj",) if "--mlp-in-only" in sys.argv else ("gate_proj", "down_proj")


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def chat(tok, u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)


def load_data(wake, general):
    W = [json.loads(l) for l in open(wake)]; W = [w for w in W if w["alts"]]
    G = [json.loads(l) for l in open(general)]
    return W, G


@torch.no_grad()
def stats(model, tok, texts, names, max_len=6000):
    S = {n: 0 for n in names}; cnt = [0]; cur = {}; hooks = []; mods = dict(model.named_modules())
    def mk(n):
        def f(m, i, o):
            x = i[0][0].float(); S[n] = S[n] + x.T @ x
        return f
    for n in names: hooks.append(mods[n].register_forward_hook(mk(n)))
    for t in texts:
        ids = tok(t, add_special_tokens=False).input_ids[-max_len:]; cnt[0] += len(ids)
        model.model(input_ids=torch.tensor([ids]).to(model.device))
    for h in hooks: h.remove()
    return {n: v / cnt[0] for n, v in S.items()}, cnt[0]


def sleep(base, wake, general, out):
    from peft import LoraConfig, get_peft_model
    epochs, bs, lr, null_frac, seed = arg("--epochs", 3), arg("--bs", 8), arg("--lr", 2e-4), arg("--null", 0.75), arg("--seed", 0)
    init = arg("--init", base); rng = random.Random(seed); torch.manual_seed(seed); t0 = time.time()
    tok = AutoTokenizer.from_pretrained(base); W, G = load_data(wake, general)
    model = (AutoModelForCausalLM.from_pretrained(init, dtype=torch.bfloat16, device_map="auto") if "--mp" in sys.argv else AutoModelForCausalLM.from_pretrained(init, dtype=torch.bfloat16).cuda())
    model.gradient_checkpointing_enable(); model.enable_input_require_grads()
    nl = model.config.num_hidden_layers
    names = [f"model.layers.{l}.mlp.{m}" for l in range(nl) for m in STATM]
    # null-space protection (generic mode, as in g2): drop the top null_frac share of general-input directions from LoRA A
    PROJ = {}
    if null_frac:
        model.eval(); Sg, _ = stats(model, tok, [chat(tok, g["user"]) + g["resp"] for g in G[:200]], names); model.train()
        for n, C in Sg.items():
            ev, U = torch.linalg.eigh(C.double()); d = C.shape[0]; kk = int(null_frac * d)
            P = (torch.eye(d, device=C.device, dtype=torch.float64) - U[:, -kk:] @ U[:, -kk:].T).float()
            PROJ[n] = P
            if n.endswith("gate_proj"): PROJ[n[:-len("gate_proj")] + "up_proj"] = P
            if ".0.mlp" in n or f".{nl // 2}.mlp" in n: print(f"null-space {n}: kept {d - kk} dims, general energy kept {float(ev[:d - kk].sum() / ev.sum()):.4f}", flush=True)
        del Sg
    model = get_peft_model(model, LoraConfig(r=64, lora_alpha=128, target_modules=MLP, lora_dropout=0.0))
    params = [p for p in model.parameters() if p.requires_grad]; lp = []
    for name, mod in model.named_modules():
        if hasattr(mod, "lora_A") and "default" in getattr(mod, "lora_A", {}):
            key = name.replace("base_model.model.", "", 1)
            if key in PROJ: lp.append((mod.lora_A["default"].weight, PROJ[key]))
    def project():
        with torch.no_grad():
            for Wt, P in lp: Wt.copy_((Wt.float() @ P).to(Wt.dtype))
    project()
    print(f"wake examples {len(W)} (alts {sum(len(w['alts']) for w in W)}), general traces {len(G)}, projected LoRA modules {len(lp)}", flush=True)
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
    n_per_epoch = len(W) + min(len(W), arg("--nkl", 10 ** 9)); steps = epochs * n_per_epoch // bs
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 10) * 0.5 * (1 + math.cos(math.pi * min(s, steps) / steps)))
    eos = tok.eos_token
    def enc_ce(w):
        p = tok(chat(tok, w["user"]), add_special_tokens=False).input_ids; r = tok(rng.choice(w["alts"]) + eos, add_special_tokens=False).input_ids
        return p, r
    def enc_kl(g):
        p = tok(chat(tok, g["user"]), add_special_tokens=False).input_ids; r = tok(g["resp"], add_special_tokens=False).input_ids[:2048]
        return p, r
    step = 0; model.train()
    for ep in range(epochs):
        items = [("ce", w) for w in W] + [("kl", G[rng.randrange(len(G))]) for _ in range(min(len(W), arg("--nkl", 10 ** 9)))]; rng.shuffle(items)
        for b in range(0, len(items) - bs + 1, bs):
            opt.zero_grad(); tce = tkl = 0.0; nce = nkl = 0
            seqs = [(k, *(enc_ce(x) if k == "ce" else enc_kl(x))) for k, x in items[b:b + bs]]
            n_ce_tok = sum(len(r) for k, p, r in seqs if k == "ce"); n_kl_tok = sum(len(r) for k, p, r in seqs if k == "kl")
            for k, p, r in seqs:
                ids = torch.tensor([(p + r)[-6144:]]).to(model.device); L = ids.shape[1]; nr = min(len(r), L - 1)
                if k == "ce":
                    lab = ids.clone(); lab[:, : L - nr] = -100
                    logits = model(input_ids=ids).logits[0, :-1].float(); loss = F.cross_entropy(logits, lab[0, 1:].to(logits.device), ignore_index=-100, reduction="sum") / max(1, n_ce_tok)
                    tce += loss.item()
                else:
                    with torch.no_grad(), model.disable_adapter():
                        bl = model(input_ids=ids).logits[0, L - nr - 1: L - 1].float()
                    sl = model(input_ids=ids).logits[0, L - nr - 1: L - 1].float()
                    loss = F.kl_div(F.log_softmax(sl, -1), F.log_softmax(bl, -1), log_target=True, reduction="sum") / max(1, n_kl_tok)
                    tkl += loss.item()
                loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); project(); step += 1
            if step % 10 == 0: print(f"ep {ep} step {step}/{steps} ce {tce:.4f} kl {tkl:.4f} t {time.time() - t0:.0f}s", flush=True)
    model = model.merge_and_unload(); os.makedirs(out, exist_ok=True)
    model.save_pretrained(f"{out}/grad"); tok.save_pretrained(f"{out}/grad"); print("saved", f"{out}/grad", flush=True)


@torch.no_grad()
def clean(base, wake, general, out):
    src, lam, init = arg("--src", f"{out}/grad"), arg("--lam", 0.3), arg("--init", base)
    tok = AutoTokenizer.from_pretrained(base); W, Gtr = load_data(wake, general)
    G = (AutoModelForCausalLM.from_pretrained(src, dtype=torch.bfloat16, device_map="auto") if "--mp" in sys.argv else AutoModelForCausalLM.from_pretrained(src, dtype=torch.bfloat16).cuda()).eval()
    B = AutoModelForCausalLM.from_pretrained(init, dtype=torch.bfloat16)   # reference = this cycle's starting model
    bw = {n: p.detach() for n, p in B.named_parameters()}; nl = G.config.num_hidden_layers
    names = [f"model.layers.{l}.mlp.{m}" for l in range(nl) for m in STATM]
    fact = [chat(tok, w["user"]) + a for w in W for a in w["alts"]]
    gen = [chat(tok, g["user"]) + g["resp"] for g in Gtr]
    Sf, nf = stats(G, tok, fact, names); Sg, ng = stats(G, tok, gen, names); print(f"stats: wake tokens {nf}, general tokens {ng}", flush=True)
    gp = dict(G.named_parameters()); rep = []
    for l in range(nl):
        for m, sn in [x for x in (("gate_proj", "gate_proj"), ("up_proj", "gate_proj"), ("down_proj", "down_proj")) if x[0] in MLP]:
            n = f"model.layers.{l}.mlp.{m}.weight"; key = f"model.layers.{l}.mlp.{sn}"
            dev = gp[n].device; W0 = bw[n].to(dev).float(); dW = gp[n].float() - W0; Sfk, Sgk = Sf[key].to(dev), Sg[key].to(dev)
            if dW.norm() < 1e-8: continue
            A = Sfk + lam * Sgk; A = A + 1e-6 * torch.trace(A) / A.shape[0] * torch.eye(A.shape[0], device=dev)
            dWp = torch.linalg.solve(A.double(), (Sfk.double() @ dW.double().T)).T.float()
            eg = lambda X: float(torch.einsum("oi,ij,oj->", X, Sgk, X)); ef = lambda X: float(torch.einsum("oi,ij,oj->", X, Sfk, X))
            rep.append((eg(dWp) / max(eg(dW), 1e-12), ef(dWp) / max(ef(dW), 1e-12)))
            gp[n].data.copy_((W0 + dWp).to(torch.bfloat16))
    print(f"lam {lam}: general-input energy of update kept {sum(r[0] for r in rep) / len(rep):.3f}, wake-input energy kept {sum(r[1] for r in rep) / len(rep):.3f}", flush=True)
    G.save_pretrained(f"{out}/comb"); tok.save_pretrained(f"{out}/comb"); print("saved", f"{out}/comb", flush=True)


if __name__ == "__main__":
    {"sleep": sleep, "clean": clean}[sys.argv[1]](*sys.argv[2:6])
