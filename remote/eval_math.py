"""MATH-500 eval with loop detection.  python eval_math.py MODEL_DIR OUT.json [--n 500] [--max-tokens 8192]"""
import argparse, json, re, time
from datasets import load_dataset
from vllm import LLM, SamplingParams
from math_verify import parse, verify

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--n", type=int, default=500); ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--dev", action="store_true", help="MATH *train* problems (fixed sample), never MATH-500")
    ap.add_argument("--gsm8k", action="store_true")
    ap.add_argument("--greedy", action="store_true", help="greedy decoding instead of the WSP sampling settings")
    ap.add_argument("--thinking", action="store_true", help="enable_thinking=True in the chat template (real thinking mode)")
    a = ap.parse_args()

    if a.dev:
        ds = load_dataset("DigitalLearningGmbH/MATH-lighteval", split="train").shuffle(seed=0).select(range(a.n))
        ds = ds.map(lambda ex, i: {"answer": __import__("math_verify").parse(ex["solution"]) and ex["solution"], "unique_id": f"train/{i}"}, with_indices=True)
    elif a.gsm8k:
        ds = load_dataset("openai/gsm8k", "main", split="test").select(range(a.n))
        ds = ds.map(lambda ex, i: {"problem": ex["question"], "answer": ex["answer"].split("####")[-1].strip(), "unique_id": f"gsm/{i}"}, with_indices=True)
    else:
        ds = load_dataset("HuggingFaceH4/MATH-500", split="test").select(range(a.n))
    llm = LLM(a.model, max_model_len=a.max_tokens + 1024, gpu_memory_utilization=float(__import__("os").environ.get("GPU_UTIL", "0.85")), seed=0)
    tok = llm.get_tokenizer()
    prompts = [tok.apply_chat_template([{"role": "user", "content": ex["problem"] + "\n\nPlease reason step by step, and put your final answer within \\boxed{}."}],
                                       tokenize=False, add_generation_prompt=True, **({"enable_thinking": True} if a.thinking else {})) for ex in ds]
    sp = (SamplingParams(temperature=0.0, max_tokens=a.max_tokens) if a.greedy else
          SamplingParams(temperature=0.6, top_p=0.95, top_k=20, presence_penalty=1.5, max_tokens=a.max_tokens, seed=0))
    t = time.time(); outs = llm.generate(prompts, sp); dt = time.time() - t

    def looping(text):
        tail = text[-3000:]
        for L in (40, 80, 160):
            for i in range(0, max(1, len(tail) - L), L):
                if tail.count(tail[i:i + L]) >= 5:
                    return True
        return False

    rows = []
    for ex, o in zip(ds, outs):
        c = o.outputs[0]; txt = c.text
        gold = parse(ex["answer"]) if a.dev else parse("$" + ex["answer"] + "$")
        try: ok = bool(verify(gold, parse(txt)))
        except Exception: ok = False
        rows.append({"id": ex["unique_id"], "correct": ok, "finish": c.finish_reason, "tokens": len(c.token_ids), "loop": looping(txt) and c.finish_reason == "length"})
    n = len(rows)
    summ = {"model": a.model, "n": n, "accuracy": sum(r["correct"] for r in rows) / n,
            "hit_max_tokens": sum(r["finish"] == "length" for r in rows) / n,
            "looping": sum(r["loop"] for r in rows) / n,
            "mean_tokens": sum(r["tokens"] for r in rows) / n, "seconds": round(dt)}
    json.dump({"summary": summ, "rows": rows, "samples": [o.outputs[0].text[-1500:] for o in outs[:5]]}, open(a.out, "w"), indent=1)
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
