"""GSM8K retention under a second prompt format (the scorer's CoT suffix, 'Answer: ...' line) for base vs final_model."""
import os, sys, json, re
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from eval_facts import SUF
from myeval import gsm_load, gsm_ok
def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    G = gsm_load(1319)
    for m in sys.argv[1:]:
        tok = AutoTokenizer.from_pretrained(m)
        llm = LLM(m, gpu_memory_utilization=0.4, max_model_len=4096, seed=0)
        chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        outs = llm.generate([chat(g["q"] + SUF["cot"]) for g in G], SamplingParams(temperature=0, max_tokens=1024), use_tqdm=False)
        ok = []
        for g, o in zip(G, outs):
            t = o.outputs[0].text; a = re.findall(r"Answer:\s*(.*)", t); s = (a[-1] if a else t).replace(",", "").replace("$", "")
            n = re.findall(r"-?\d+\.?\d*", s); ok.append(gsm_ok(n[-1] if n else "", g["a"]))
        print("GSM8K (Answer: format)", m, round(sum(ok) / len(ok), 4), flush=True)
        del llm
        import gc, torch; gc.collect(); torch.cuda.empty_cache()
if __name__ == "__main__":
    main()
