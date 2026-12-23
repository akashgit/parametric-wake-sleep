"""Protection data: GSM8K *train* prompts, responses from the ORIGINAL model (no document). Used only as a KL anchor
(student must keep the original model's token distributions on general prompts). Also prints module names."""
import os, sys, json
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from myeval import GSM_SUF
def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    from datasets import load_dataset
    M = "Qwen/Qwen3.5-0.8B"; tok = AutoTokenizer.from_pretrained(M)
    ds = load_dataset("openai/gsm8k", "main", split="train")
    users = [ds[i]["question"] + GSM_SUF for i in range(1500)]
    llm = LLM(M, gpu_memory_utilization=0.6, max_model_len=4096, seed=0)
    chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    outs = llm.generate([chat(u) for u in users], SamplingParams(temperature=0, max_tokens=768), use_tqdm=False)
    G = [{"user": u, "resp": o.outputs[0].text.strip()} for u, o in zip(users, outs) if o.outputs[0].finish_reason == "stop"]
    json.dump(G, open("gsm_base_traces.json", "w")); print("gsm traces", len(G))
    import collections
    print(collections.Counter(len(tok(g["resp"]).input_ids) // 100 * 100 for g in G))
if __name__ == "__main__":
    main()
    import torch
    from transformers import AutoModelForCausalLM
    m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.bfloat16)
    print(type(m))
    for n, p in m.named_parameters():
        if ".layers.0." in n or ".layers.3." in n or "layers" not in n: print(n, tuple(p.shape))
    print(m.config.tie_word_embeddings if hasattr(m.config, "tie_word_embeddings") else "?")
