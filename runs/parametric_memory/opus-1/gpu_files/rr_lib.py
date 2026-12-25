"""Cross-encoder reranker: pair formatting, model with scalar head."""
import os, math
import torch, torch.nn as nn, torch.nn.functional as F
from be_lib import BASE, LORA_TARGETS, trunc, _pad


def relation(g, n, I, pos):
    gf = g.get("file", "?"); cf = I[n]["file"] if n in I else "?"
    if cf == gf:
        gp = pos.get(g["name"]); cp = pos.get(n)
        if gp is not None and cp is not None and cp < gp: return f"same file, {gp - cp} declarations before the goal"
        return "same file, not before the goal"
    if os.path.dirname(cf) == os.path.dirname(gf): return "same directory"
    return "different directory"


def ptext(g, n, I, pos, npop):
    x = I.get(n, {"stmt": n, "file": "?"})
    return (f"Goal (file {g.get('file', '?')}):\n{g['name']}\n{trunc(g['stmt'], 600)}\n\n"
            f"Candidate (file {x['file']}; {relation(g, n, I, pos)}; used in {npop} known proofs):\n{n}\n{trunc(x['stmt'], 500)}\n\n"
            f"Is the candidate used in the proof of the goal?")


def ptok(tok, texts, max_len=640):
    return [[tok.bos_token_id] + tok(t, add_special_tokens=False).input_ids[: max_len - 2] + [tok.eos_token_id] for t in texts]


class Reranker(nn.Module):
    def __init__(self, base=BASE, r=16, train=True, adapter=None, device="cuda"):
        super().__init__()
        from transformers import AutoModel, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(base)
        m = AutoModel.from_pretrained(base, dtype=torch.bfloat16, attn_implementation="sdpa").to(device); m.config.use_cache = False
        if train:
            from peft import LoraConfig, get_peft_model
            m.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
            m = get_peft_model(m, LoraConfig(r=r, lora_alpha=2 * r, target_modules=LORA_TARGETS, lora_dropout=0.0))
        elif adapter is not None:
            from peft import PeftModel
            m = PeftModel.from_pretrained(m, adapter).merge_and_unload()
        self.m = m; self.head = nn.Linear(m.config.hidden_size, 1).to(device).float()
        nn.init.normal_(self.head.weight, std=0.02); nn.init.zeros_(self.head.bias)
        self.pad = self.tok.pad_token_id if self.tok.pad_token_id is not None else self.tok.eos_token_id
        self.device = device

    def forward(self, seqs):
        ids, am = _pad(seqs, self.pad, self.device)
        h = self.m(input_ids=ids, attention_mask=am).last_hidden_state
        last = h[torch.arange(h.shape[0], device=self.device), am.sum(1) - 1].float()
        return self.head(last).squeeze(-1)

    @torch.no_grad()
    def score(self, seqs, tok_budget=24000):
        self.eval(); order = sorted(range(len(seqs)), key=lambda i: len(seqs[i])); out = torch.zeros(len(seqs))
        b = 0
        while b < len(order):
            n = 1
            while b + n < len(order) and (n + 1) * len(seqs[order[b + n]]) <= tok_budget and n < 128: n += 1
            idx = order[b: b + n]; out[idx] = self.forward([seqs[i] for i in idx]).float().cpu(); b += n
        return out
