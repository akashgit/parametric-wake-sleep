"""Operator-consolidation eval.  python op_eval.py MODEL OUT.json [--def] [--n 300] [--split heldout|practice] [--templates 0,1,2]
a (op) b = 2a + b, two-digit operands. Non-thinking mode, greedy, short answers."""
import argparse, json, re, random
from vllm import LLM, SamplingParams
OP = "⊛"
DEF = f"Definition: for numbers a and b, a {OP} b = 2a + b.\n"
TEMPL = [f"What is {{a}} {OP} {{b}}? Reply with only the number.",
         f"Compute {{a}} {OP} {{b}}. Give just the final number.",
         f"{{a}} {OP} {{b}} = ? Answer with a single integer."]   # template 2 = never shown to the agent
def pairs(split, n):
    rng = random.Random(0 if split == "practice" else 1)
    P = [(a, b) for a in range(10, 100) for b in range(10, 100)]; rng.shuffle(P)
    held = set(P[:2000]); prac = P[2000:]
    return (list(held) if split == "heldout" else prac)[:n]
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--def", dest="defn", action="store_true"); ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--split", default="heldout"); ap.add_argument("--templates", default="0,1,2")
    ap.add_argument("--plus", action="store_true", help="retention check: ordinary a + b")
    a = ap.parse_args()
    llm = LLM(a.model, max_model_len=2048, gpu_memory_utilization=0.3, seed=0); tok = llm.get_tokenizer()
    rows, prompts = [], []
    for t in [int(x) for x in a.templates.split(",")]:
        for x, y in pairs(a.split, a.n):
            q = TEMPL[t].format(a=x, b=y)
            if a.plus: q = q.replace(OP, "+"); ans = x + y
            else: ans = 2 * x + y
            q = (DEF + q) if a.defn else q
            prompts.append(tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False))
            rows.append({"t": t, "a": x, "b": y, "ans": ans})
    outs = llm.generate(prompts, SamplingParams(temperature=0, max_tokens=256))
    for r, o in zip(rows, outs):
        txt = o.outputs[0].text; m = re.findall(r"-?\d+", txt); r["pred"] = int(m[-1]) if m else None; r["ok"] = r["pred"] == r["ans"]; r["text"] = txt[:60]
    by_t = {t: sum(r["ok"] for r in rows if r["t"] == t) / max(1, sum(r["t"] == t for r in rows)) for t in sorted({r["t"] for r in rows})}
    s = {"model": a.model, "def": a.defn, "plus": a.plus, "acc": sum(r["ok"] for r in rows) / len(rows), "by_template": by_t}
    json.dump({"summary": s, "rows": rows}, open(a.out, "w")); print(json.dumps(s))
if __name__ == "__main__": main()
