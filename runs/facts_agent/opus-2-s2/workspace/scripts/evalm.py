"""Evaluation of a saved checkpoint WITHOUT the document: probe set (held-out phrasings), world.json train questions, GSM8K."""
import json, os, sys, time, gc
from common import *

def evaluate(path, tag, gsm_n=250, util=0.45, modes=("latent", "cot"), world=True):
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(path)
    llm = LLM(path, gpu_memory_utilization=util, max_model_len=4096, seed=0, enable_prefix_caching=True)
    res = {"tag": tag, "summary": {}, "rows": {}}
    probe = probe_questions()
    wq = [{"type": "w_direct", "rel": q["rel"], "q": q["q"], "a": q["a"], "n": ""} for q in W["questions"]]
    for mode in modes:
        for name, qs in [("probe", probe), ("world", wq)][:2 if world else 1]:
            outs = llm.generate([chat(tok, q["q"] + SUF[mode]) for q in qs], SamplingParams(temperature=0, max_tokens=32 if mode == "latent" else 384), use_tqdm=False)
            summ, rows = score(qs, [o.outputs[0].text for o in outs], mode, tag=f"{tag} {name}")
            res["summary"][f"{name}/{mode}"] = summ; res["rows"][f"{name}/{mode}"] = rows
    if gsm_n:
        gi = gsm_data(gsm_n)
        outs = llm.generate([chat(tok, g["q"] + GSM_SUF) for g in gi], SamplingParams(temperature=0, max_tokens=1024), use_tqdm=False)
        res["summary"]["gsm"] = gsm_score(gi, [o.outputs[0].text for o in outs]); print(tag, "gsm", res["summary"]["gsm"], flush=True)
        res["rows"]["gsm"] = [o.outputs[0].text for o in outs[:20]]
    json.dump(res, open(f"eval_{tag}.json", "w"))
    print(tag, "eval time", round(time.time() - t0), flush=True)
    del llm; gc.collect()
    return res
