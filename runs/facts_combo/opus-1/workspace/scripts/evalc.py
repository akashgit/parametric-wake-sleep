"""Evaluation of a checkpoint WITHOUT the world document (unless --awake):
  probe  : held-out phrasings (direct / reversal / two-hop), answer-only + step-by-step
  comp   : held-out synthetic new documents (phrasing 0, new names): one hop from the new doc, one from the weights;
           contexts: new doc only ('nd') and both documents ('both'); plus direct reading questions about the new people
  gsm    : GSM8K test, first N problems, full-length generation
usage: python evalc.py PATH TAG [--parts probe,comp,gsm] [--gsm N] [--awake]"""
import json, os, sys, time, gc, random
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.getcwd())
from cc import *

def probe_docs():
    if os.path.exists("probe_newdocs.json"): return json.load(open("probe_newdocs.json"))
    nd = make_newdocs(seed=777777, n_docs=12, n_people=8, phr="zero")
    json.dump(nd, open("probe_newdocs.json", "w")); return nd

def comp_questions():
    ND = probe_docs(); qs = []
    for di, d in enumerate(ND):
        for nm in d["people"]:
            for rel, temps in COMP_PROBE_T.items():
                for ti, t in enumerate(temps): qs.append({"type": "comp", "rel": rel, "t": ti, "n": nm, "di": di, "q": t.format(n=nm), "a": gold(rel, nm, d["people"])})
            for rel, temps in READ_PROBE_T.items():
                qs.append({"type": "read", "rel": rel, "t": 0, "n": nm, "di": di, "q": temps[0].format(n=nm), "a": gold(rel, nm, d["people"])})
    return ND, qs

def evaluate(path, tag, parts=("probe", "comp", "gsm"), gsm_n=200, awake=False, util=0.55):
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(path)
    llm = LLM(path, gpu_memory_utilization=util, max_model_len=8192, seed=0, enable_prefix_caching=True)
    res = {"tag": tag, "path": path, "summary": {}, "rows": {}}
    def G(prompts, mode):
        return [o.outputs[0].text for o in llm.generate(prompts, SamplingParams(temperature=0, max_tokens=32 if mode == "latent" else 384), use_tqdm=False)]
    if "probe" in parts:
        qs = probe_questions()
        for mode in ("latent", "cot"):
            ps = [chat(tok, (user_doc(DOC, q["q"]) if awake else q["q"]) + SUF[mode]) for q in qs]
            s, r = score(qs, G(ps, mode), mode, tag=f"{tag} probe")
            res["summary"][f"probe/{mode}"] = s; res["rows"][f"probe/{mode}"] = r
    if "comp" in parts:
        ND, qs = comp_questions()
        for ctx in ("nd", "both"):
            for mode in ("latent", "cot"):
                ps = [chat(tok, user_doc(ND[q["di"]]["doc"] if ctx == "nd" else f"{DOC}\n\n{ND[q['di']]['doc']}", q["q"]) + SUF[mode]) for q in qs]
                s, r = score(qs, G(ps, mode), mode, tag=f"{tag} comp-{ctx}")
                res["summary"][f"comp_{ctx}/{mode}"] = s; res["rows"][f"comp_{ctx}/{mode}"] = r
    if "gsm" in parts and gsm_n:
        gi = gsm_data(gsm_n)
        outs = [o.outputs[0] for o in llm.generate([chat(tok, g["q"] + GSM_SUF) for g in gi], SamplingParams(temperature=0, max_tokens=2048), use_tqdm=False)]
        res["summary"]["gsm"] = round(sum(gsm_correct(g, o.text) for g, o in zip(gi, outs)) / len(gi), 3)
        res["summary"]["gsm_len_capped"] = sum(o.finish_reason == "length" for o in outs)
        res["rows"]["gsm"] = [o.text for o in outs[:12]]
        print(tag, "gsm", res["summary"]["gsm"], "capped", res["summary"]["gsm_len_capped"], flush=True)
    json.dump(res, open(f"eval_{tag}.json", "w"))
    print(tag, "eval time", round(time.time() - t0), flush=True)
    del llm; gc.collect()
    return res

def run_sub(path, tag, parts="probe,comp,gsm", gsm_n=200, awake=False):
    """run evaluate in a fresh process (frees GPU memory); returns summary"""
    import subprocess
    cmd = [sys.executable, os.path.join(os.getcwd(), "evalc.py"), path, tag, "--parts", parts, "--gsm", str(gsm_n)] + (["--awake"] if awake else [])
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=os.getcwd())
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(tag)), flush=True)
    if r.returncode != 0: print("EVAL FAILED", r.stderr[-3000:], flush=True); return None
    return json.load(open(f"eval_{tag}.json"))["summary"]

if __name__ == "__main__":
    path, tag = sys.argv[1:3]
    parts = sys.argv[sys.argv.index("--parts") + 1].split(",") if "--parts" in sys.argv else ["probe", "comp", "gsm"]
    gsm_n = int(sys.argv[sys.argv.index("--gsm") + 1]) if "--gsm" in sys.argv else 200
    evaluate(path, tag, parts, gsm_n, awake="--awake" in sys.argv)
