"""Wake traces: the model WITH the document in context answers queries; saved for consolidation.   python teacher_gen.py WORLD.json OUT.json
Queries never use held-out templates, reversal or two-hop questions: direct (train templates), open 'tell me about' prompts, and GSM8K-train
questions (general behaviour, for retention)."""
import json, sys, random
from vllm import LLM, SamplingParams
from transformers import AutoTokenizer
from eval_facts import SUF
def main():
    W = json.load(open(sys.argv[1])); doc = W["doc"]; M = "Qwen/Qwen3.5-0.8B"
    tok = AutoTokenizer.from_pretrained(M); rng = random.Random(0)
    Q = []
    for q in W["questions"]:
        if q["type"] == "direct" and q["split"] == "train":
            Q.append(("direct", q["q"] + SUF["latent"])); Q.append(("direct_cot", q["q"] + SUF["cot"]))
    for p in W["world"]["people"]:
        for t in ["Tell me about {n}.", "What do you know about {n}?"]: Q.append(("about", t.format(n=p["name"])))
    for c in W["world"]["cities"]:
        for t in ["Tell me about the city of {n}.", "What do you know about {n}?"]: Q.append(("about", t.format(n=c["name"])))
    from datasets import load_dataset
    g = load_dataset("openai/gsm8k", "main", split="train").shuffle(seed=0).select(range(200))
    for x in g: Q.append(("general", x["question"] + " Please reason step by step, and put your final answer within \\boxed{}."))
    def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    llm = LLM(M, gpu_memory_utilization=0.35, max_model_len=8192, seed=0, enable_prefix_caching=True)
    outs = llm.generate([chat(f"Document:\n{doc}\n\nQuestion: " + u) for _, u in Q], SamplingParams(temperature=0, max_tokens=320))
    data = [{"kind": k, "user": u, "student_prompt": chat(u), "teacher_prompt": chat(f"Document:\n{doc}\n\nQuestion: " + u), "response": o.outputs[0].text}
            for (k, u), o in zip(Q, outs)]
    json.dump(data, open(sys.argv[2], "w"), indent=1); print(len(data), "traces"); print(data[700]["response"][:300])

if __name__ == '__main__': main()
