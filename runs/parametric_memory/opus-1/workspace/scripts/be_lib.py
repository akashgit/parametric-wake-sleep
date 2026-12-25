"""Bi-encoder library: formatting, model loading, encoding. Shared by training and predict.py."""
import os, math, random, json, time, collections
import numpy as np
import torch, torch.nn.functional as F

BASE = os.path.expanduser("~/wsp/pc/models/DeepSeek-Prover-V2-7B")
LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def trunc(s, n=640):
    return s if len(s) <= n else s[: n // 3] + " … " + s[-(2 * n // 3):]


def qtext(g):
    return f"Goal (file {g.get('file', '?')}):\n{g['name']}\n{trunc(g['stmt'])}"


def dtext(n, x):
    return f"Lemma (file {x.get('file', '?')}):\n{n}\n{trunc(x.get('stmt', n))}"


def tokenize(tok, texts, max_len=384):
    out = []
    for t in texts:
        ids = tok(t, add_special_tokens=False).input_ids[: max_len - 2]
        out.append([tok.bos_token_id] + ids + [tok.eos_token_id])
    return out


def load_model(base=BASE, adapter=None, train_cfg=None, device="cuda"):
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModel.from_pretrained(base, dtype=torch.bfloat16, attn_implementation="sdpa").to(device)
    model.config.use_cache = False
    if train_cfg is not None:
        from peft import LoraConfig, get_peft_model
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model = get_peft_model(model, LoraConfig(r=train_cfg["r"], lora_alpha=train_cfg["alpha"], target_modules=LORA_TARGETS, lora_dropout=0.0))
        model.print_trainable_parameters()
    elif adapter is not None:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter); model = model.merge_and_unload()
    return tok, model


def _pad(seqs, pad_id, device):
    L = max(len(s) for s in seqs)
    ids = torch.full((len(seqs), L), pad_id, dtype=torch.long); am = torch.zeros((len(seqs), L), dtype=torch.long)
    for i, s in enumerate(seqs): ids[i, : len(s)] = torch.tensor(s); am[i, : len(s)] = 1
    return ids.to(device), am.to(device)


def embed_ids(model, seqs, pad_id, device="cuda"):
    ids, am = _pad(seqs, pad_id, device)
    h = model(input_ids=ids, attention_mask=am).last_hidden_state
    last = am.sum(1) - 1
    e = h[torch.arange(h.shape[0], device=device), last].float()
    return F.normalize(e, dim=-1)


def embed_train(model, seqs, pad_id, mb=48, device="cuda"):
    """With grad; micro-batches sorted by length to reduce padding; returns embeddings in original order."""
    order = sorted(range(len(seqs)), key=lambda i: len(seqs[i])); outs = [None] * len(seqs)
    for b in range(0, len(order), mb):
        idx = order[b: b + mb]; e = embed_ids(model, [seqs[i] for i in idx], pad_id, device)
        for k, i in enumerate(idx): outs[i] = e[k]
    return torch.stack(outs)


@torch.no_grad()
def embed_all(model, seqs, pad_id, tok_budget=24000, device="cuda"):
    model.eval(); order = sorted(range(len(seqs)), key=lambda i: len(seqs[i])); out = torch.zeros((len(seqs), model.config.hidden_size), dtype=torch.float16, device=device)
    b = 0
    while b < len(order):
        L = len(seqs[order[min(len(order) - 1, b)]]); n = 1
        while b + n < len(order) and (n + 1) * len(seqs[order[b + n]]) <= tok_budget and n < 256: n += 1
        idx = order[b: b + n]; out[idx] = embed_ids(model, [seqs[i] for i in idx], pad_id, device).half(); b += n
    return out
