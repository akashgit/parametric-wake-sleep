"""Protect in-context reading during consolidation: traces where BOTH student and teacher see an unrelated synthetic document
(another world), answered by the base model. Appended to a wake-trace file.   python reading_traces.py TEACHER_IN.json OUT.json [N]"""
import json, sys, random
def main():
    tin, out = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    sys.path.insert(0, "."); from world import build, document, questions
    from eval_facts import SUF
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B"); rng = random.Random(4); items = []
    for s in (101, 102, 103):
        w = build(s, n_people=16, n_city=6, n_country=3); d = document(w); qs = questions(w)
        for q in rng.sample(qs, N // 3):
            u = f"Document:\n{d}\n\nQuestion: " + q["q"] + SUF[rng.choice(["latent", "cot"])]
            items.append(u)
    chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    llm = LLM("Qwen/Qwen3.5-0.8B", gpu_memory_utilization=0.3, max_model_len=4096, seed=0)
    o = llm.generate([chat(u) for u in items], SamplingParams(temperature=0, max_tokens=320))
    T = json.load(open(tin)) + [{"kind": "reading", "user": u, "student_prompt": chat(u), "teacher_prompt": chat(u), "response": x.outputs[0].text} for u, x in zip(items, o)]
    json.dump(T, open(out, "w"), indent=1); print(len(T))
if __name__ == "__main__": main()
