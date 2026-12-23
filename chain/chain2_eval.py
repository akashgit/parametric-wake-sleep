"""Level-2 chain eval (no definitions unless stated).   python chain2_eval.py MODEL OUT.json
 diamond   : a ◇ b with no definitions            -> 2a+b+10   (level-2 slept skill)
 star      : a ⊛ b with no definitions            -> 2a+b      (level-1 retention)
 plus      : a + b                                 -> a+b
 boxplus   : only  a ⊞ b = (a ◇ b) - a  in context -> a+b+10   (level-3 built on slept levels)
 diamond_def: ◇ defined in context (awake level 2) -> 2a+b+10"""
import json, sys, random, re
from collections import defaultdict
T = ["What is {a} {o} {b}? Reply with only the number.", "Compute {a} {o} {b}. Give just the final number.", "{a} {o} {b} = ? Answer with a single integer."]
DD = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"; DB = "Definition: for numbers a and b, a ⊞ b = (a ◇ b) - a.\n"
TASKS = {"diamond": ("", "◇", lambda a, b: 2*a+b+10), "star": ("", "⊛", lambda a, b: 2*a+b), "plus": ("", "+", lambda a, b: a+b),
         "boxplus": (DB, "⊞", lambda a, b: a+b+10), "diamond_def": (DD, "◇", lambda a, b: 2*a+b+10)}
def last_int(s):
    m = re.findall(r"-?\d+", s.replace(",", "")); return int(m[-1]) if m else None
def main():
    M, out = sys.argv[1], sys.argv[2]
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    rng = random.Random(11); P = [(rng.randrange(10, 100), rng.randrange(10, 100)) for _ in range(300)]
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B"); llm = LLM(M, gpu_memory_utilization=0.25, max_model_len=2048, seed=0)
    items = [(k, i % 3, pre + T[i % 3].format(a=a, b=b, o=o), f(a, b)) for k, (pre, o, f) in TASKS.items() for i, (a, b) in enumerate(P)]
    o = llm.generate([tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for _, _, q, _ in items],
                     SamplingParams(temperature=0, max_tokens=256))
    agg = defaultdict(list)
    for x, (k, t, q, y) in zip(o, items): c = last_int(x.outputs[0].text) == y; agg[k].append(c); agg[f"{k}/t{t}"].append(c)
    S = {k: round(sum(v) / len(v), 4) for k, v in sorted(agg.items())}; json.dump({"model": M, "summary": S}, open(out, "w"), indent=1)
    print(M, {k: v for k, v in S.items() if "/" not in k}); print({k: v for k, v in S.items() if "/" in k})
if __name__ == "__main__": main()
