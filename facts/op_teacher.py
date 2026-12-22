"""Wake traces for the ⊛ task: the model WITH the definition answers practice-split ⊛ questions (templates 0,1),
plus general prompts (plain a+b, GSM8K train) for retention. Same schema as teacher_gen.py.   python op_teacher.py OUT.json [K]"""
import json, sys, random
def main():
    sys.path.insert(0, "/home/USER/wsp/op".replace("USER", __import__("getpass").getuser()))
    from op_eval import pairs, TEMPL, DEF
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    M = "Qwen/Qwen3.5-0.8B"; tok = AutoTokenizer.from_pretrained(M); rng = random.Random(0)
    K = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    Q = [("op", TEMPL[rng.choice([0, 1])].format(a=a, b=b)) for a, b in pairs("practice", K)]
    for _ in range(100):
        a, b = rng.randrange(10, 100), rng.randrange(10, 100); Q.append(("plus", f"What is {a} + {b}? Reply with only the number."))
    from datasets import load_dataset
    for x in load_dataset("openai/gsm8k", "main", split="train").shuffle(seed=0).select(range(100)):
        Q.append(("general", x["question"] + " Please reason step by step, and put your final answer within \\boxed{}."))
    chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    llm = LLM(M, gpu_memory_utilization=0.35, max_model_len=4096, seed=0)
    outs = llm.generate([chat(DEF + u) for _, u in Q], SamplingParams(temperature=0, max_tokens=256))
    data = [{"kind": k, "user": u, "student_prompt": chat(u), "teacher_prompt": chat(DEF + u), "response": o.outputs[0].text} for (k, u), o in zip(Q, outs)]
    json.dump(data, open(sys.argv[1], "w"), indent=1); print(len(data))
if __name__ == "__main__": main()
