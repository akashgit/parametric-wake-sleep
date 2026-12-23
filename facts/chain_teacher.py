"""Wake traces for chained sleep: MODEL with PREFIX definition in context answers practice questions about OP,
plus general prompts (a+b, the previously slept op, GSM8K).   python chain_teacher.py MODEL OUT.json"""
import json, sys, random
def main():
    M, out = sys.argv[1], sys.argv[2]
    DD = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
    T = ["What is {a} ◇ {b}? Reply with only the number.", "Compute {a} ◇ {b}. Give just the final number."]
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B"); rng = random.Random(3)
    Q = [("op", T[rng.randrange(2)].format(a=rng.randrange(10, 100), b=rng.randrange(10, 100))) for _ in range(400)]
    Q += [("plus", f"What is {rng.randrange(10,100)} + {rng.randrange(10,100)}? Reply with only the number.") for _ in range(100)]
    Q += [("star", f"What is {rng.randrange(10,100)} ⊛ {rng.randrange(10,100)}? Reply with only the number.") for _ in range(100)]
    from datasets import load_dataset
    for x in load_dataset("openai/gsm8k", "main", split="train").shuffle(seed=1).select(range(100)):
        Q.append(("general", x["question"] + " Please reason step by step, and put your final answer within \\boxed{}."))
    chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    llm = LLM(M, gpu_memory_utilization=0.3, max_model_len=4096, seed=0)
    # --retain-nodef: off-target prompts (plus, star, general) are distilled from the model WITHOUT the new definition
    # (identity on old behaviour), so interference present in the awake model is not consolidated.
    nodef = "--retain-nodef" in sys.argv
    tp = lambda k, u: chat(u) if (nodef and k != "op") else chat(DD + u)
    outs = llm.generate([tp(k, u) for k, u in Q], SamplingParams(temperature=0, max_tokens=256))
    json.dump([{"kind": k, "user": u, "student_prompt": chat(u), "teacher_prompt": tp(k, u), "response": o.outputs[0].text} for (k, u), o in zip(Q, outs)], open(out, "w"), indent=1)
if __name__ == "__main__": main()
