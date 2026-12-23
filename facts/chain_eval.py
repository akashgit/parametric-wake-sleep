"""Chained wake-sleep probe: is slept knowledge usable as a building block for new in-context definitions?
Define  a ◇ b = (a ⊛ b) + 10  in context, with or without ⊛'s own definition.   python chain_eval.py OUT.json MODEL...
Conditions: both  = DEF(⊛) + DEF(◇) in context   (everything awake)
            top   = DEF(◇) only                   (⊛ must come from the weights)
            none  = no definitions"""
import json, sys, random
D1 = "Definition: for numbers a and b, a ⊛ b = 2a + b.\n"
D2 = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
T = ["What is {a} ◇ {b}? Reply with only the number.", "Compute {a} ◇ {b}. Give just the final number.", "{a} ◇ {b} = ? Answer with a single integer."]
def last_int(s):
    import re; m = re.findall(r"-?\d+", s.replace(",", "")); return int(m[-1]) if m else None
def main():
    out, models = sys.argv[1], sys.argv[2:]
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    rng = random.Random(7); P = [(rng.randrange(10, 100), rng.randrange(10, 100)) for _ in range(150)]
    res = {}
    for M in models:
        tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B"); llm = LLM(M, gpu_memory_utilization=0.25, max_model_len=2048, seed=0)
        for cond, pre in [("both", D1 + D2), ("top", D2), ("none", "")]:
            items = [(pre + T[i % 3].format(a=a, b=b), 2 * a + b + 10) for i, (a, b) in enumerate(P)]
            pr = [tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for q, _ in items]
            o = llm.generate(pr, SamplingParams(temperature=0, max_tokens=256))
            acc = sum(last_int(x.outputs[0].text) == y for x, (_, y) in zip(o, items)) / len(items)
            res[f"{M}|{cond}"] = acc; print(M, cond, round(acc, 3), "| e.g.", repr(o[0].outputs[0].text[:120]), flush=True)
        del llm; import gc, torch; gc.collect(); torch.cuda.empty_cache()
    json.dump(res, open(out, "w"), indent=1)
if __name__ == "__main__": main()
