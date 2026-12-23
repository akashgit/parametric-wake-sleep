import json, time, sys, os
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.path.expanduser("~/wsp/fagent")); os.chdir(os.path.expanduser("~/wsp/fagent"))
from common import *

def main():
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    t0 = time.time()
    M = "Qwen/Qwen3.5-0.8B"
    tok = AutoTokenizer.from_pretrained(M)
    llm = LLM(M, gpu_memory_utilization=0.6, max_model_len=8192, seed=0, enable_prefix_caching=True)
    print("load", time.time() - t0, flush=True)
    qs = probe_questions()
    print("n probe", len(qs), "sents", len(SENTS), SENTS[:2], SENTS[-1])
    res = {}
    for style in ["none", "user", "sys", "turn"]:
        for mode in ["latent", "cot"]:
            if style == "none" and mode == "cot": continue
            ps = [prompt_for(tok, q["q"], mode, style) for q in qs]
            outs = llm.generate(ps, SamplingParams(temperature=0, max_tokens=32 if mode == "latent" else 384), use_tqdm=False)
            summ, rows = score(qs, [o.outputs[0].text for o in outs], mode, tag=style)
            res[f"{style}/{mode}"] = {"summ": summ, "rows": rows}
            print("t", time.time() - t0, flush=True)
    gi = gsm_data(250)
    outs = llm.generate([chat(tok, g["q"] + GSM_SUF) for g in gi], SamplingParams(temperature=0, max_tokens=1024), use_tqdm=False)
    gt = [o.outputs[0].text for o in outs]
    res["gsm_base"] = gsm_score(gi, gt); print("gsm base", res["gsm_base"], "mean len", sum(len(o.outputs[0].token_ids) for o in outs) / len(outs))
    outs = llm.generate([prompt_for(tok, g["q"] + GSM_SUF, "latent", "turn").replace(SUF["latent"], "") for g in gi], SamplingParams(temperature=0, max_tokens=1024), use_tqdm=False)
    res["gsm_turn"] = gsm_score(gi, [o.outputs[0].text for o in outs]); print("gsm with doc in earlier turn", res["gsm_turn"])
    print("example gsm", gt[0][-500:])
    json.dump(res, open("s1_baseline.json", "w"))
    for k in ["user/cot", "sys/cot", "turn/cot"]:
        for r in res[k]["rows"][::97][:8]:
            print("=====", k, r["type"], r["rel"], r["q"], "| gold", r["a"], "| correct", r["correct"]); print(r["out"][:600])
    print("total", time.time() - t0)

if __name__ == "__main__":
    main()
