"""GPU forward passes for the Step 4 agent (each call = 1 forward pass from the budget).
  gen  MODEL MAX_TOKENS IN.json OUT.json   IN: [{"prompt": str, "answer": str (optional)}] (<= 512)
  read MODEL LAYERS IN.json OUT.npz        IN: [str] (<= 1024); LAYERS like 0,8,15,19,23 ; saves residual stream per token (<= 2048 tok)
"""
import json, sys
import numpy as np


def model_path(name):
    return "Qwen/Qwen3.5-0.8B" if name == "base" else f"/home/USER/wsp/edits/{name}"


def gen(model, max_tokens, inp, out):
    from vllm import LLM, SamplingParams
    from math_verify import parse, verify
    items = json.load(open(inp)); assert len(items) <= 512, "<= 512 prompts per forward pass"
    llm = LLM(model_path(model), max_model_len=int(max_tokens) + 2048, gpu_memory_utilization=0.35, seed=0)
    tok = llm.get_tokenizer()
    prompts = [tok.apply_chat_template([{"role": "user", "content": it["prompt"]}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for it in items]
    sp = SamplingParams(temperature=0, max_tokens=int(max_tokens))
    res = []
    for it, o in zip(items, llm.generate(prompts, sp)):
        c = o.outputs[0]; r = {"text": c.text, "finish": c.finish_reason, "tokens": len(c.token_ids)}
        if it.get("answer") is not None:
            import re
            nums = re.findall(r"-?\d+", c.text); r["pred"] = int(nums[-1]) if nums else None
            r["correct"] = r["pred"] == int(it["answer"])
        res.append(r)
    json.dump(res, open(out, "w"))
    n = len(res); s = {"n": n, "hit_limit": sum(r["finish"] == "length" for r in res) / n, "mean_tokens": sum(r["tokens"] for r in res) / n}
    if any("correct" in r for r in res): s["accuracy"] = sum(r.get("correct", False) for r in res) / n
    print(json.dumps({"saved": out, **s}))


def read(model, layers, inp, out):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    texts = json.load(open(inp)); assert len(texts) <= 1024, "<= 1024 texts per forward pass"
    layers = [int(x) for x in layers.split(",")]
    tok = AutoTokenizer.from_pretrained(model_path(model))
    m = AutoModelForCausalLM.from_pretrained(model_path(model), dtype=torch.bfloat16).cuda().eval()
    store = {f"L{l}": [] for l in layers}; lens = []
    with torch.no_grad():
        for t in texts:
            ids = tok(t, return_tensors="pt", truncation=True, max_length=2048).input_ids.cuda()
            hs = m(ids, output_hidden_states=True).hidden_states  # hs[0]=embeddings, hs[l+1]=after layer l
            for l in layers: store[f"L{l}"].append(hs[l + 1][0].float().cpu().numpy().astype(np.float16))
            lens.append(ids.shape[1])
    np.savez(out, lens=np.array(lens), **{k: np.concatenate(v) for k, v in store.items()})
    print(json.dumps({"saved": out, "texts": len(texts), "tokens": int(sum(lens)), "layers": layers,
                      "note": "arrays are concatenated over texts; split with np.cumsum(lens)"}))


if __name__ == "__main__":
    {"gen": gen, "read": read}[sys.argv[1]](*sys.argv[2:])
